"""Репозиторії користувачів: загальний (поліморфний), лікарів і пацієнтів."""
from __future__ import annotations

import sqlite3
from datetime import date, datetime
from typing import Iterable, Optional

from app.domain.entities import Doctor, Patient, User, WorkingHours
from app.domain.enums import ChannelPreference, Role
from app.domain.factories import UserFactory

from .base import (BaseRepository, date_from_db, date_to_db, dt_from_db, dt_to_db,
                   time_from_db)

USER_SELECT = """
SELECT u.id, u.email, u.password_hash, u.role, u.full_name, u.phone, u.is_active, u.created_at,
       p.birth_date, p.preferred_channel,
       d.specialization_id, d.bio, d.room, d.experience_years, d.slot_minutes,
       s.name AS specialization_name
FROM users u
LEFT JOIN patients p        ON p.user_id = u.id
LEFT JOIN doctors d         ON d.user_id = u.id
LEFT JOIN specializations s ON s.id = d.specialization_id
"""


class UserRepository(BaseRepository[User]):
    """Зберігає будь-якого користувача; конкретний клас створює UserFactory."""

    def _to_entity(self, row: sqlite3.Row) -> User:
        fields = dict(
            id=row["id"], email=row["email"], full_name=row["full_name"], phone=row["phone"],
            password_hash=row["password_hash"], is_active=bool(row["is_active"]),
            created_at=dt_from_db(row["created_at"]),
        )
        role = Role(row["role"])
        if role is Role.PATIENT:
            fields.update(birth_date=date_from_db(row["birth_date"]),
                          preferred_channel=ChannelPreference(row["preferred_channel"] or "email"))
        elif role is Role.DOCTOR:
            fields.update(specialization_id=row["specialization_id"],
                          specialization_name=row["specialization_name"] or "",
                          bio=row["bio"] or "", room=row["room"] or "",
                          experience_years=row["experience_years"] or 0,
                          slot_minutes=row["slot_minutes"] or 30)
        return UserFactory.create(role, **fields)

    # ---- читання --------------------------------------------------------
    def get(self, user_id: int) -> Optional[User]:
        user = self._fetch_one(USER_SELECT + " WHERE u.id = ?", (user_id,))
        if isinstance(user, Doctor):
            self._attach_hours([user])
        return user

    def get_by_email(self, email: str) -> Optional[User]:
        return self._fetch_one(USER_SELECT + " WHERE u.email = ? COLLATE NOCASE", (email.strip(),))

    def email_exists(self, email: str, exclude_id: Optional[int] = None) -> bool:
        row = self.db.query_one("SELECT id FROM users WHERE email = ? COLLATE NOCASE AND id IS NOT ?",
                                (email.strip(), exclude_id))
        return row is not None

    def count_by_role(self, role: Role, active_only: bool = True) -> int:
        sql = "SELECT COUNT(*) AS n FROM users WHERE role = ?" + (" AND is_active = 1" if active_only else "")
        return self.db.query_one(sql, (role.value,))["n"]

    # ---- запис ----------------------------------------------------------
    def add(self, user: User) -> User:
        with self.db.transaction():
            cur = self.db.execute(
                "INSERT INTO users (email, password_hash, role, full_name, phone, is_active, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (user.email.strip().lower(), user.password_hash, user.role.value, user.full_name.strip(),
                 user.phone.strip(), int(user.is_active), dt_to_db(user.created_at or datetime.now())))
            user.id = cur.lastrowid
            self._insert_details(user)
        return user

    def update(self, user: User) -> User:
        with self.db.transaction():
            self.db.execute(
                "UPDATE users SET email = ?, full_name = ?, phone = ?, is_active = ? WHERE id = ?",
                (user.email.strip().lower(), user.full_name.strip(), user.phone.strip(),
                 int(user.is_active), user.id))
            self._update_details(user)
        return user

    def set_password_hash(self, user_id: int, password_hash: str) -> None:
        self.db.execute("UPDATE users SET password_hash = ? WHERE id = ?", (password_hash, user_id))

    # ---- деталі за роллю --------------------------------------------------
    def _insert_details(self, user: User) -> None:
        if isinstance(user, Patient):
            self.db.execute("INSERT INTO patients (user_id, birth_date, preferred_channel) VALUES (?, ?, ?)",
                            (user.id, date_to_db(user.birth_date), user.preferred_channel.value))
        elif isinstance(user, Doctor):
            self.db.execute(
                "INSERT INTO doctors (user_id, specialization_id, bio, room, experience_years, slot_minutes) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (user.id, user.specialization_id, user.bio, user.room, user.experience_years, user.slot_minutes))
            self._replace_hours(user.id, user.working_hours)

    def _update_details(self, user: User) -> None:
        if isinstance(user, Patient):
            self.db.execute("UPDATE patients SET birth_date = ?, preferred_channel = ? WHERE user_id = ?",
                            (date_to_db(user.birth_date), user.preferred_channel.value, user.id))
        elif isinstance(user, Doctor):
            self.db.execute(
                "UPDATE doctors SET specialization_id = ?, bio = ?, room = ?, experience_years = ?, "
                "slot_minutes = ? WHERE user_id = ?",
                (user.specialization_id, user.bio, user.room, user.experience_years, user.slot_minutes, user.id))

    # ---- робочі години лікаря ---------------------------------------------
    def _replace_hours(self, doctor_id: int, hours: Iterable[WorkingHours]) -> None:
        self.db.execute("DELETE FROM working_hours WHERE doctor_id = ?", (doctor_id,))
        for wh in hours:
            self.db.execute(
                "INSERT INTO working_hours (doctor_id, weekday, start_time, end_time) VALUES (?, ?, ?, ?)",
                (doctor_id, wh.weekday, wh.start.strftime("%H:%M"), wh.end.strftime("%H:%M")))

    def _attach_hours(self, doctors: list[Doctor]) -> None:
        if not doctors:
            return
        by_id = {d.id: d for d in doctors}
        for d in doctors:
            d.working_hours = []
        marks = ",".join("?" * len(by_id))
        rows = self.db.query_all(
            f"SELECT doctor_id, weekday, start_time, end_time FROM working_hours "
            f"WHERE doctor_id IN ({marks}) ORDER BY weekday", tuple(by_id))
        for r in rows:
            by_id[r["doctor_id"]].working_hours.append(
                WorkingHours(r["weekday"], time_from_db(r["start_time"]), time_from_db(r["end_time"]),
                             doctor_id=r["doctor_id"]))


class DoctorRepository(UserRepository):
    """Каталог лікарів і їхній розклад."""

    def get_doctor(self, doctor_id: int) -> Optional[Doctor]:
        user = self.get(doctor_id)
        return user if isinstance(user, Doctor) else None

    def list_doctors(self, specialization_id: Optional[int] = None, q: str = "",
                     include_inactive: bool = False) -> list[Doctor]:
        sql = USER_SELECT + " WHERE u.role = 'doctor'"
        params: list = []
        if not include_inactive:
            sql += " AND u.is_active = 1"
        if specialization_id:
            sql += " AND d.specialization_id = ?"
            params.append(specialization_id)
        if q:
            sql += " AND (u.full_name LIKE ? OR s.name LIKE ?)"
            params += [f"%{q.strip()}%"] * 2
        sql += " ORDER BY s.name, u.full_name"
        doctors = self._fetch_all(sql, tuple(params))
        self._attach_hours(doctors)  # type: ignore[arg-type]
        return doctors  # type: ignore[return-value]

    def set_working_hours(self, doctor_id: int, hours: list[WorkingHours]) -> None:
        with self.db.transaction():
            self._replace_hours(doctor_id, hours)


class PatientRepository(UserRepository):
    """Пошук пацієнтів і статистика реєстрацій."""

    def get_patient(self, patient_id: int) -> Optional[Patient]:
        user = self.get(patient_id)
        return user if isinstance(user, Patient) else None

    def list_patients(self, q: str = "") -> list[Patient]:
        sql = USER_SELECT + " WHERE u.role = 'patient'"
        params: tuple = ()
        if q:
            sql += " AND (u.full_name LIKE ? OR u.email LIKE ? OR u.phone LIKE ?)"
            params = (f"%{q.strip()}%",) * 3
        return self._fetch_all(sql + " ORDER BY u.created_at DESC", params)  # type: ignore[return-value]

    def registrations_between(self, start: date, end: date) -> list[datetime]:
        rows = self.db.query_all(
            "SELECT created_at FROM users WHERE role = 'patient' AND date(created_at) BETWEEN ? AND ? "
            "ORDER BY created_at", (start.isoformat(), end.isoformat()))
        return [dt_from_db(r["created_at"]) for r in rows]  # type: ignore[misc]

    def count_registered_before(self, day: date) -> int:
        return self.db.query_one(
            "SELECT COUNT(*) AS n FROM users WHERE role = 'patient' AND date(created_at) < ?",
            (day.isoformat(),))["n"]
