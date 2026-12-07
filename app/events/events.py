"""Доменні події — факти, що вже відбулися в системі."""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from app.domain.entities import AppointmentView, Patient


@dataclass(frozen=True)
class DomainEvent:
    occurred_at: datetime

    @classmethod
    def event_name(cls) -> str:
        """AppointmentBooked -> appointment_booked"""
        return re.sub(r"(?<!^)(?=[A-Z])", "_", cls.__name__).lower()

    def payload(self) -> dict:
        return {}


@dataclass(frozen=True)
class AppointmentEvent(DomainEvent):
    appointment: AppointmentView
    actor: Optional[str] = None  # роль того, хто ініціював подію

    def payload(self) -> dict:
        a = self.appointment
        return {"appointment_id": a.id, "patient": a.patient_name, "doctor": a.doctor_name,
                "starts_at": a.starts_at.strftime("%Y-%m-%d %H:%M"), "status": a.status.value,
                "actor": self.actor}


class AppointmentBooked(AppointmentEvent): ...
class AppointmentConfirmed(AppointmentEvent): ...
class AppointmentCancelled(AppointmentEvent): ...
class AppointmentCompleted(AppointmentEvent): ...
class AppointmentNoShow(AppointmentEvent): ...
class AppointmentReminderDue(AppointmentEvent): ...


@dataclass(frozen=True)
class PatientRegistered(DomainEvent):
    patient: Patient

    def payload(self) -> dict:
        return {"patient_id": self.patient.id, "patient": self.patient.full_name}
