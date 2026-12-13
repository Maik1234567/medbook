"""Report factory: returns a ready report object by its identifier."""
from __future__ import annotations

from typing import Callable

from app.domain.errors import NotFoundError

from .base import ReportTemplate
from .reports import AppointmentsCountReport, DoctorWorkloadReport, NewPatientsReport


class ReportFactory:
    def __init__(self, appointments, doctors, patients) -> None:
        self._builders: dict[str, Callable[[], ReportTemplate]] = {
            AppointmentsCountReport.slug: lambda: AppointmentsCountReport(appointments),
            DoctorWorkloadReport.slug: lambda: DoctorWorkloadReport(appointments, doctors),
            NewPatientsReport.slug: lambda: NewPatientsReport(patients),
        }

    def available(self) -> list[str]:
        return list(self._builders)

    def create(self, slug: str) -> ReportTemplate:
        try:
            return self._builders[slug]()
        except KeyError as exc:
            raise NotFoundError(f"Report '{slug}' does not exist") from exc
