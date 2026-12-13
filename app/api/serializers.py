"""Conversion of domain objects into JSON responses."""
from __future__ import annotations

from datetime import datetime
from typing import Iterable, Optional

from app.domain.entities import (AppointmentView, Doctor, Notification, Patient, Specialization, User,
                                 WorkingHours)
from app.services.booking.slots import Slot

API_DT = "%Y-%m-%dT%H:%M"


def dt(value: Optional[datetime]) -> Optional[str]:
    return value.strftime(API_DT) if value else None


def hours_to_list(hours: Iterable[WorkingHours]) -> list[dict]:
    return [{"weekday": h.weekday, "start": h.start.strftime("%H:%M"), "end": h.end.strftime("%H:%M")}
            for h in sorted(hours, key=lambda h: h.weekday)]


def user_to_dict(user: User) -> dict:
    data = {"id": user.id, "email": user.email, "full_name": user.full_name, "phone": user.phone,
            "role": user.role.value, "is_active": user.is_active, "created_at": dt(user.created_at)}
    if isinstance(user, Patient):
        data.update(birth_date=user.birth_date.isoformat() if user.birth_date else None,
                    preferred_channel=user.preferred_channel.value)
    if isinstance(user, Doctor):
        data.update(specialization_id=user.specialization_id, specialization_name=user.specialization_name,
                    room=user.room, bio=user.bio, experience_years=user.experience_years,
                    slot_minutes=user.slot_minutes)
    return data


def doctor_to_dict(doctor: Doctor) -> dict:
    return {"id": doctor.id, "full_name": doctor.full_name, "email": doctor.email, "phone": doctor.phone,
            "specialization_id": doctor.specialization_id, "specialization_name": doctor.specialization_name,
            "bio": doctor.bio, "room": doctor.room, "experience_years": doctor.experience_years,
            "slot_minutes": doctor.slot_minutes, "is_active": doctor.is_active,
            "working_hours": hours_to_list(doctor.working_hours)}


def specialization_to_dict(spec: Specialization) -> dict:
    return {"id": spec.id, "name": spec.name, "description": spec.description, "doctors_count": spec.doctors_count}


def appointment_to_dict(appt: AppointmentView, allowed_actions: list[str]) -> dict:
    return {"id": appt.id, "patient_id": appt.patient_id, "patient_name": appt.patient_name,
            "patient_phone": appt.patient_phone, "doctor_id": appt.doctor_id, "doctor_name": appt.doctor_name,
            "specialization_name": appt.specialization_name, "room": appt.room,
            "starts_at": dt(appt.starts_at), "ends_at": dt(appt.ends_at), "status": appt.status.value,
            "reason": appt.reason, "doctor_notes": appt.doctor_notes, "cancelled_by": appt.cancelled_by,
            "created_at": dt(appt.created_at), "allowed_actions": allowed_actions}


def notification_to_dict(n: Notification) -> dict:
    return {"id": n.id, "user_id": n.user_id, "user_name": n.user_name, "channel": n.channel.value,
            "recipient": n.recipient, "subject": n.subject, "body": n.body, "status": n.status,
            "event": n.event, "created_at": dt(n.created_at)}


def slot_to_dict(slot: Slot) -> dict:
    return {"start": dt(slot.start), "end": dt(slot.end), "available": slot.available}
