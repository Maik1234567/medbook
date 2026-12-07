"""Допоміжні функції для обробки параметрів запитів."""
from __future__ import annotations

from datetime import date, datetime
from typing import Optional

from flask import request

from app.domain.errors import ValidationError


def json_body() -> dict:
    data = request.get_json(silent=True)
    if data is None:
        return {}
    if not isinstance(data, (dict, list)):
        raise ValidationError("Очікується JSON-об'єкт")
    return data


def arg_date(name: str, default: Optional[date] = None) -> Optional[date]:
    value = request.args.get(name)
    if not value:
        return default
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValidationError(f"Параметр «{name}» має бути датою у форматі РРРР-ММ-ДД") from exc


def arg_int(name: str) -> Optional[int]:
    value = request.args.get(name)
    if not value:
        return None
    try:
        return int(value)
    except ValueError as exc:
        raise ValidationError(f"Параметр «{name}» має бути числом") from exc


def day_start(d: date) -> datetime:
    return datetime(d.year, d.month, d.day)
