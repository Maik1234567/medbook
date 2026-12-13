"""Appointment access rules: who may perform an action on an appointment, and when.

The appointment's state (State) defines which transitions are possible at all,
while the policy defines which of them a particular user may perform right now.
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
        if appt.starts_at.date() > now.date():
            actions -= {COMPLETE, NO_SHOW}
        return actions

    def allowed_actions(self, appt: Appointment, user: User, now: datetime,
                        settings: ClinicSettings) -> list[str]:
        allowed = appt.state.actions & self._role_actions(appt, user, now, settings)
        return [a for a in ACTION_ORDER if a in allowed]

    def ensure(self, action: str, appt: Appointment, user: User, now: datetime,
               settings: ClinicSettings) -> None:
        if not self.can_view(appt, user):
            raise PermissionDenied("You do not have access to this appointment")
        if not appt.state.can(action):
            return
        if action in self._role_actions(appt, user, now, settings):
            return
        if user.role is Role.PATIENT and action == CANCEL:
            raise ValidationError(
                f"An appointment can be cancelled online no later than {settings.cancel_min_hours} h before it starts. "
                f"Please call reception: {settings.clinic_phone}")
        if action in (COMPLETE, NO_SHOW) and appt.starts_at.date() > now.date():
            raise ValidationError("The outcome of an appointment can only be recorded on the day of the appointment or later")
        raise PermissionDenied("Insufficient permissions for this action")
