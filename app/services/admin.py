"""Сервіс адміністрування клініки: лікарі, спеціалізації, пацієнти, налаштування."""
from __future__ import annotations

import secrets
from datetime import datetime, time, timedelta
from typing import Optional

from app.domain.clock import Clock
from app.domain.entities import Doctor, Patient, Specialization, WorkingHours
from app.domain.enums import ChannelPreference, Role
from app.domain.errors import ConflictError, NotFoundError, ValidationError
from app.domain.factories import UserFactory
from app.domain.settings import ClinicSettings

from .accounts import PasswordHasher


class ClinicAdminService:
    def __init__(self, users, doctors, patients, specializations, appointments, notifications,
                 settings_repo, hasher: PasswordHasher, clock: Clock) -> None:
        self._users = users
        self._doctors = doctors
        self._patients = patients
        self._specs = specializations
        self._appointments = appointments
        self._notifications = notifications
        self._settings = settings_repo
        self._hasher = hasher
        self._clock = clock

    # ------------------------------------------------------- спеціалізації
    def create_specialization(self, name: str, description: str = "") -> Specialization:
        if self._specs.name_exists(name):
            raise ConflictError("Така спеціалізація вже існує", {"field": "name"})
        spec = self._specs.add(Specialization(name=name, description=description or ""))
        return self._specs.get(spec.id)

    def update_specialization(self, spec_id: int, name: str, description: str = "") -> Specialization:
        self._require_spec(spec_id)
        if self._specs.name_exists(name, exclude_id=spec_id):
            raise ConflictError("Така спеціалізація вже існує", {"field": "name"})
        self._specs.update(Specialization(id=spec_id, name=name, description=description or ""))
        return self._specs.get(spec_id)

    def delete_specialization(self, spec_id: int) -> None:
        self._require_spec(spec_id)
        if self._specs.has_doctors(spec_id):
            raise ConflictError("Неможливо видалити: до спеціалізації прив'язані лікарі")
        self._specs.delete(spec_id)

    def _require_spec(self, spec_id: Optional[int]) -> Specialization:
        spec = self._specs.get(spec_id) if spec_id else None
        if spec is None:
            raise NotFoundError("Спеціалізацію не знайдено", {"field": "specialization_id"})
        return spec

    # --------------------------------------------------------------- лікарі
    def create_doctor(self, data: dict) -> Doctor:
        if self._users.email_exists(data["email"]):
            raise ConflictError("Користувач з таким e-mail уже існує", {"field": "email"})
        self._require_spec(data["specialization_id"])
        doctor = UserFactory.create(
            Role.DOCTOR, full_name=data["full_name"], email=data["email"], phone=data.get("phone") or "",
            password_hash=self._hasher.hash(data["password"]), specialization_id=data["specialization_id"],
            room=data.get("room") or "", bio=data.get("bio") or "",
            experience_years=data.get("experience_years", 0), slot_minutes=data.get("slot_minutes", 30),
            working_hours=self._to_hours(data.get("working_hours") or []), created_at=self._clock.now())
        self._users.add(doctor)
        return self._doctors.get_doctor(doctor.id)

    def update_doctor(self, doctor_id: int, data: dict) -> Doctor:
        doctor = self.get_doctor(doctor_id)
        if "email" in data and self._users.email_exists(data["email"], exclude_id=doctor_id):
            raise ConflictError("Користувач з таким e-mail уже існує", {"field": "email"})
        if "specialization_id" in data:
            self._require_spec(data["specialization_id"])
        for key in ("full_name", "email", "phone", "specialization_id", "room", "bio",
                    "experience_years", "slot_minutes", "is_active"):
            if key in data and data[key] is not None:
                setattr(doctor, key, data[key])
        self._users.update(doctor)
        if data.get("working_hours") is not None:
            self._doctors.set_working_hours(doctor_id, self._to_hours(data["working_hours"]))
        return self.get_doctor(doctor_id)

    def set_working_hours(self, doctor_id: int, hours: list[dict]) -> Doctor:
        self.get_doctor(doctor_id)
        self._doctors.set_working_hours(doctor_id, self._to_hours(hours))
        return self.get_doctor(doctor_id)

    def deactivate_doctor(self, doctor_id: int) -> None:
        doctor = self.get_doctor(doctor_id)
        doctor.is_active = False
        self._users.update(doctor)

    def get_doctor(self, doctor_id: int) -> Doctor:
        doctor = self._doctors.get_doctor(doctor_id)
        if doctor is None:
            raise NotFoundError("Лікаря не знайдено")
        return doctor

    @staticmethod
    def _to_hours(items: list[dict]) -> list[WorkingHours]:
        result, seen = [], set()
        for item in items:
            weekday = int(item["weekday"])
            if weekday in seen:
                raise ValidationError("День тижня повторюється в графіку", {"weekday": weekday})
            seen.add(weekday)
            try:
                result.append(WorkingHours(weekday, time.fromisoformat(item["start"]), time.fromisoformat(item["end"])))
            except ValueError as exc:
                raise ValidationError("Некоректний графік: початок має бути раніше за кінець",
                                      {"weekday": weekday}) from exc
        return result

    # ------------------------------------------------------------- пацієнти
    def create_patient(self, data: dict) -> tuple[Patient, Optional[str]]:
        """Реєструє пацієнта від імені реєстратури. Якщо пароль не задано, генерує
        тимчасовий і повертає його, щоб передати пацієнту."""
        if self._users.email_exists(data["email"]):
            raise ConflictError("Користувач з таким e-mail уже існує", {"field": "email"})
        self._check_birth_date(data.get("birth_date"))
        temporary = None if data.get("password") else secrets.token_urlsafe(6)
        patient = UserFactory.create(
            Role.PATIENT, full_name=data["full_name"], email=data["email"], phone=data["phone"],
            password_hash=self._hasher.hash(data.get("password") or temporary),
            birth_date=data.get("birth_date"),
            preferred_channel=ChannelPreference(data.get("preferred_channel") or "sms"),
            created_at=self._clock.now())
        self._users.add(patient)
        return self._patients.get_patient(patient.id), temporary

    def update_patient(self, patient_id: int, data: dict) -> Patient:
        patient = self._patients.get_patient(patient_id)
        if patient is None:
            raise NotFoundError("Пацієнта не знайдено")
        if data.get("email") and self._users.email_exists(data["email"], exclude_id=patient_id):
            raise ConflictError("Користувач з таким e-mail уже існує", {"field": "email"})
        if "birth_date" in data:
            self._check_birth_date(data["birth_date"])
            patient.birth_date = data["birth_date"]
        for key in ("full_name", "email", "phone", "is_active"):
            if data.get(key) is not None:
                setattr(patient, key, data[key])
        if data.get("preferred_channel"):
            patient.preferred_channel = ChannelPreference(data["preferred_channel"])
        self._users.update(patient)
        return self._patients.get_patient(patient_id)

    def _check_birth_date(self, birth_date) -> None:
        if birth_date and birth_date > self._clock.today():
            raise ValidationError("Дата народження не може бути в майбутньому", {"field": "birth_date"})

    def set_patient_active(self, patient_id: int, active: bool) -> Patient:
        patient = self._patients.get_patient(patient_id)
        if patient is None:
            raise NotFoundError("Пацієнта не знайдено")
        patient.is_active = active
        self._users.update(patient)
        return patient

    # ---------------------------------------------------------- налаштування
    def get_settings(self) -> ClinicSettings:
        return self._settings.load()

    def update_settings(self, data: dict) -> ClinicSettings:
        merged = {**self._settings.load().to_dict(), **{k: v for k, v in data.items() if v is not None}}
        return self._settings.save(ClinicSettings.from_mapping(merged))

    # ----------------------------------------------------------- статистика
    def stats(self) -> dict:
        now = self._clock.now()
        today = datetime.combine(now.date(), time.min)
        month_start = today.replace(day=1)
        return {
            "patients": self._users.count_by_role(Role.PATIENT),
            "doctors": self._users.count_by_role(Role.DOCTOR),
            "appointments_today": self._appointments.count_between(today, today + timedelta(days=1)),
            "appointments_upcoming": self._appointments.count_between(now, now + timedelta(days=365),
                                                                      active_only=True),
            "notifications_sent": self._notifications.count_sent(),
            "new_patients_month": len(self._patients.registrations_between(month_start.date(), now.date())),
        }
