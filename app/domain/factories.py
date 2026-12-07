"""Фабрика користувачів: створює об'єкт потрібного підкласу User за роллю.

Клієнтський код (репозиторій, сервіс реєстрації) не знає про конкретні класи
Patient / Doctor / Admin і не містить розгалужень if role == ... (OCP).
"""
from __future__ import annotations

from typing import Any

from .entities import Admin, Doctor, Patient, User
from .enums import Role


class UserFactory:
    _registry: dict[Role, type[User]] = {
        Role.PATIENT: Patient,
        Role.DOCTOR: Doctor,
        Role.ADMIN: Admin,
    }

    @classmethod
    def register(cls, role: Role, user_cls: type[User]) -> None:
        cls._registry[role] = user_cls

    @classmethod
    def create(cls, role: Role | str, **fields: Any) -> User:
        try:
            user_cls = cls._registry[Role(role)]
        except (KeyError, ValueError) as exc:
            raise ValueError(f"Unknown role: {role}") from exc
        return user_cls(**fields)
