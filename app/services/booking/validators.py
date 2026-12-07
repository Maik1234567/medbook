"""GoF Chain of Responsibility: перевірка запиту на запис до лікаря.

Кожне бізнес-правило — окремий маленький клас (SRP). Ланцюжок збирається
один раз у ``build_booking_chain``; щоб додати нове правило (наприклад,
«не більше 2 записів до одного лікаря на тиждень»), достатньо написати новий
клас і вставити його в ланцюжок, не змінюючи наявні (OCP).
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
    appointments: object  # AppointmentRepository (передається, щоб правила могли звертатися до БД)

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
        return validator  # дозволяє писати a.set_next(b).set_next(c)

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
            self.reject("Обліковий запис пацієнта заблоковано. Зверніться до реєстратури.")


class DoctorAvailableValidator(BookingValidator):
    rule = "doctor_available"

    def check(self, ctx: BookingContext) -> None:
        if ctx.doctor is None or not ctx.doctor.is_active:
            self.reject("Лікар недоступний для запису.")


class NotInPastValidator(BookingValidator):
    rule = "not_in_past"

    def check(self, ctx: BookingContext) -> None:
        if ctx.starts_at <= ctx.now:
            self.reject("Не можна записатися на час, що вже минув.")


class BookingHorizonValidator(BookingValidator):
    rule = "booking_horizon"

    def check(self, ctx: BookingContext) -> None:
        limit = ctx.now + timedelta(days=ctx.settings.booking_horizon_days)
        if ctx.starts_at > limit:
            self.reject(f"Записатися можна не більше ніж на {ctx.settings.booking_horizon_days} днів уперед.")


class WorkingHoursValidator(BookingValidator):
    rule = "working_hours"

    def check(self, ctx: BookingContext) -> None:
        assert ctx.doctor is not None
        if not ctx.doctor.is_valid_slot(ctx.starts_at):
            self.reject("Обраний час не входить у графік прийому лікаря.")


class SlotFreeValidator(BookingValidator):
    rule = "slot_free"

    def check(self, ctx: BookingContext) -> None:
        assert ctx.doctor is not None
        if ctx.appointments.is_doctor_slot_taken(ctx.doctor.id, ctx.starts_at):
            self.reject("Цей час уже зайнятий. Оберіть, будь ласка, інший.")


class PatientOverlapValidator(BookingValidator):
    rule = "patient_overlap"

    def check(self, ctx: BookingContext) -> None:
        if ctx.appointments.patient_has_overlap(ctx.patient.id, ctx.starts_at, ctx.ends_at):
            self.reject("У вас уже є інший запис на цей час.")


class PatientLimitValidator(BookingValidator):
    rule = "active_limit"

    def check(self, ctx: BookingContext) -> None:
        limit = ctx.settings.max_active_appointments
        if ctx.appointments.count_active_future(ctx.patient.id, ctx.now) >= limit:
            self.reject(f"Досягнуто ліміт активних записів ({limit}). Скасуйте непотрібний запис.")


def build_booking_chain() -> BookingValidator:
    """Порядок важливий: дешеві перевірки — першими, запити до БД — останніми."""
    head = PatientActiveValidator()
    (head.set_next(DoctorAvailableValidator())
         .set_next(NotInPastValidator())
         .set_next(BookingHorizonValidator())
         .set_next(WorkingHoursValidator())
         .set_next(SlotFreeValidator())
         .set_next(PatientOverlapValidator())
         .set_next(PatientLimitValidator()))
    return head
