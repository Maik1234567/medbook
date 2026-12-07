"""GoF State: життєвий цикл запису на прийом.

    scheduled ──confirm──▶ confirmed
        │                      │
        ├──cancel / complete / no_show──┤
        ▼                      ▼
    cancelled   completed   no_show      (кінцеві стани)

Кожен стан сам вирішує, які переходи з нього дозволені. Додати новий стан
(наприклад, «перенесено») можна новим класом, не змінюючи наявні (OCP).
"""
from __future__ import annotations

from abc import ABC
from typing import TYPE_CHECKING, ClassVar, Optional

from .enums import AppointmentStatus, Role
from .errors import InvalidTransitionError

if TYPE_CHECKING:  # уникаємо циклічного імпорту під час виконання
    from .entities import Appointment

CONFIRM, CANCEL, COMPLETE, NO_SHOW = "confirm", "cancel", "complete", "no_show"
ACTION_LABELS = {CONFIRM: "підтвердити", CANCEL: "скасувати", COMPLETE: "завершити прийом",
                 NO_SHOW: "позначити неявку"}

STATUS_LABELS = {
    AppointmentStatus.SCHEDULED: "заплановано",
    AppointmentStatus.CONFIRMED: "підтверджено",
    AppointmentStatus.COMPLETED: "відбувся",
    AppointmentStatus.CANCELLED: "скасовано",
    AppointmentStatus.NO_SHOW: "пацієнт не з'явився",
}


class AppointmentState(ABC):
    """Базовий стан: за замовчуванням будь-який перехід заборонений."""

    status: ClassVar[AppointmentStatus]
    actions: ClassVar[frozenset[str]] = frozenset()

    def _deny(self, action: str) -> None:
        raise InvalidTransitionError(
            f"Неможливо {ACTION_LABELS[action]}: запис має статус «{STATUS_LABELS[self.status]}»",
            {"status": self.status.value, "action": action},
        )

    def confirm(self, appointment: "Appointment") -> None:
        self._deny(CONFIRM)

    def cancel(self, appointment: "Appointment", by: Role) -> None:
        self._deny(CANCEL)

    def complete(self, appointment: "Appointment", notes: Optional[str]) -> None:
        self._deny(COMPLETE)

    def mark_no_show(self, appointment: "Appointment") -> None:
        self._deny(NO_SHOW)

    def can(self, action: str) -> bool:
        return action in self.actions

    @property
    def is_final(self) -> bool:
        return not self.actions


class _ActiveState(AppointmentState):
    """Спільна поведінка активних станів (запланований і підтверджений)."""

    def cancel(self, appointment: "Appointment", by: Role) -> None:
        appointment.cancelled_by = by.value
        appointment.transition_to(AppointmentStatus.CANCELLED)

    def complete(self, appointment: "Appointment", notes: Optional[str]) -> None:
        appointment.doctor_notes = (notes or "").strip() or None
        appointment.transition_to(AppointmentStatus.COMPLETED)

    def mark_no_show(self, appointment: "Appointment") -> None:
        appointment.transition_to(AppointmentStatus.NO_SHOW)


class ScheduledState(_ActiveState):
    status = AppointmentStatus.SCHEDULED
    actions = frozenset({CONFIRM, CANCEL, COMPLETE, NO_SHOW})

    def confirm(self, appointment: "Appointment") -> None:
        appointment.transition_to(AppointmentStatus.CONFIRMED)


class ConfirmedState(_ActiveState):
    status = AppointmentStatus.CONFIRMED
    actions = frozenset({CANCEL, COMPLETE, NO_SHOW})


class CompletedState(AppointmentState):
    status = AppointmentStatus.COMPLETED


class CancelledState(AppointmentState):
    status = AppointmentStatus.CANCELLED


class NoShowState(AppointmentState):
    status = AppointmentStatus.NO_SHOW


# Стани не мають власних даних, тому достатньо по одному екземпляру на статус
_STATES: dict[AppointmentStatus, AppointmentState] = {
    s.status: s() for s in (ScheduledState, ConfirmedState, CompletedState, CancelledState, NoShowState)
}


def state_for(status: AppointmentStatus) -> AppointmentState:
    return _STATES[AppointmentStatus(status)]
