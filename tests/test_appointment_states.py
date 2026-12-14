"""GoF State: transitions between appointment states."""
from datetime import datetime

import pytest

from app.domain.entities import Appointment
from app.domain.enums import AppointmentStatus as S, Role
from app.domain.errors import InvalidTransitionError


def make(status=S.SCHEDULED) -> Appointment:
    return Appointment(1, 2, datetime(2026, 12, 8, 9), datetime(2026, 12, 8, 9, 30), status=status)


def test_scheduled_can_be_confirmed_then_completed():
    a = make()
    a.confirm()
    assert a.status is S.CONFIRMED
    a.complete("  Здоровий  ")
    assert a.status is S.COMPLETED
    assert a.doctor_notes == "Здоровий"


def test_cancel_records_who_cancelled():
    a = make(S.CONFIRMED)
    a.cancel(Role.PATIENT)
    assert a.status is S.CANCELLED and a.cancelled_by == "patient"


def test_confirmed_cannot_be_confirmed_again():
    with pytest.raises(InvalidTransitionError):
        make(S.CONFIRMED).confirm()


@pytest.mark.parametrize("final", [S.COMPLETED, S.CANCELLED, S.NO_SHOW])
def test_final_states_reject_every_action(final):
    a = make(final)
    assert a.state.is_final
    for action in (a.confirm, lambda: a.cancel(Role.ADMIN), a.complete, a.mark_no_show):
        with pytest.raises(InvalidTransitionError):
            action()
    assert a.status is final


def test_allowed_actions_per_state():
    assert make(S.SCHEDULED).state.actions == {"confirm", "cancel", "complete", "no_show"}
    assert make(S.CONFIRMED).state.actions == {"cancel", "complete", "no_show"}
