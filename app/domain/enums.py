"""Domain enumerations."""
from __future__ import annotations

from enum import Enum


class Role(str, Enum):
    PATIENT = "patient"
    DOCTOR = "doctor"
    ADMIN = "admin"


class AppointmentStatus(str, Enum):
    SCHEDULED = "scheduled"
    CONFIRMED = "confirmed"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    NO_SHOW = "no_show"

    @classmethod
    def active(cls) -> tuple["AppointmentStatus", ...]:
        return (cls.SCHEDULED, cls.CONFIRMED)


class NotificationChannel(str, Enum):
    EMAIL = "email"
    SMS = "sms"
    IN_APP = "in_app"


class ChannelPreference(str, Enum):
    """Channel through which the patient wants to receive reminders."""
    EMAIL = "email"
    SMS = "sms"
    BOTH = "both"

    def channels(self) -> list[NotificationChannel]:
        if self is ChannelPreference.BOTH:
            return [NotificationChannel.EMAIL, NotificationChannel.SMS]
        return [NotificationChannel(self.value)]
