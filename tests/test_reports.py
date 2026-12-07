"""Template Method + Strategy у звітах."""
from datetime import date, datetime

import pytest

from app.domain.errors import NotFoundError, ValidationError
from app.services.reports import ReportParams
from app.services.reports.grouping import GroupByDay, GroupByMonth


def test_grouping_strategies_build_buckets():
    assert GroupByDay().buckets(date(2026, 12, 30), date(2027, 1, 2)) == [
        "2026-12-30", "2026-12-31", "2027-01-01", "2027-01-02"]
    assert GroupByMonth().buckets(date(2026, 11, 15), date(2027, 2, 1)) == [
        "2026-11", "2026-12", "2027-01", "2027-02"]
    assert GroupByMonth().label("2026-12") == "гру 2026"


@pytest.fixture
def booked(container, world, clock):
    b = container.booking
    a1 = b.book(world["patient"], world["doctor"].id, datetime(2026, 12, 7, 9, 0))
    b.book(world["other"], world["doctor"].id, datetime(2026, 12, 7, 9, 30))
    a3 = b.book(world["other"], world["doctor"].id, datetime(2026, 12, 8, 10, 0))
    clock.moment = datetime(2026, 12, 7, 11, 0)
    b.complete(world["doctor"], a1.id, "ok")
    b.cancel(world["admin"], a3.id)
    return world


def test_appointments_count_by_day(container, booked):
    report = container.reports.create("appointments-count").generate(
        ReportParams(date(2026, 12, 7), date(2026, 12, 9), "day"))
    rows = {r["key"]: r for r in report.rows}
    assert rows["2026-12-07"]["total"] == 2 and rows["2026-12-07"]["completed"] == 1
    assert rows["2026-12-08"]["cancelled"] == 1
    assert rows["2026-12-09"]["total"] == 0           # порожній день теж є у звіті
    assert report.summary["total"] == 3
    assert report.chart["labels"] == ["07.12", "08.12", "09.12"]


def test_appointments_count_by_doctor(container, booked):
    report = container.reports.create("appointments-count").generate(
        ReportParams(date(2026, 12, 1), date(2026, 12, 31), "doctor"))
    assert report.rows[0]["label"] == "Лікар Тест" and report.rows[0]["total"] == 3


def test_doctor_workload(container, booked):
    report = container.reports.create("doctor-workload").generate(ReportParams(date(2026, 12, 7), date(2026, 12, 7)))
    row = report.rows[0]
    assert row["capacity"] == 6 and row["booked"] == 2 and row["workload_pct"] == pytest.approx(33.3)


def test_new_patients_cumulative(container, booked):
    report = container.reports.create("new-patients").generate(ReportParams(date(2026, 11, 1), date(2026, 12, 31)))
    assert report.rows[-1]["total_patients"] == 2


def test_report_validation_and_unknown_report(container):
    with pytest.raises(ValidationError):
        container.reports.create("new-patients").generate(ReportParams(date(2026, 12, 2), date(2026, 12, 1)))
    with pytest.raises(ValidationError):
        container.reports.create("new-patients").generate(ReportParams(date(2026, 12, 1), date(2026, 12, 2), "doctor"))
    with pytest.raises(NotFoundError):
        container.reports.create("salary")


def test_csv_export_has_bom_and_headers(container, booked):
    csv_text = container.reports.create("doctor-workload").generate(
        ReportParams(date(2026, 12, 7), date(2026, 12, 7))).to_csv()
    assert csv_text.startswith("﻿Лікар;Спеціалізація")
