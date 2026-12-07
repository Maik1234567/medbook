"""GoF Facade: єдина проста точка входу в підсистему запису до лікаря.

Контролерам (REST) не потрібно знати про ланцюжок валідаторів, будівельника,
стани, репозиторії, транзакції та шину подій — вони викликають один метод
фасаду: ``book()``, ``cancel()``, ``complete()``... (GRASP Controller,
Indirection, Low Coupling).
"""
from __future__ import annotations

import sqlite3
from datetime import date, datetime
from typing import Callable, Optional

from app.domain.appointment_states import CANCEL, COMPLETE, CONFIRM, NO_SHOW
from app.domain.clock import Clock
from app.domain.entities import Appointment, AppointmentView, Doctor, Patient, User
from app.domain.enums import Role
from app.domain.errors import BookingRejected, NotFoundError, PermissionDenied, ValidationError
from app.events import events as ev
from app.events.event_bus import EventBus
from app.infrastructure.database import Database

from .builder import AppointmentBuilder
from .policy import AppointmentPolicy
from .slots import Slot, SlotService
from .validators import BookingContext, BookingValidator


class BookingFacade:
    def __init__(self, db: Database, appointments, doctors, patients, settings_repo,
                 validator_chain: BookingValidator, policy: AppointmentPolicy,
                 slot_service: SlotService, bus: EventBus, clock: Clock) -> None:
        self._db = db
        self._appointments = appointments
        self._doctors = doctors
        self._patients = patients
        self._settings = settings_repo
        self._chain = validator_chain
        self._policy = policy
        self._slots = slot_service
        self._bus = bus
        self._clock = clock

    # ------------------------------------------------------------------ слоти
    def available_slots(self, doctor_id: int, day: date) -> tuple[Doctor, list[Slot]]:
        doctor = self._doctors.get_doctor(doctor_id)
        if doctor is None or not doctor.is_active:
            raise NotFoundError("Лікаря не знайдено")
        settings = self._settings.load()
        return doctor, self._slots.slots_for(doctor, day, self._clock.now(), settings.booking_horizon_days)

    # ---------------------------------------------------------------- запис
    def book(self, actor: User, doctor_id: int, starts_at: datetime, reason: str = "",
             patient_id: Optional[int] = None) -> AppointmentView:
        patient = self._resolve_patient(actor, patient_id)
        now = self._clock.now()
        with self._db.transaction():
            doctor = self._doctors.get_doctor(doctor_id)
            ctx = BookingContext(patient=patient, doctor=doctor, starts_at=starts_at, now=now,
                                 settings=self._settings.load(), appointments=self._appointments)
            self._chain.validate(ctx)                       # Chain of Responsibility
            appointment = (AppointmentBuilder()             # Builder
                           .for_patient(patient.id)
                           .with_doctor(doctor)
                           .starting_at(starts_at)
                           .with_reason(reason)
                           .created_at(now)
                           .build())
            try:
                self._appointments.add(appointment)
            except sqlite3.IntegrityError as exc:  # остання лінія захисту — унікальний індекс БД
                raise BookingRejected("Цей час щойно зайняли. Оберіть інший.", {"rule": "slot_free"}) from exc
        view = self._appointments.get(appointment.id)
        self._bus.publish(ev.AppointmentBooked(now, view, actor.role.value))  # Observer
        return view

    def _resolve_patient(self, actor: User, patient_id: Optional[int]) -> Patient:
        if actor.role is Role.PATIENT:
            return actor  # type: ignore[return-value]
        if actor.role is Role.ADMIN:
            if not patient_id:
                raise ValidationError("Оберіть пацієнта", {"field": "patient_id"})
            patient = self._patients.get_patient(patient_id)
            if patient is None:
                raise NotFoundError("Пацієнта не знайдено")
            return patient
        raise PermissionDenied("Лікар не може створювати записи")

    # ------------------------------------------------------- зміни стану
    def confirm(self, actor: User, appointment_id: int) -> AppointmentView:
        return self._transition(actor, appointment_id, CONFIRM, lambda a: a.confirm(), ev.AppointmentConfirmed)

    def cancel(self, actor: User, appointment_id: int) -> AppointmentView:
        return self._transition(actor, appointment_id, CANCEL, lambda a: a.cancel(actor.role),
                                ev.AppointmentCancelled)

    def complete(self, actor: User, appointment_id: int, notes: Optional[str] = None) -> AppointmentView:
        return self._transition(actor, appointment_id, COMPLETE, lambda a: a.complete(notes),
                                ev.AppointmentCompleted)

    def mark_no_show(self, actor: User, appointment_id: int) -> AppointmentView:
        return self._transition(actor, appointment_id, NO_SHOW, lambda a: a.mark_no_show(),
                                ev.AppointmentNoShow)

    def _transition(self, actor: User, appointment_id: int, action: str,
                    change: Callable[[Appointment], None], event_cls: type) -> AppointmentView:
        now = self._clock.now()
        with self._db.transaction():
            appt = self._get(appointment_id)
            self._policy.ensure(action, appt, actor, now, self._settings.load())
            change(appt)                     # State: перехід виконує поточний об'єкт-стан
            appt.updated_at = now
            self._appointments.save_state(appt)
        view = self._appointments.get(appointment_id)
        self._bus.publish(event_cls(now, view, actor.role.value))
        return view

    # ------------------------------------------------------------- читання
    def get_for(self, actor: User, appointment_id: int) -> AppointmentView:
        appt = self._get(appointment_id)
        if not self._policy.can_view(appt, actor):
            raise PermissionDenied("Немає доступу до цього запису")
        return appt

    def allowed_actions(self, actor: User, appt: Appointment) -> list[str]:
        return self.actions_resolver(actor)(appt)

    def actions_resolver(self, actor: User) -> Callable[[Appointment], list[str]]:
        """Повертає функцію для швидкого обчислення дозволених дій у списках."""
        now, settings = self._clock.now(), self._settings.load()
        return lambda appt: self._policy.allowed_actions(appt, actor, now, settings)

    def _get(self, appointment_id: int) -> AppointmentView:
        appt = self._appointments.get(appointment_id)
        if appt is None:
            raise NotFoundError("Запис не знайдено")
        return appt
