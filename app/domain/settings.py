"""Налаштування клініки, які адміністратор змінює через адмін-панель."""
from __future__ import annotations

from dataclasses import asdict, dataclass, fields


@dataclass
class ClinicSettings:
    reminder_hours_before: int = 24      # за скільки годин надсилати нагадування
    booking_horizon_days: int = 30       # на скільки днів уперед можна записатися
    max_active_appointments: int = 3     # ліміт активних записів одного пацієнта
    cancel_min_hours: int = 2            # пацієнт може скасувати не пізніше ніж за N год
    clinic_name: str = "MedBook"
    clinic_phone: str = "+380 32 000 00 00"
    clinic_address: str = "м. Львів, вул. Степана Бандери, 12"

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_mapping(cls, data: dict) -> "ClinicSettings":
        result = cls()
        for f in fields(cls):
            if f.name in data and data[f.name] is not None:
                default = getattr(result, f.name)
                setattr(result, f.name, type(default)(data[f.name]))
        return result
