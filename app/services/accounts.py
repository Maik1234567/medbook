"""Облікові записи: реєстрація, вхід (JWT), профіль користувача."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Optional

import jwt
from werkzeug.security import check_password_hash, generate_password_hash

from app.domain.clock import Clock
from app.domain.entities import Doctor, Patient, User
from app.domain.enums import ChannelPreference, Role
from app.domain.errors import AuthenticationError, ConflictError, ValidationError
from app.domain.factories import UserFactory
from app.events import events as ev
from app.events.event_bus import EventBus


class PasswordHasher:
    METHOD = "pbkdf2:sha256:600000"

    def hash(self, password: str) -> str:
        return generate_password_hash(password, method=self.METHOD)

    def verify(self, password_hash: str, password: str) -> bool:
        return check_password_hash(password_hash, password)


class TokenService:
    def __init__(self, secret: str, ttl_hours: int, clock: Clock) -> None:
        self._secret, self._ttl, self._clock = secret, ttl_hours, clock

    def issue(self, user: User) -> str:
        now = self._clock.now()
        payload = {"sub": str(user.id), "role": user.role.value,
                   "iat": int(now.timestamp()), "exp": int((now + timedelta(hours=self._ttl)).timestamp())}
        return jwt.encode(payload, self._secret, algorithm="HS256")

    def decode(self, token: str) -> int:
        try:
            # Строк дії перевіряємо самі за годинником застосунку (Clock), а не за системним часом:
            # так поведінка однакова в робочому режимі й у тестах із «замороженим» часом.
            payload = jwt.decode(token, self._secret, algorithms=["HS256"],
                                 options={"verify_exp": False, "verify_iat": False, "require": ["exp", "sub"]})
        except jwt.InvalidTokenError as exc:
            raise AuthenticationError("Недійсний токен доступу") from exc
        if int(payload["exp"]) <= int(self._clock.now().timestamp()):
            raise AuthenticationError("Сесія завершилась, увійдіть знову")
        return int(payload["sub"])


class AuthService:
    def __init__(self, users, hasher: PasswordHasher, tokens: TokenService, bus: EventBus, clock: Clock) -> None:
        self._users = users
        self._hasher = hasher
        self._tokens = tokens
        self._bus = bus
        self._clock = clock

    def register_patient(self, full_name: str, email: str, phone: str, password: str,
                         birth_date: Optional[date]) -> tuple[str, Patient]:
        if self._users.email_exists(email):
            raise ConflictError("Користувач з таким e-mail уже зареєстрований", {"field": "email"})
        if birth_date and birth_date > self._clock.today():
            raise ValidationError("Дата народження не може бути в майбутньому", {"field": "birth_date"})
        patient = UserFactory.create(Role.PATIENT, full_name=full_name, email=email, phone=phone,
                                     password_hash=self._hasher.hash(password), birth_date=birth_date,
                                     created_at=self._clock.now())
        self._users.add(patient)
        self._bus.publish(ev.PatientRegistered(self._clock.now(), patient))
        return self._tokens.issue(patient), patient  # type: ignore[return-value]

    def login(self, email: str, password: str) -> tuple[str, User]:
        user = self._users.get_by_email(email)
        if user is None or not self._hasher.verify(user.password_hash, password):
            raise AuthenticationError("Невірний e-mail або пароль")
        if not user.can_login():
            raise AuthenticationError("Обліковий запис заблоковано. Зверніться до реєстратури.")
        return self._tokens.issue(user), user

    def user_from_token(self, token: str) -> User:
        user = self._users.get(self._tokens.decode(token))
        if user is None or not user.can_login():
            raise AuthenticationError("Користувача не знайдено або заблоковано")
        return user


class ProfileService:
    """Редагування власного профілю. Набір полів залежить від ролі."""

    def __init__(self, users, clock: Clock) -> None:
        self._users = users
        self._clock = clock

    def update(self, user: User, data: dict) -> User:
        if data.get("full_name"):
            user.full_name = data["full_name"]
        if data.get("phone") is not None:
            user.phone = data["phone"]
        if isinstance(user, Patient):
            if "birth_date" in data:
                if data["birth_date"] and data["birth_date"] > self._clock.today():
                    raise ValidationError("Дата народження не може бути в майбутньому", {"field": "birth_date"})
                user.birth_date = data["birth_date"]
            if data.get("preferred_channel"):
                user.preferred_channel = ChannelPreference(data["preferred_channel"])
        if isinstance(user, Doctor) and data.get("bio") is not None:
            user.bio = data["bio"]
        self._users.update(user)
        return self._users.get(user.id)
