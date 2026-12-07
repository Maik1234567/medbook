"""Обчислення вільних слотів для запису."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta

from app.domain.entities import Doctor


@dataclass(frozen=True)
class Slot:
    start: datetime
    end: datetime
    available: bool


class SlotService:
    def __init__(self, appointments) -> None:
        self._appointments = appointments

    def slots_for(self, doctor: Doctor, day: date, now: datetime, horizon_days: int) -> list[Slot]:
        busy = self._appointments.doctor_busy_starts(doctor.id, day)
        limit = now + timedelta(days=horizon_days)
        step = timedelta(minutes=doctor.slot_minutes)
        return [Slot(start, start + step, available=(start not in busy and now < start <= limit))
                for start in doctor.slot_starts(day)]
