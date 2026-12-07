"""Конкретні спостерігачі (Observers) доменних подій."""
from __future__ import annotations

from app.domain.entities import Message, Patient
from app.domain.enums import NotificationChannel
from app.notifications import templates
from app.notifications.factory import NotifierFactory

from . import events as ev
from .event_bus import EventBus, EventSubscriber

# Які події дублюються зовнішніми каналами (e-mail / SMS) за вибором пацієнта.
# Решта — лише в особистому кабінеті.
EXTERNAL_CHANNEL_EVENTS = (ev.AppointmentBooked, ev.AppointmentConfirmed,
                           ev.AppointmentCancelled, ev.AppointmentReminderDue)


class NotificationListener(EventSubscriber):
    """Надсилає пацієнтам і лікарям повідомлення про зміни записів."""

    def __init__(self, users, factory: NotifierFactory, settings_repo) -> None:
        self._users = users
        self._factory = factory
        self._settings = settings_repo

    def subscribe(self, bus: EventBus) -> None:
        bus.subscribe(ev.AppointmentEvent, self)
        bus.subscribe(ev.PatientRegistered, self)

    def handle(self, event: ev.DomainEvent) -> None:
        if isinstance(event, ev.PatientRegistered):
            self._welcome(event)
        elif isinstance(event, ev.AppointmentEvent):
            self._notify_patient(event)
            self._notify_doctor(event)

    # -------------------------------------------------------------------
    def _send(self, channels, user, subject: str, body: str, event_name: str) -> None:
        message = Message(user_id=user.id, subject=subject, body=body, event=event_name,
                          email=user.email, phone=user.phone)
        for channel in channels:
            self._factory.get(channel).send(message)

    def _welcome(self, event: ev.PatientRegistered) -> None:
        clinic = self._settings.load().clinic_name
        subject, body = templates.welcome_message(event.patient.full_name, clinic)
        self._send([NotificationChannel.EMAIL, NotificationChannel.IN_APP], event.patient,
                   subject, body, event.event_name())

    def _notify_patient(self, event: ev.AppointmentEvent) -> None:
        rendered = templates.patient_message(event)
        patient = self._users.get(event.appointment.patient_id)
        if not rendered or not isinstance(patient, Patient):
            return
        if isinstance(event, EXTERNAL_CHANNEL_EVENTS):
            channels = patient.notification_channels()
        else:
            channels = [NotificationChannel.IN_APP]
        self._send(channels, patient, *rendered, event.event_name())

    def _notify_doctor(self, event: ev.AppointmentEvent) -> None:
        if event.actor == "doctor":  # лікар сам виконав дію — повідомляти не треба
            return
        rendered = templates.doctor_message(event)
        doctor = self._users.get(event.appointment.doctor_id)
        if rendered and doctor:
            self._send([NotificationChannel.IN_APP], doctor, *rendered, event.event_name())


class AuditLogListener(EventSubscriber):
    """Записує кожну доменну подію в журнал аудиту."""

    def __init__(self, audit_repo) -> None:
        self._audit = audit_repo

    def subscribe(self, bus: EventBus) -> None:
        bus.subscribe(ev.DomainEvent, self)

    def handle(self, event: ev.DomainEvent) -> None:
        self._audit.add(event.event_name(), event.payload(), event.occurred_at)
