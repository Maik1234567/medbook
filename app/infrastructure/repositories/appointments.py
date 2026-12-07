"""Репозиторій записів на прийом."""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import date, datetime
from typing import Optional, Sequence

from app.domain.entities import Appointment, AppointmentView
from app.domain.enums import AppointmentStatus

from .base import BaseRepository, dt_from_db, dt_to_db

VIEW_SELECT = """
SELECT a.*,
       pu.full_name AS patient_name, pu.phone AS patient_phone, pu.email AS patient_email,
       du.full_name AS doctor_name, s.name AS specialization_name, d.room AS room
FROM appointments a
JOIN users pu           ON pu.id = a.patient_id
JOIN users du           ON du.id = a.doctor_id
JOIN doctors d          ON d.user_id = a.doctor_id
JOIN specializations s  ON s.id = d.specialization_id
"""

ACTIVE = tuple(s.value for s in AppointmentStatus.active())


@dataclass
class AppointmentFilter:
    """Критерії пошуку записів (Parameter Object)."""

    patient_id: Optional[int] = None
    doctor_id: Optional[int] = None
    statuses: Sequence[AppointmentStatus] = ()
    start_from: Optional[datetime] = None
    start_before: Optional[datetime] = None
    newest_first: bool = False
    limit: Optional[int] = None


class AppointmentRepository(BaseRepository[AppointmentView]):

    def _to_entity(self, row: sqlite3.Row) -> AppointmentView:
        keys = row.keys()
        return AppointmentView(
            id=row["id"], patient_id=row["patient_id"], doctor_id=row["doctor_id"],
            starts_at=dt_from_db(row["starts_at"]), ends_at=dt_from_db(row["ends_at"]),  # type: ignore[arg-type]
            status=AppointmentStatus(row["status"]), reason=row["reason"],
            doctor_notes=row["doctor_notes"], cancelled_by=row["cancelled_by"],
            reminder_sent_at=dt_from_db(row["reminder_sent_at"]),
            created_at=dt_from_db(row["created_at"]), updated_at=dt_from_db(row["updated_at"]),
            patient_name=row["patient_name"] if "patient_name" in keys else "",
            patient_phone=row["patient_phone"] if "patient_phone" in keys else "",
            patient_email=row["patient_email"] if "patient_email" in keys else "",
            doctor_name=row["doctor_name"] if "doctor_name" in keys else "",
            specialization_name=row["specialization_name"] if "specialization_name" in keys else "",
            room=row["room"] if "room" in keys else "",
        )

    # ---- запис ----------------------------------------------------------
    def add(self, appt: Appointment) -> Appointment:
        cur = self.db.execute(
            "INSERT INTO appointments (patient_id, doctor_id, starts_at, ends_at, status, reason, doctor_notes, "
            "cancelled_by, reminder_sent_at, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (appt.patient_id, appt.doctor_id, dt_to_db(appt.starts_at), dt_to_db(appt.ends_at),
             appt.status.value, appt.reason, appt.doctor_notes, appt.cancelled_by,
             dt_to_db(appt.reminder_sent_at), dt_to_db(appt.created_at), dt_to_db(appt.updated_at)))
        appt.id = cur.lastrowid
        return appt

    def save_state(self, appt: Appointment) -> None:
        self.db.execute(
            "UPDATE appointments SET status = ?, doctor_notes = ?, cancelled_by = ?, reminder_sent_at = ?, "
            "updated_at = ? WHERE id = ?",
            (appt.status.value, appt.doctor_notes, appt.cancelled_by, dt_to_db(appt.reminder_sent_at),
             dt_to_db(appt.updated_at), appt.id))

    # ---- читання --------------------------------------------------------
    def get(self, appointment_id: int) -> Optional[AppointmentView]:
        return self._fetch_one(VIEW_SELECT + " WHERE a.id = ?", (appointment_id,))

    def find(self, flt: AppointmentFilter) -> list[AppointmentView]:
        where, params = ["1 = 1"], []
        if flt.patient_id:
            where.append("a.patient_id = ?")
            params.append(flt.patient_id)
        if flt.doctor_id:
            where.append("a.doctor_id = ?")
            params.append(flt.doctor_id)
        if flt.statuses:
            where.append(f"a.status IN ({','.join('?' * len(flt.statuses))})")
            params += [AppointmentStatus(s).value for s in flt.statuses]
        if flt.start_from:
            where.append("a.starts_at >= ?")
            params.append(dt_to_db(flt.start_from))
        if flt.start_before:
            where.append("a.starts_at < ?")
            params.append(dt_to_db(flt.start_before))
        sql = VIEW_SELECT + " WHERE " + " AND ".join(where)
        sql += " ORDER BY a.starts_at " + ("DESC" if flt.newest_first else "ASC")
        if flt.limit:
            sql += f" LIMIT {int(flt.limit)}"
        return self._fetch_all(sql, tuple(params))

    def doctor_busy_starts(self, doctor_id: int, day: date) -> set[datetime]:
        rows = self.db.query_all(
            f"SELECT starts_at FROM appointments WHERE doctor_id = ? AND date(starts_at) = ? "
            f"AND status IN ({','.join('?' * len(ACTIVE))})", (doctor_id, day.isoformat(), *ACTIVE))
        return {dt_from_db(r["starts_at"]) for r in rows}  # type: ignore[misc]

    def is_doctor_slot_taken(self, doctor_id: int, starts_at: datetime) -> bool:
        row = self.db.query_one(
            f"SELECT 1 FROM appointments WHERE doctor_id = ? AND starts_at = ? "
            f"AND status IN ({','.join('?' * len(ACTIVE))})", (doctor_id, dt_to_db(starts_at), *ACTIVE))
        return row is not None

    def patient_has_overlap(self, patient_id: int, start: datetime, end: datetime) -> bool:
        row = self.db.query_one(
            f"SELECT 1 FROM appointments WHERE patient_id = ? AND starts_at < ? AND ends_at > ? "
            f"AND status IN ({','.join('?' * len(ACTIVE))})",
            (patient_id, dt_to_db(end), dt_to_db(start), *ACTIVE))
        return row is not None

    def count_active_future(self, patient_id: int, now: datetime) -> int:
        return self.db.query_one(
            f"SELECT COUNT(*) AS n FROM appointments WHERE patient_id = ? AND starts_at >= ? "
            f"AND status IN ({','.join('?' * len(ACTIVE))})", (patient_id, dt_to_db(now), *ACTIVE))["n"]

    def due_for_reminder(self, now: datetime, until: datetime) -> list[AppointmentView]:
        return self._fetch_all(
            VIEW_SELECT + f" WHERE a.starts_at > ? AND a.starts_at <= ? AND a.reminder_sent_at IS NULL "
            f"AND a.status IN ({','.join('?' * len(ACTIVE))}) ORDER BY a.starts_at",
            (dt_to_db(now), dt_to_db(until), *ACTIVE))

    def count_between(self, start: datetime, end: datetime, active_only: bool = False) -> int:
        sql = "SELECT COUNT(*) AS n FROM appointments WHERE starts_at >= ? AND starts_at < ?"
        params: tuple = (dt_to_db(start), dt_to_db(end))
        if active_only:
            sql += f" AND status IN ({','.join('?' * len(ACTIVE))})"
            params += ACTIVE
        return self.db.query_one(sql, params)["n"]
