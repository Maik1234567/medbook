"""GoF Strategy: how report data is grouped (by day, month, doctor).

The report (context) delegates just one question to the strategy: "which group
does a record belong to and in what order are groups listed". A new strategy (e.g.
"by week") is added without changing the report code.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date, timedelta

from app.domain.errors import ValidationError

MONTHS = ["січ", "лют", "бер", "кві", "тра", "чер", "лип", "сер", "вер", "жов", "лис", "гру"]


class GroupingStrategy(ABC):
    slug: str
    column_title: str

    @abstractmethod
    def key_for(self, moment: date, item: object = None) -> str: ...

    def buckets(self, start: date, end: date) -> list[str]:
        """Groups that must appear in the report even without data (for the time axis)."""
        return []

    def label(self, key: str) -> str:
        return key


class GroupByDay(GroupingStrategy):
    slug, column_title = "day", "День"

    def key_for(self, moment: date, item: object = None) -> str:
        return moment.strftime("%Y-%m-%d")

    def buckets(self, start: date, end: date) -> list[str]:
        return [(start + timedelta(days=i)).isoformat() for i in range((end - start).days + 1)]

    def label(self, key: str) -> str:
        return f"{key[8:10]}.{key[5:7]}"


class GroupByMonth(GroupingStrategy):
    slug, column_title = "month", "Місяць"

    def key_for(self, moment: date, item: object = None) -> str:
        return moment.strftime("%Y-%m")

    def buckets(self, start: date, end: date) -> list[str]:
        keys, y, m = [], start.year, start.month
        while (y, m) <= (end.year, end.month):
            keys.append(f"{y:04d}-{m:02d}")
            y, m = (y + 1, 1) if m == 12 else (y, m + 1)
        return keys

    def label(self, key: str) -> str:
        return f"{MONTHS[int(key[5:7]) - 1]} {key[:4]}"


class GroupByDoctor(GroupingStrategy):
    slug, column_title = "doctor", "Лікар"

    def key_for(self, moment: date, item: object = None) -> str:
        return getattr(item, "doctor_name", "—")


GROUPINGS: dict[str, type[GroupingStrategy]] = {
    cls.slug: cls for cls in (GroupByDay, GroupByMonth, GroupByDoctor)
}


def grouping_for(slug: str, allowed: tuple[str, ...]) -> GroupingStrategy:
    if slug not in allowed or slug not in GROUPINGS:
        raise ValidationError(f"Непідтримуване групування: {slug}", {"allowed": list(allowed)})
    return GROUPINGS[slug]()
