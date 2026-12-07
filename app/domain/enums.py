"""Перелічувані типи предметної області."""
from __future__ import annotations

from enum import Enum


class Role(str, Enum):
    PATIENT = "patient"
    DOCTOR = "doctor"
    ADMIN = "admin"


class AppointmentStatus(str, Enum):
    SCHEDULED = "scheduled"   # заплановано пацієнтом
    CONFIRMED = "confirmed"   # підтверджено лікарем / реєстратурою
    COMPLETED = "completed"   # прийом відбувся
    CANCELLED = "cancelled"   # скасовано
    NO_SHOW = "no_show"       # пацієнт не з'явився

    @classmethod
    def active(cls) -> tuple["AppointmentStatus", ...]:
        return (cls.SCHEDULED, cls.CONFIRMED)


class NotificationChannel(str, Enum):
    EMAIL = "email"
    SMS = "sms"
    IN_APP = "in_app"


class ChannelPreference(str, Enum):
    """Яким каналом пацієнт хоче отримувати нагадування."""
    EMAIL = "email"
    SMS = "sms"
    BOTH = "both"

    def channels(self) -> list[NotificationChannel]:
        if self is ChannelPreference.BOTH:
            return [NotificationChannel.EMAIL, NotificationChannel.SMS]
        return [NotificationChannel(self.value)]
