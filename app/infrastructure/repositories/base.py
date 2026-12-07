"""Базовий репозиторій (патерн Repository + GoF Template Method).

Репозиторій ізолює SQL від бізнес-логіки: сервіси працюють з доменними
об'єктами і не знають, як вони зберігаються (GRASP Pure Fabrication,
Low Coupling). Базовий клас задає скелет вибірки (``_fetch_one`` /
``_fetch_all``), а підкласи визначають лише крок ``_to_entity`` —
перетворення рядка БД на сутність.
"""
from __future__ import annotations

import sqlite3
from abc import ABC, abstractmethod
from datetime import date, datetime, time
from typing import Any, Generic, Optional, TypeVar

from app.infrastructure.database import Database

T = TypeVar("T")

DB_DATETIME = "%Y-%m-%dT%H:%M:%S"


def dt_to_db(value: Optional[datetime]) -> Optional[str]:
    return value.strftime(DB_DATETIME) if value else None


def dt_from_db(value: Optional[str]) -> Optional[datetime]:
    return datetime.fromisoformat(value) if value else None


def date_to_db(value: Optional[date]) -> Optional[str]:
    return value.isoformat() if value else None


def date_from_db(value: Optional[str]) -> Optional[date]:
    return date.fromisoformat(value) if value else None


def time_from_db(value: str) -> time:
    return time.fromisoformat(value)


class BaseRepository(ABC, Generic[T]):
    def __init__(self, db: Database) -> None:
        self.db = db

    # ---- шаблонний метод: скелет однаковий, крок _to_entity — у підкласах
    def _fetch_one(self, sql: str, params: Any = ()) -> Optional[T]:
        row = self.db.query_one(sql, params)
        return self._to_entity(row) if row is not None else None

    def _fetch_all(self, sql: str, params: Any = ()) -> list[T]:
        return [self._to_entity(row) for row in self.db.query_all(sql, params)]

    @abstractmethod
    def _to_entity(self, row: sqlite3.Row) -> T:  # pragma: no cover - абстрактний
        ...
