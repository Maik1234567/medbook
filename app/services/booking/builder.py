"""GoF Builder: step-by-step creation of an appointment.

An appointment has many fields, some of them computed (end time comes from
the doctor's appointment length, status and timestamps have defaults).
The Builder offers a readable fluent interface and guarantees that the result
is always a valid object (GRASP Creator).

    appt = (AppointmentBuilder()
            .for_patient(patient.id)
            .with_doctor(doctor)
            .starting_at(datetime(2026, 12, 8, 9, 0))
            .with_reason("Chest pain")
            .build())
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Optional

from app.domain.entities import Appointment, Doctor
from app.domain.enums import AppointmentStatus
from app.domain.errors import ValidationError

MAX_REASON_LEN = 500


class AppointmentBuilder:
    def __init__(self) -> None:
        self._patient_id: Optional[int] = None
        self._doctor_id: Optional[int] = None
        self._duration: Optional[int] = None
        self._starts_at: Optional[datetime] = None
        self._reason = ""
        self._status = AppointmentStatus.SCHEDULED
        self._notes: Optional[str] = None
        self._created_at: Optional[datetime] = None

    def for_patient(self, patient_id: int) -> "AppointmentBuilder":
        self._patient_id = patient_id
        return self

    def with_doctor(self, doctor: Doctor) -> "AppointmentBuilder":
        self._doctor_id = doctor.id
        if self._duration is None:
            self._duration = doctor.slot_minutes
        return self

    def starting_at(self, moment: datetime) -> "AppointmentBuilder":
        self._starts_at = moment.replace(second=0, microsecond=0)
        return self

    def lasting(self, minutes: int) -> "AppointmentBuilder":
        self._duration = minutes
        return self

    def with_reason(self, reason: Optional[str]) -> "AppointmentBuilder":
        self._reason = (reason or "").strip()
        return self

    def with_status(self, status: AppointmentStatus, notes: Optional[str] = None) -> "AppointmentBuilder":
        """Used to import historical data (seed)."""
        self._status = status
        self._notes = notes
        return self

    def created_at(self, moment: datetime) -> "AppointmentBuilder":
        self._created_at = moment
        return self

    def build(self) -> Appointment:
        missing = [name for name, value in (("patient", self._patient_id), ("doctor", self._doctor_id),
                                            ("starts_at", self._starts_at)) if value is None]
        if missing:
            raise ValidationError("Incomplete appointment data", {"missing": missing})
        if len(self._reason) > MAX_REASON_LEN:
            raise ValidationError(f"Reason for visit is too long (max {MAX_REASON_LEN} characters)")
        assert self._starts_at is not None
        created = self._created_at or datetime.now().replace(microsecond=0)
        return Appointment(
            patient_id=self._patient_id,  # type: ignore[arg-type]
            doctor_id=self._doctor_id,  # type: ignore[arg-type]
            starts_at=self._starts_at,
            ends_at=self._starts_at + timedelta(minutes=self._duration or 30),
            status=self._status, reason=self._reason, doctor_notes=self._notes,
            created_at=created, updated_at=created,
        )
