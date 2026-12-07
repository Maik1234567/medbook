"""Chain of Responsibility, Builder і Facade для запису до лікаря."""
from datetime import datetime

import pytest

from app.domain.enums import AppointmentStatus as S
from app.domain.errors import BookingRejected, PermissionDenied, ValidationError
from app.services.booking import AppointmentBuilder
from app.services.booking.validators import (BookingHorizonValidator, NotInPastValidator, build_booking_chain)

TUESDAY_9 = datetime(2026, 12, 8, 9, 0)


def test_builder_computes_end_from_doctor_slot(world):
    appt = (AppointmentBuilder().for_patient(world["patient"].id).with_doctor(world["doctor"])
            .starting_at(TUESDAY_9).with_reason("  Огляд ").build())
    assert appt.ends_at == datetime(2026, 12, 8, 9, 30)
    assert appt.reason == "Огляд" and appt.status is S.SCHEDULED


def test_builder_requires_mandatory_parts():
    with pytest.raises(ValidationError):
        AppointmentBuilder().for_patient(1).build()


def test_chain_links_are_ordered():
    chain = build_booking_chain()
    names = []
    node = chain
    while node:
        names.append(node.rule)
        node = node._next
    assert names[0] == "patient_active" and names[-1] == "active_limit"
    assert names.index("not_in_past") < names.index("slot_free")


def test_book_happy_path_publishes_notifications(container, world):
    appt = container.booking.book(world["patient"], world["doctor"].id, TUESDAY_9, "Кашель")
    assert appt.id and appt.status is S.SCHEDULED and appt.doctor_name == "Лікар Тест"
    notes = container.notifications.for_user(world["patient"].id)
    assert {n.channel.value for n in notes} == {"email", "in_app"}
    assert any(n.event == "appointment_booked" for n in container.notifications.for_user(world["doctor"].id))


@pytest.mark.parametrize("moment, rule", [
    (datetime(2026, 12, 7, 7, 0), "not_in_past"),
    (datetime(2027, 3, 1, 9, 0), "booking_horizon"),
    (datetime(2026, 12, 8, 9, 15), "working_hours"),   # не на межі слота
    (datetime(2026, 12, 12, 9, 0), "working_hours"),   # субота — не працює
])
def test_rules_reject_invalid_time(container, world, moment, rule):
    with pytest.raises(BookingRejected) as exc:
        container.booking.book(world["patient"], world["doctor"].id, moment)
    assert exc.value.details["rule"] == rule


def test_slot_cannot_be_double_booked(container, world):
    container.booking.book(world["patient"], world["doctor"].id, TUESDAY_9)
    with pytest.raises(BookingRejected) as exc:
        container.booking.book(world["other"], world["doctor"].id, TUESDAY_9)
    assert exc.value.details["rule"] == "slot_free"


def test_active_limit(container, world):
    settings = container.settings.load()
    settings.max_active_appointments = 2
    container.settings.save(settings)
    container.booking.book(world["patient"], world["doctor"].id, datetime(2026, 12, 8, 9, 0))
    container.booking.book(world["patient"], world["doctor"].id, datetime(2026, 12, 8, 10, 0))
    with pytest.raises(BookingRejected) as exc:
        container.booking.book(world["patient"], world["doctor"].id, datetime(2026, 12, 8, 11, 0))
    assert exc.value.details["rule"] == "active_limit"


def test_cancelled_slot_becomes_free_again(container, world):
    appt = container.booking.book(world["patient"], world["doctor"].id, TUESDAY_9)
    container.booking.cancel(world["patient"], appt.id)
    again = container.booking.book(world["other"], world["doctor"].id, TUESDAY_9)
    assert again.patient_id == world["other"].id


def test_doctor_cannot_book(container, world):
    with pytest.raises(PermissionDenied):
        container.booking.book(world["doctor"], world["doctor"].id, TUESDAY_9)


def test_patient_late_cancel_is_rejected(container, world, clock):
    appt = container.booking.book(world["patient"], world["doctor"].id, TUESDAY_9)
    clock.moment = datetime(2026, 12, 8, 8, 0)  # за годину до прийому (ліміт — 2 год)
    with pytest.raises(ValidationError):
        container.booking.cancel(world["patient"], appt.id)
    assert container.booking.cancel(world["admin"], appt.id).status is S.CANCELLED


def test_complete_only_on_appointment_day(container, world, clock):
    appt = container.booking.book(world["patient"], world["doctor"].id, TUESDAY_9)
    with pytest.raises(ValidationError):
        container.booking.complete(world["doctor"], appt.id, "рано")
    clock.moment = datetime(2026, 12, 8, 9, 20)
    done = container.booking.complete(world["doctor"], appt.id, "Рекомендації")
    assert done.status is S.COMPLETED and done.doctor_notes == "Рекомендації"


def test_slots_mark_busy_and_past(container, world, clock):
    container.booking.book(world["patient"], world["doctor"].id, datetime(2026, 12, 7, 10, 0))
    clock.moment = datetime(2026, 12, 7, 9, 45)
    _, slots = container.booking.available_slots(world["doctor"].id, datetime(2026, 12, 7).date())
    availability = {s.start.strftime("%H:%M"): s.available for s in slots}
    assert availability["09:30"] is False      # минув
    assert availability["10:00"] is False      # зайнятий
    assert availability["10:30"] is True
    assert len(slots) == 6
