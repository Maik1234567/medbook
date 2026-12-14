"""Observer, Singleton, Adapter, Decorator, Factory Method."""
from datetime import datetime

import pytest

from app.domain.clock import FixedClock
from app.domain.entities import Message
from app.domain.enums import NotificationChannel
from app.events import events as ev
from app.events.event_bus import EventBus, EventSubscriber
from app.infrastructure.database import Database
from app.notifications.adapters import EmailNotifierAdapter, SmsNotifierAdapter
from app.notifications.decorators import (LoggingNotifierDecorator, PersistingNotifierDecorator,
                                          RetryNotifierDecorator)
from app.notifications.gateways import RoutingEmailClient
from app.notifications.notifier import DeliveryResult, Notifier

MSG = Message(user_id=1, subject="Тема", body="Текст", event="test", email="a@b.ua", phone="067 123 45 67")


class FakeSmtp:
    def __init__(self):
        self.sent = []

    def sendmail(self, from_addr, to_addrs, msg):
        self.sent.append((from_addr, to_addrs, msg))
        return {}


class FakeSmsGateway:
    def __init__(self):
        self.payloads = []

    def post_message(self, payload):
        self.payloads.append(payload)
        return {"response_code": 0, "response_status": "OK"}


class FlakyNotifier(Notifier):
    channel = NotificationChannel.SMS

    def __init__(self, failures):
        self.failures, self.calls = failures, 0

    def send(self, message):
        self.calls += 1
        if self.calls <= self.failures:
            raise ConnectionError("gateway timeout")
        return DeliveryResult(True, "+380671234567")


def test_singletons_return_same_instance():
    assert Database() is Database()
    assert EventBus() is EventBus()


def test_event_bus_delivers_to_base_class_subscribers_and_isolates_errors():
    bus = EventBus()
    bus.clear()
    received = []

    class Collector(EventSubscriber):
        def handle(self, event):
            received.append(event.event_name())

    def broken(_event):
        raise RuntimeError("boom")

    bus.subscribe(ev.DomainEvent, Collector())
    bus.subscribe(ev.PatientRegistered, broken)
    bus.publish(ev.PatientRegistered(datetime(2026, 1, 1), patient=None))  # type: ignore[arg-type]
    assert received == ["patient_registered"]
    bus.clear()


def test_email_adapter_translates_message_to_smtp_call():
    smtp = FakeSmtp()
    result = EmailNotifierAdapter(smtp).send(MSG)
    assert result.success and result.recipient == "a@b.ua"
    _, to, raw = smtp.sent[0]
    assert to == ["a@b.ua"] and "Subject:" in raw


def test_routing_client_keeps_demo_addresses_out_of_real_smtp():
    real, outbox = FakeSmtp(), FakeSmtp()
    client = RoutingEmailClient(real, outbox, ["example.com", "medbook.ua"])
    client.sendmail("x@medbook.ua", ["patient001@example.com"], "m1")
    client.sendmail("x@medbook.ua", ["Someone@Gmail.com"], "m2")
    assert [s[1] for s in outbox.sent] == [["patient001@example.com"]]
    assert [s[1] for s in real.sent] == [["Someone@Gmail.com"]]


def test_sms_adapter_normalizes_phone_and_builds_payload():
    gw = FakeSmsGateway()
    result = SmsNotifierAdapter(gw).send(MSG)
    assert result.success and result.recipient == "+380671234567"
    assert gw.payloads[0]["recipients"] == ["380671234567"]


def test_sms_adapter_without_phone_fails_gracefully():
    result = SmsNotifierAdapter(FakeSmsGateway()).send(Message(user_id=1, subject="s", body="b"))
    assert not result.success


def test_retry_decorator_recovers_after_transient_failures():
    flaky = FlakyNotifier(failures=2)
    result = RetryNotifierDecorator(flaky, attempts=3, sleep=lambda _s: None).send(MSG)
    assert result.success and flaky.calls == 3


def test_retry_decorator_gives_up():
    result = RetryNotifierDecorator(FlakyNotifier(failures=5), attempts=2, sleep=lambda _s: None).send(MSG)
    assert not result.success


def test_decorators_stack_and_persist(container, world):
    stored = []

    class Repo:
        def add(self, n):
            stored.append(n)

    notifier = PersistingNotifierDecorator(
        LoggingNotifierDecorator(RetryNotifierDecorator(FlakyNotifier(1), sleep=lambda _s: None)),
        Repo(), FixedClock(datetime(2026, 12, 7)))
    assert notifier.channel is NotificationChannel.SMS
    notifier.send(MSG)
    assert stored[0].status == "sent" and stored[0].channel is NotificationChannel.SMS


def test_factory_builds_decorated_notifiers(container):
    notifier = container.notifier_factory.get(NotificationChannel.EMAIL)
    assert isinstance(notifier, PersistingNotifierDecorator)
    assert container.notifier_factory.get(NotificationChannel.EMAIL) is notifier


def test_reminders_are_sent_once(container, world, clock):
    container.booking.book(world["patient"], world["doctor"].id, datetime(2026, 12, 7, 10, 0))
    container.booking.book(world["other"], world["doctor"].id, datetime(2026, 12, 10, 10, 0))
    assert container.reminders.send_due_reminders() == 1
    assert container.reminders.send_due_reminders() == 0
    events = [n.event for n in container.notifications.for_user(world["patient"].id)]
    assert events.count("appointment_reminder_due") == 2


def test_audit_log_records_events(container, world):
    container.booking.book(world["patient"], world["doctor"].id, datetime(2026, 12, 8, 9, 0))
    assert container.audit.latest()[0]["event"] == "appointment_booked"
