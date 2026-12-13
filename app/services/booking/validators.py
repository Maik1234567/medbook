"""GoF Chain of Responsibility: validating a request to book a doctor.

Each business rule is a separate small class (SRP). The chain is assembled
once in ``build_booking_chain``; to add a new rule (e.g. "no more than
2 appointments with the same doctor per week"), write a new class and
insert it into the chain without changing the existing ones (OCP).
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Optional

from app.domain.entities import Doctor, Patient
from app.domain.errors import BookingRejected
from app.domain.settings import ClinicSettings


@dataclass
class BookingContext:
    patient: Patient
    doctor: Optional[Doctor]
    starts_at: datetime
    now: datetime
    settings: ClinicSettings
    appointments: object

    @property
    def ends_at(self) -> datetime:
        minutes = self.doctor.slot_minutes if self.doctor else 30
        return self.starts_at + timedelta(minutes=minutes)


class BookingValidator(ABC):
    rule: str = "rule"

    def __init__(self) -> None:
        self._next: Optional[BookingValidator] = None

    def set_next(self, validator: "BookingValidator") -> "BookingValidator":
        self._next = validator
        return validator

    def validate(self, ctx: BookingContext) -> None:
        self.check(ctx)
        if self._next is not None:
            self._next.validate(ctx)

    @abstractmethod
    def check(self, ctx: BookingContext) -> None: ...

    def reject(self, message: str) -> None:
        raise BookingRejected(message, {"rule": self.rule})


class PatientActiveValidator(BookingValidator):
    rule = "patient_active"

    def check(self, ctx: BookingContext) -> None:
        if not ctx.patient.is_active:
            self.reject("The patient's account is blocked. Please contact reception.")


class DoctorAvailableValidator(BookingValidator):
    rule = "doctor_available"

    def check(self, ctx: BookingContext) -> None:
        if ctx.doctor is None or not ctx.doctor.is_active:
            self.reject("This doctor is not available for booking.")


class NotInPastValidator(BookingValidator):
    rule = "not_in_past"

    def check(self, ctx: BookingContext) -> None:
        if ctx.starts_at <= ctx.now:
            self.reject("You cannot book a time that has already passed.")


class BookingHorizonValidator(BookingValidator):
    rule = "booking_horizon"

    def check(self, ctx: BookingContext) -> None:
        limit = ctx.now + timedelta(days=ctx.settings.booking_horizon_days)
        if ctx.starts_at > limit:
            self.reject(f"You can book no more than {ctx.settings.booking_horizon_days} days ahead.")


class WorkingHoursValidator(BookingValidator):
    rule = "working_hours"

    def check(self, ctx: BookingContext) -> None:
        assert ctx.doctor is not None
        if not ctx.doctor.is_valid_slot(ctx.starts_at):
            self.reject("The selected time is outside the doctor's working hours.")


class SlotFreeValidator(BookingValidator):
    rule = "slot_free"

    def check(self, ctx: BookingContext) -> None:
        assert ctx.doctor is not None
        if ctx.appointments.is_doctor_slot_taken(ctx.doctor.id, ctx.starts_at):
            self.reject("This time is already taken. Please choose another one.")


class PatientOverlapValidator(BookingValidator):
    rule = "patient_overlap"

    def check(self, ctx: BookingContext) -> None:
        if ctx.appointments.patient_has_overlap(ctx.patient.id, ctx.starts_at, ctx.ends_at):
            self.reject("You already have another appointment at this time.")


class PatientLimitValidator(BookingValidator):
    rule = "active_limit"

    def check(self, ctx: BookingContext) -> None:
        limit = ctx.settings.max_active_appointments
        if ctx.appointments.count_active_future(ctx.patient.id, ctx.now) >= limit:
            self.reject(f"Active appointment limit reached ({limit}). Cancel an appointment you no longer need.")


def build_booking_chain() -> BookingValidator:
    """Order matters: cheap checks first, database queries last."""
    head = PatientActiveValidator()
    (head.set_next(DoctorAvailableValidator())
         .set_next(NotInPastValidator())
         .set_next(BookingHorizonValidator())
         .set_next(WorkingHoursValidator())
         .set_next(SlotFreeValidator())
         .set_next(PatientOverlapValidator())
         .set_next(PatientLimitValidator()))
    return head
