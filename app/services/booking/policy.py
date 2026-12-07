"""Права доступу до записів: хто й коли може виконати дію над записом.

Стан запису (State) визначає, які переходи можливі в принципі, а політика —
які з них дозволені конкретному користувачу зараз.
"""
from __future__ import annotations

from datetime import datetime

from app.domain.appointment_states import CANCEL, COMPLETE, CONFIRM, NO_SHOW
from app.domain.entities import Appointment, User
from app.domain.enums import Role
from app.domain.errors import PermissionDenied, ValidationError
from app.domain.settings import ClinicSettings

ACTION_ORDER = [CONFIRM, COMPLETE, NO_SHOW, CANCEL]


class AppointmentPolicy:

    @staticmethod
    def can_view(appt: Appointment, user: User) -> bool:
        return (user.role is Role.ADMIN
                or (user.role is Role.DOCTOR and appt.doctor_id == user.id)
                or (user.role is Role.PATIENT and appt.patient_id == user.id))

    def _role_actions(self, appt: Appointment, user: User, now: datetime,
                      settings: ClinicSettings) -> set[str]:
        if user.role is Role.ADMIN:
            actions = {CONFIRM, CANCEL, COMPLETE, NO_SHOW}
        elif user.role is Role.DOCTOR and appt.doctor_id == user.id:
            actions = {CONFIRM, CANCEL, COMPLETE, NO_SHOW}
        elif user.role is Role.PATIENT and appt.patient_id == user.id:
            actions = {CANCEL} if appt.hours_until_start(now) >= settings.cancel_min_hours else set()
        else:
            actions = set()
        if appt.starts_at.date() > now.date():  # завершити можна лише в день прийому або пізніше
            actions -= {COMPLETE, NO_SHOW}
        return actions

    def allowed_actions(self, appt: Appointment, user: User, now: datetime,
                        settings: ClinicSettings) -> list[str]:
        allowed = appt.state.actions & self._role_actions(appt, user, now, settings)
        return [a for a in ACTION_ORDER if a in allowed]

    def ensure(self, action: str, appt: Appointment, user: User, now: datetime,
               settings: ClinicSettings) -> None:
        if not self.can_view(appt, user):
            raise PermissionDenied("Немає доступу до цього запису")
        if not appt.state.can(action):
            return  # об'єкт-стан сам згенерує InvalidTransitionError з поясненням
        if action in self._role_actions(appt, user, now, settings):
            return
        if user.role is Role.PATIENT and action == CANCEL:
            raise ValidationError(
                f"Скасувати запис онлайн можна не пізніше ніж за {settings.cancel_min_hours} год до прийому. "
                f"Зателефонуйте до реєстратури: {settings.clinic_phone}")
        if action in (COMPLETE, NO_SHOW) and appt.starts_at.date() > now.date():
            raise ValidationError("Позначити результат прийому можна лише в день прийому або пізніше")
        raise PermissionDenied("Недостатньо прав для цієї дії")
