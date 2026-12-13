"""Notification texts for patients and doctors."""
from __future__ import annotations

from typing import Optional

from app.events import events as ev

WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def human_dt(dt) -> str:
    return f"{WEEKDAYS[dt.weekday()]} {dt:%d.%m.%Y} at {dt:%H:%M}"


PATIENT_TEMPLATES: dict[type, tuple[str, str]] = {
    ev.AppointmentBooked: (
        "Appointment booked",
        "You are booked with {doctor} ({spec}) on {when}, room {room}. "
        "You can cancel the appointment in your personal account."),
    ev.AppointmentConfirmed: (
        "Appointment confirmed",
        "Your appointment with {doctor} on {when} is confirmed. We look forward to seeing you in room {room}."),
    ev.AppointmentCancelled: (
        "Appointment cancelled",
        "Your appointment with {doctor} on {when} has been cancelled{by}. You can choose another time on the website."),
    ev.AppointmentCompleted: (
        "Appointment completed",
        "Thank you for visiting {doctor}. The conclusion and recommendations are available in your personal account."),
    ev.AppointmentNoShow: (
        "Missed appointment",
        "You did not attend your appointment with {doctor} on {when}. Please book again if needed."),
    ev.AppointmentReminderDue: (
        "Appointment reminder",
        "Reminder: on {when} you have an appointment with {doctor} ({spec}), room {room}. "
        "If you cannot come, please cancel the appointment in your personal account."),
}

DOCTOR_TEMPLATES: dict[type, tuple[str, str]] = {
    ev.AppointmentBooked: ("New appointment", "{patient} has booked {when}. Reason for visit: {reason}"),
    ev.AppointmentCancelled: ("Appointment cancelled", "The appointment of {patient} on {when} has been cancelled{by}."),
}

BY_LABELS = {"patient": " by the patient", "doctor": " by the doctor", "admin": " by reception"}


def _context(event: ev.AppointmentEvent) -> dict:
    a = event.appointment
    return {"doctor": a.doctor_name, "spec": a.specialization_name.lower(), "room": a.room or "—",
            "when": human_dt(a.starts_at), "patient": a.patient_name,
            "reason": a.reason or "not specified", "by": BY_LABELS.get(event.actor or "", "")}


def _render(table: dict, event: ev.AppointmentEvent) -> Optional[tuple[str, str]]:
    for cls in type(event).__mro__:
        if cls in table:
            subject, body = table[cls]
            return subject, body.format(**_context(event))
    return None


def patient_message(event: ev.AppointmentEvent) -> Optional[tuple[str, str]]:
    return _render(PATIENT_TEMPLATES, event)


def doctor_message(event: ev.AppointmentEvent) -> Optional[tuple[str, str]]:
    return _render(DOCTOR_TEMPLATES, event)


def welcome_message(name: str, clinic: str) -> tuple[str, str]:
    return (f"Welcome to {clinic}",
            f"Hello, {name}! You can now book doctors online and receive "
            f"appointment reminders.")
