"""Автентифікація запитів (JWT Bearer) і перевірка ролей."""
from __future__ import annotations

from functools import wraps
from typing import Callable

from flask import current_app, g, request

from app.domain.entities import User
from app.domain.enums import Role
from app.domain.errors import AuthenticationError, PermissionDenied


def container():
    return current_app.extensions["container"]


def auth_required(*roles: Role) -> Callable:
    """Декоратор маршруту: пропускає лише автентифікованих користувачів
    потрібних ролей (працює як захисний проксі перед контролером)."""

    def decorator(view: Callable) -> Callable:
        @wraps(view)
        def wrapper(*args, **kwargs):
            header = request.headers.get("Authorization", "")
            if not header.startswith("Bearer "):
                raise AuthenticationError("Потрібна автентифікація")
            user = container().auth.user_from_token(header[7:].strip())
            if roles and user.role not in roles:
                raise PermissionDenied("Недостатньо прав доступу")
            g.user = user
            return view(*args, **kwargs)

        return wrapper

    return decorator


def current_user() -> User:
    return g.user
