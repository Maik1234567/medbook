"""Репозиторій спеціалізацій лікарів."""
from __future__ import annotations

import sqlite3
from typing import Optional

from app.domain.entities import Specialization

from .base import BaseRepository

SELECT = """
SELECT s.id, s.name, s.description,
       (SELECT COUNT(*) FROM doctors d JOIN users u ON u.id = d.user_id
         WHERE d.specialization_id = s.id AND u.is_active = 1) AS doctors_count
FROM specializations s
"""


class SpecializationRepository(BaseRepository[Specialization]):

    def _to_entity(self, row: sqlite3.Row) -> Specialization:
        return Specialization(id=row["id"], name=row["name"], description=row["description"],
                              doctors_count=row["doctors_count"])

    def list(self) -> list[Specialization]:
        return self._fetch_all(SELECT + " ORDER BY s.name")

    def get(self, spec_id: int) -> Optional[Specialization]:
        return self._fetch_one(SELECT + " WHERE s.id = ?", (spec_id,))

    def name_exists(self, name: str, exclude_id: Optional[int] = None) -> bool:
        return self.db.query_one("SELECT 1 FROM specializations WHERE lower(name) = lower(?) AND id IS NOT ?",
                                 (name.strip(), exclude_id)) is not None

    def has_doctors(self, spec_id: int) -> bool:
        return self.db.query_one("SELECT 1 FROM doctors WHERE specialization_id = ?", (spec_id,)) is not None

    def add(self, spec: Specialization) -> Specialization:
        cur = self.db.execute("INSERT INTO specializations (name, description) VALUES (?, ?)",
                              (spec.name.strip(), spec.description.strip()))
        spec.id = cur.lastrowid
        return spec

    def update(self, spec: Specialization) -> Specialization:
        self.db.execute("UPDATE specializations SET name = ?, description = ? WHERE id = ?",
                        (spec.name.strip(), spec.description.strip(), spec.id))
        return spec

    def delete(self, spec_id: int) -> None:
        self.db.execute("DELETE FROM specializations WHERE id = ?", (spec_id,))
