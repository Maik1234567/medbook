"""REST API input schemas (DTOs) validated with pydantic."""
from __future__ import annotations

from datetime import date, datetime
from typing import Any, List, Literal, Optional, Type, TypeVar

from pydantic import BaseModel, ConfigDict, Field, ValidationError as PydanticError, field_validator

from app.domain.errors import ValidationError

EMAIL = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
PHONE = r"^\+?[0-9 ()\-]{10,20}$"
TIME = r"^([01]\d|2[0-3]):[0-5]\d$"

M = TypeVar("M", bound=BaseModel)


class Schema(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="ignore")


class RegisterIn(Schema):
    full_name: str = Field(min_length=3, max_length=120)
    email: str = Field(pattern=EMAIL, max_length=120)
    phone: str = Field(pattern=PHONE)
    birth_date: Optional[date] = None
    password: str = Field(min_length=6, max_length=128)


class LoginIn(Schema):
    email: str = Field(min_length=3)
    password: str = Field(min_length=1)


class ProfileIn(Schema):
    full_name: Optional[str] = Field(default=None, min_length=3, max_length=120)
    phone: Optional[str] = Field(default=None, pattern=PHONE)
    birth_date: Optional[date] = None
    preferred_channel: Optional[Literal["email", "sms", "both"]] = None
    bio: Optional[str] = Field(default=None, max_length=2000)


class BookIn(Schema):
    doctor_id: int
    starts_at: datetime
    reason: str = Field(default="", max_length=500)
    patient_id: Optional[int] = None


class CompleteIn(Schema):
    notes: Optional[str] = Field(default=None, max_length=2000)


class SpecializationIn(Schema):
    name: str = Field(min_length=2, max_length=80)
    description: Optional[str] = Field(default="", max_length=500)


class WorkingHoursIn(Schema):
    weekday: int = Field(ge=0, le=6)
    start: str = Field(pattern=TIME)
    end: str = Field(pattern=TIME)


class DoctorCreateIn(Schema):
    full_name: str = Field(min_length=3, max_length=120)
    email: str = Field(pattern=EMAIL)
    phone: Optional[str] = Field(default="", max_length=20)
    password: str = Field(min_length=6)
    specialization_id: int
    room: Optional[str] = Field(default="", max_length=20)
    bio: Optional[str] = Field(default="", max_length=2000)
    experience_years: int = Field(default=0, ge=0, le=70)
    slot_minutes: int = Field(default=30, ge=10, le=120)
    working_hours: Optional[List[WorkingHoursIn]] = None


class DoctorUpdateIn(Schema):
    full_name: Optional[str] = Field(default=None, min_length=3, max_length=120)
    email: Optional[str] = Field(default=None, pattern=EMAIL)
    phone: Optional[str] = Field(default=None, max_length=20)
    specialization_id: Optional[int] = None
    room: Optional[str] = Field(default=None, max_length=20)
    bio: Optional[str] = Field(default=None, max_length=2000)
    experience_years: Optional[int] = Field(default=None, ge=0, le=70)
    slot_minutes: Optional[int] = Field(default=None, ge=10, le=120)
    is_active: Optional[bool] = None
    working_hours: Optional[List[WorkingHoursIn]] = None


class PatientPatchIn(Schema):
    is_active: bool


class PatientAdminCreateIn(Schema):
    """Patient registration by an administrator (e.g. when the patient calls the clinic)."""
    full_name: str = Field(min_length=3, max_length=120)
    email: str = Field(pattern=EMAIL, max_length=120)
    phone: str = Field(pattern=PHONE)
    birth_date: Optional[date] = None
    preferred_channel: Literal["email", "sms", "both"] = "sms"
    password: Optional[str] = Field(default=None, min_length=6, max_length=128)


class PatientAdminUpdateIn(Schema):
    full_name: Optional[str] = Field(default=None, min_length=3, max_length=120)
    email: Optional[str] = Field(default=None, pattern=EMAIL, max_length=120)
    phone: Optional[str] = Field(default=None, pattern=PHONE)
    birth_date: Optional[date] = None
    preferred_channel: Optional[Literal["email", "sms", "both"]] = None
    is_active: Optional[bool] = None


class SettingsIn(Schema):
    reminder_hours_before: Optional[int] = Field(default=None, ge=1, le=168)
    booking_horizon_days: Optional[int] = Field(default=None, ge=1, le=365)
    max_active_appointments: Optional[int] = Field(default=None, ge=1, le=50)
    cancel_min_hours: Optional[int] = Field(default=None, ge=0, le=72)
    clinic_name: Optional[str] = Field(default=None, min_length=2, max_length=80)
    clinic_phone: Optional[str] = Field(default=None, max_length=30)
    clinic_address: Optional[str] = Field(default=None, max_length=200)

    @field_validator("clinic_name", "clinic_phone", "clinic_address")
    @classmethod
    def not_blank(cls, v: Optional[str]) -> Optional[str]:
        return v or None


FIELD_LABELS = {
    "full_name": "ПІБ", "email": "E-mail", "phone": "Телефон", "birth_date": "Дата народження",
    "password": "Пароль", "starts_at": "Час прийому", "doctor_id": "Лікар", "name": "Назва",
    "specialization_id": "Спеціалізація", "slot_minutes": "Тривалість прийому",
    "experience_years": "Стаж", "start": "Початок", "end": "Кінець", "weekday": "День тижня",
}

ERROR_MESSAGES = {
    "missing": "Обов'язкове поле", "string_pattern_mismatch": "Некоректний формат",
    "string_too_short": "Занадто коротке значення", "string_too_long": "Занадто довге значення",
    "date_from_datetime_parsing": "Некоректна дата", "date_parsing": "Некоректна дата",
    "datetime_parsing": "Некоректні дата й час", "datetime_from_date_parsing": "Некоректні дата й час",
    "int_parsing": "Має бути цілим числом", "greater_than_equal": "Значення замале",
    "less_than_equal": "Значення завелике", "literal_error": "Недопустиме значення",
}


def parse(model: Type[M], data: Any, *, partial_fields: bool = False) -> M:
    """Converts pydantic errors into a domain ValidationError with per-field details."""
    try:
        return model.model_validate(data if data is not None else {})
    except PydanticError as exc:
        fields = {}
        for err in exc.errors():
            name = ".".join(str(p) for p in err["loc"]) or "body"
            fields[name] = ERROR_MESSAGES.get(err["type"], err["msg"])
        first = exc.errors()[0]
        field_name = str(first["loc"][-1]) if first["loc"] else ""
        label = FIELD_LABELS.get(field_name, field_name)
        raise ValidationError(f"Перевірте поле «{label}»" if label else "Некоректні дані запиту",
                              {"fields": fields}) from exc
