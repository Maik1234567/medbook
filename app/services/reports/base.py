"""GoF Template Method: the common algorithm for building any report.

``generate()`` fixes the sequence of steps (validate parameters -> select
data -> aggregate -> prepare the chart and totals), while subclasses implement
only the steps specific to their report.
"""
from __future__ import annotations

import csv
import io
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Optional

from app.domain.errors import ValidationError

MAX_RANGE_DAYS = 3 * 366


@dataclass
class ReportParams:
    start: date
    end: date
    group_by: Optional[str] = None


@dataclass
class ReportResult:
    report: str
    title: str
    params: dict
    columns: list[dict]
    rows: list[dict]
    chart: dict
    summary: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {"report": self.report, "title": self.title, "params": self.params, "columns": self.columns,
                "rows": self.rows, "chart": self.chart, "summary": self.summary}

    def to_csv(self) -> str:
        buf = io.StringIO()
        writer = csv.writer(buf, delimiter=";")
        writer.writerow([c["title"] for c in self.columns])
        for row in self.rows:
            writer.writerow([row.get(c["key"], "") for c in self.columns])
        return "﻿" + buf.getvalue()


class ReportTemplate(ABC):
    slug: str
    title: str
    default_group_by: Optional[str] = None

    def generate(self, params: ReportParams) -> ReportResult:
        """Template method: not overridden in subclasses."""
        params = self.validate(params)
        raw = self.fetch(params)
        rows = self.aggregate(raw, params)
        return ReportResult(
            report=self.slug, title=self.title,
            params={"from": params.start.isoformat(), "to": params.end.isoformat(), "group_by": params.group_by},
            columns=self.columns(params), rows=rows,
            chart=self.chart(rows, params), summary=self.summary(rows, raw, params))

    def validate(self, params: ReportParams) -> ReportParams:
        if params.start > params.end:
            raise ValidationError("Дата початку періоду пізніша за дату завершення")
        if (params.end - params.start).days > MAX_RANGE_DAYS:
            raise ValidationError("Період звіту не може перевищувати 3 роки")
        if params.group_by is None:
            params.group_by = self.default_group_by
        return params

    def summary(self, rows: list[dict], raw: Any, params: ReportParams) -> dict:
        return {}

    @abstractmethod
    def fetch(self, params: ReportParams) -> Any: ...

    @abstractmethod
    def aggregate(self, raw: Any, params: ReportParams) -> list[dict]: ...

    @abstractmethod
    def columns(self, params: ReportParams) -> list[dict]: ...

    @abstractmethod
    def chart(self, rows: list[dict], params: ReportParams) -> dict: ...
