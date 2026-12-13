"""Domain entities.

Entities depend on neither Flask nor SQLite: they are plain Python classes
(dataclasses). Business rules about an entity's data live in the entity
itself (GRASP Information Expert).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from typing import ClassVar, Optional

from .appointment_states import AppointmentState, state_for
from .enums import AppointmentStatus, ChannelPreference, NotificationChannel, Role

DATETIME_FMT = "%Y-%m-%dT%H:%M"
TIME_FMT = "%H:%M"


@dataclass
class User:
    role: ClassVar[Role]

    id: Optional[int] = None
    email: str = ""
    full_name: str = ""
    phone: str = ""
    password_hash: str = field(default="", repr=False)
    is_active: bool = True
    created_at: Optional[datetime] = None

    def can_login(self) -> bool:
        return self.is_active

    def has_role(self, *roles: Role) -> bool:
        return self.role in roles


@dataclass
class Patient(User):
    role: ClassVar[Role] = Role.PATIENT

    birth_date: Optional[date] = None
    preferred_channel: ChannelPreference = ChannelPreference.EMAIL

    def notification_channels(self) -> list[NotificationChannel]:
        """Reminder channels: the one chosen by the patient plus, always, the in-app notification."""
        return self.preferred_channel.channels() + [NotificationChannel.IN_APP]


@dataclass
class WorkingHours:
    weekday: int
    start: time
    end: time
    doctor_id: Optional[int] = None

    def __post_init__(self) -> None:
        if not 0 <= self.weekday <= 6:
            raise ValueError("weekday must be in 0..6")
        if self.start >= self.end:
            raise ValueError("start must be before end")


@dataclass
class Doctor(User):
    role: ClassVar[Role] = Role.DOCTOR

    specialization_id: Optional[int] = None
    specialization_name: str = ""
    bio: str = ""
    room: str = ""
    experience_years: int = 0
    slot_minutes: int = 30
    working_hours: list[WorkingHours] = field(default_factory=list)

    def hours_for(self, day: date) -> Optional[WorkingHours]:
        return next((wh for wh in self.working_hours if wh.weekday == day.weekday()), None)

    def slot_starts(self, day: date) -> list[datetime]:
        """All possible appointment start times on the given day (Information Expert:
        the doctor knows their own schedule)."""
        hours = self.hours_for(day)
        if hours is None:
            return []
        step = timedelta(minutes=self.slot_minutes)
        current = datetime.combine(day, hours.start)
        end = datetime.combine(day, hours.end)
        result = []
        while current + step <= end:
            result.append(current)
            current += step
        return result

    def is_valid_slot(self, starts_at: datetime) -> bool:
        return starts_at in self.slot_starts(starts_at.date())


@dataclass
class Admin(User):
    role: ClassVar[Role] = Role.ADMIN


@dataclass
class Specialization:
    id: Optional[int] = None
    name: str = ""
    description: str = ""
    doctors_count: int = 0


@dataclass
class Appointment:
    """An appointment. Its behaviour depends on its state (GoF State)."""

    patient_id: int
    doctor_id: int
    starts_at: datetime
    ends_at: datetime
    status: AppointmentStatus = AppointmentStatus.SCHEDULED
    reason: str = ""
    doctor_notes: Optional[str] = None
    cancelled_by: Optional[str] = None
    reminder_sent_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    id: Optional[int] = None

    @property
    def state(self) -> AppointmentState:
        return state_for(self.status)

    def confirm(self) -> None:
        self.state.confirm(self)

    def cancel(self, by: Role) -> None:
        self.state.cancel(self, by)

    def complete(self, notes: Optional[str] = None) -> None:
        self.state.complete(self, notes)

    def mark_no_show(self) -> None:
        self.state.mark_no_show(self)

    def transition_to(self, status: AppointmentStatus) -> None:
        """Called only by state objects."""
        self.status = status

    @property
    def is_active(self) -> bool:
        return self.status in AppointmentStatus.active()

    def hours_until_start(self, now: datetime) -> float:
        return (self.starts_at - now).total_seconds() / 3600

    def overlaps(self, other_start: datetime, other_end: datetime) -> bool:
        return self.starts_at < other_end and other_start < self.ends_at


@dataclass
class AppointmentView(Appointment):
    """Read model: an appointment together with patient and doctor names (for lists)."""

    patient_name: str = ""
    patient_phone: str = ""
    patient_email: str = ""
    doctor_name: str = ""
    specialization_name: str = ""
    room: str = ""


@dataclass
class Notification:
    user_id: int
    channel: NotificationChannel
    subject: str
    body: str
    status: str = "sent"
    recipient: str = ""
    event: str = ""
    created_at: Optional[datetime] = None
    id: Optional[int] = None
    user_name: str = ""


@dataclass(frozen=True)
class Message:
    """Value Object: a message to be delivered to a user."""

    user_id: int
    subject: str
    body: str
    event: str = ""
    email: str = ""
    phone: str = ""
