"""User factory: creates an object of the right User subclass for a role.

Client code (repository, registration service) knows nothing about the concrete
Patient / Doctor / Admin classes and has no if role == ... branches (OCP).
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
