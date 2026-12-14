"""Notification texts for patients and doctors."""
from __future__ import annotations

from typing import Optional

from app.events import events as ev

WEEKDAYS = ["пн", "вт", "ср", "чт", "пт", "сб", "нд"]


def human_dt(dt) -> str:
    return f"{dt:%d.%m.%Y} ({WEEKDAYS[dt.weekday()]}) о {dt:%H:%M}"


PATIENT_TEMPLATES: dict[type, tuple[str, str]] = {
    ev.AppointmentBooked: (
        "Запис на прийом створено",
        "Ви записані до лікаря {doctor} ({spec}) на {when}, кабінет {room}. "
        "Скасувати запис можна в особистому кабінеті."),
    ev.AppointmentConfirmed: (
        "Запис підтверджено",
        "Ваш запис до лікаря {doctor} на {when} підтверджено. Чекаємо на вас у кабінеті {room}."),
    ev.AppointmentCancelled: (
        "Запис скасовано",
        "Запис до лікаря {doctor} на {when} скасовано{by}. Ви можете обрати інший час на сайті."),
    ev.AppointmentCompleted: (
        "Прийом завершено",
        "Дякуємо за візит до лікаря {doctor}. Висновок і рекомендації доступні в особистому кабінеті."),
    ev.AppointmentNoShow: (
        "Пропущений прийом",
        "Ви не з'явилися на прийом до лікаря {doctor} {when}. За потреби запишіться повторно."),
    ev.AppointmentReminderDue: (
        "Нагадування про прийом",
        "Нагадуємо: {when} у вас прийом у лікаря {doctor} ({spec}), кабінет {room}. "
        "Якщо не зможете прийти, скасуйте запис в особистому кабінеті."),
}

DOCTOR_TEMPLATES: dict[type, tuple[str, str]] = {
    ev.AppointmentBooked: ("Новий запис", "{patient} записаний(-а) на {when}. Причина звернення: {reason}"),
    ev.AppointmentCancelled: ("Запис скасовано", "Запис пацієнта {patient} на {when} скасовано{by}."),
}

BY_LABELS = {"patient": " пацієнтом", "doctor": " лікарем", "admin": " реєстратурою"}


def _context(event: ev.AppointmentEvent) -> dict:
    a = event.appointment
    return {"doctor": a.doctor_name, "spec": a.specialization_name.lower(), "room": a.room or "—",
            "when": human_dt(a.starts_at), "patient": a.patient_name,
            "reason": a.reason or "не вказано", "by": BY_LABELS.get(event.actor or "", "")}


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
    return (f"Ласкаво просимо до {clinic}",
            f"Вітаємо, {name}! Тепер ви можете записуватися до лікарів онлайн і отримувати "
            f"нагадування про прийоми.")
