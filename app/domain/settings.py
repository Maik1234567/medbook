"""Clinic settings that the administrator changes in the admin panel."""
from __future__ import annotations

from dataclasses import asdict, dataclass, fields


@dataclass
class ClinicSettings:
    reminder_hours_before: int = 24
    booking_horizon_days: int = 30
    max_active_appointments: int = 5
    cancel_min_hours: int = 2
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
