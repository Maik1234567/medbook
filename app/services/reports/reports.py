"""Конкретні звіти для адміністрації клініки."""
from __future__ import annotations

from collections import OrderedDict
from datetime import datetime, time, timedelta
from typing import Any

from app.domain.enums import AppointmentStatus as S
from app.infrastructure.repositories import AppointmentFilter

from .base import ReportParams, ReportTemplate
from .grouping import grouping_for


def _period_bounds(params: ReportParams) -> tuple[datetime, datetime]:
    return datetime.combine(params.start, time.min), datetime.combine(params.end + timedelta(days=1), time.min)


class AppointmentsCountReport(ReportTemplate):
    """Кількість прийомів за день / місяць / лікаря."""

    slug = "appointments-count"
    title = "Кількість прийомів"
    default_group_by = "day"
    GROUPS = ("day", "month", "doctor")

    def __init__(self, appointments) -> None:
        self._appointments = appointments

    def fetch(self, params: ReportParams) -> list:
        start, end = _period_bounds(params)
        return self._appointments.find(AppointmentFilter(start_from=start, start_before=end))

    def aggregate(self, raw: list, params: ReportParams) -> list[dict]:
        strategy = grouping_for(params.group_by or self.default_group_by, self.GROUPS)  # Strategy
        empty = {"total": 0, "completed": 0, "upcoming": 0, "cancelled": 0, "no_show": 0}
        groups: "OrderedDict[str, dict]" = OrderedDict((k, dict(empty)) for k in strategy.buckets(params.start, params.end))
        for appt in raw:
            key = strategy.key_for(appt.starts_at.date(), appt)
            bucket = groups.setdefault(key, dict(empty))
            bucket["total"] += 1
            if appt.status is S.COMPLETED:
                bucket["completed"] += 1
            elif appt.status in S.active():
                bucket["upcoming"] += 1
            elif appt.status is S.CANCELLED:
                bucket["cancelled"] += 1
            elif appt.status is S.NO_SHOW:
                bucket["no_show"] += 1
        items = groups.items()
        if strategy.slug == "doctor":
            items = sorted(items, key=lambda kv: -kv[1]["total"])
        return [{"key": k, "label": strategy.label(k), **v} for k, v in items]

    def columns(self, params: ReportParams) -> list[dict]:
        strategy = grouping_for(params.group_by or self.default_group_by, self.GROUPS)
        return [{"key": "label", "title": strategy.column_title}, {"key": "total", "title": "Усього"},
                {"key": "completed", "title": "Відбулися"}, {"key": "upcoming", "title": "Заплановані"},
                {"key": "cancelled", "title": "Скасовані"}, {"key": "no_show", "title": "Неявки"}]

    def chart(self, rows: list[dict], params: ReportParams) -> dict:
        return {"type": "bar", "stacked": True, "labels": [r["label"] for r in rows], "series": [
            {"name": "Відбулися", "data": [r["completed"] for r in rows]},
            {"name": "Заплановані", "data": [r["upcoming"] for r in rows]},
            {"name": "Скасовані", "data": [r["cancelled"] for r in rows]},
            {"name": "Неявки", "data": [r["no_show"] for r in rows]},
        ]}

    def summary(self, rows: list[dict], raw: Any, params: ReportParams) -> dict:
        total = sum(r["total"] for r in rows)
        completed = sum(r["completed"] for r in rows)
        no_show = sum(r["no_show"] for r in rows)
        finished = completed + no_show
        return {"total": total, "completed": completed, "cancelled": sum(r["cancelled"] for r in rows),
                "no_show": no_show, "upcoming": sum(r["upcoming"] for r in rows),
                "attendance_pct": round(completed * 100 / finished, 1) if finished else None}


class DoctorWorkloadReport(ReportTemplate):
    """Завантаженість лікарів: скільки слотів графіку зайнято записами."""

    slug = "doctor-workload"
    title = "Завантаженість лікарів"

    def __init__(self, appointments, doctors) -> None:
        self._appointments = appointments
        self._doctors = doctors

    def fetch(self, params: ReportParams) -> dict:
        start, end = _period_bounds(params)
        return {"doctors": self._doctors.list_doctors(include_inactive=False),
                "appointments": self._appointments.find(AppointmentFilter(start_from=start, start_before=end))}

    def aggregate(self, raw: dict, params: ReportParams) -> list[dict]:
        days = [params.start + timedelta(days=i) for i in range((params.end - params.start).days + 1)]
        rows = []
        for doctor in raw["doctors"]:
            capacity = sum(len(doctor.slot_starts(day)) for day in days)
            own = [a for a in raw["appointments"] if a.doctor_id == doctor.id]
            booked = [a for a in own if a.status is not S.CANCELLED]
            rows.append({
                "key": str(doctor.id), "label": doctor.full_name, "specialization": doctor.specialization_name,
                "capacity": capacity, "booked": len(booked),
                "completed": sum(1 for a in own if a.status is S.COMPLETED),
                "no_show": sum(1 for a in own if a.status is S.NO_SHOW),
                "hours": round(sum((a.ends_at - a.starts_at).total_seconds() for a in booked) / 3600, 1),
                "workload_pct": round(len(booked) * 100 / capacity, 1) if capacity else 0.0,
            })
        return sorted(rows, key=lambda r: -r["workload_pct"])

    def columns(self, params: ReportParams) -> list[dict]:
        return [{"key": "label", "title": "Лікар"}, {"key": "specialization", "title": "Спеціалізація"},
                {"key": "capacity", "title": "Слотів у графіку"}, {"key": "booked", "title": "Зайнято"},
                {"key": "completed", "title": "Відбулися"}, {"key": "no_show", "title": "Неявки"},
                {"key": "hours", "title": "Годин прийому"}, {"key": "workload_pct", "title": "Завантаженість, %"}]

    def chart(self, rows: list[dict], params: ReportParams) -> dict:
        return {"type": "bar", "horizontal": True, "unit": "%", "labels": [r["label"] for r in rows],
                "series": [{"name": "Завантаженість, %", "data": [r["workload_pct"] for r in rows]}]}

    def summary(self, rows: list[dict], raw: Any, params: ReportParams) -> dict:
        if not rows:
            return {"avg_workload_pct": 0, "busiest": None, "total_booked": 0}
        return {"avg_workload_pct": round(sum(r["workload_pct"] for r in rows) / len(rows), 1),
                "busiest": rows[0]["label"], "total_booked": sum(r["booked"] for r in rows),
                "total_capacity": sum(r["capacity"] for r in rows)}


class NewPatientsReport(ReportTemplate):
    """Динаміка кількості нових пацієнтів."""

    slug = "new-patients"
    title = "Нові пацієнти"
    default_group_by = "month"
    GROUPS = ("day", "month")

    def __init__(self, patients) -> None:
        self._patients = patients

    def fetch(self, params: ReportParams) -> dict:
        return {"registrations": self._patients.registrations_between(params.start, params.end),
                "before": self._patients.count_registered_before(params.start)}

    def aggregate(self, raw: dict, params: ReportParams) -> list[dict]:
        strategy = grouping_for(params.group_by or self.default_group_by, self.GROUPS)
        counts: "OrderedDict[str, int]" = OrderedDict((k, 0) for k in strategy.buckets(params.start, params.end))
        for moment in raw["registrations"]:
            key = strategy.key_for(moment.date())
            counts[key] = counts.get(key, 0) + 1
        rows, running = [], raw["before"]
        for key, n in counts.items():
            running += n
            rows.append({"key": key, "label": strategy.label(key), "new_patients": n, "total_patients": running})
        return rows

    def columns(self, params: ReportParams) -> list[dict]:
        strategy = grouping_for(params.group_by or self.default_group_by, self.GROUPS)
        return [{"key": "label", "title": strategy.column_title},
                {"key": "new_patients", "title": "Нові пацієнти"},
                {"key": "total_patients", "title": "Усього пацієнтів"}]

    def chart(self, rows: list[dict], params: ReportParams) -> dict:
        return {"type": "line", "labels": [r["label"] for r in rows], "series": [
            {"name": "Нові пацієнти", "data": [r["new_patients"] for r in rows]},
            {"name": "Усього пацієнтів", "data": [r["total_patients"] for r in rows]},
        ]}

    def summary(self, rows: list[dict], raw: Any, params: ReportParams) -> dict:
        new = sum(r["new_patients"] for r in rows)
        return {"new_patients": new, "total_patients": rows[-1]["total_patients"] if rows else raw["before"],
                "avg_per_period": round(new / len(rows), 1) if rows else 0}
