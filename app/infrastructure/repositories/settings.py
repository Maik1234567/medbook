"""Репозиторій налаштувань клініки (таблиця ключ-значення)."""
from __future__ import annotations

from app.domain.settings import ClinicSettings
from app.infrastructure.database import Database


class SettingsRepository:
    def __init__(self, db: Database) -> None:
        self.db = db

    def load(self) -> ClinicSettings:
        rows = self.db.query_all("SELECT key, value FROM settings")
        return ClinicSettings.from_mapping({r["key"]: r["value"] for r in rows})

    def save(self, settings: ClinicSettings) -> ClinicSettings:
        with self.db.transaction():
            for key, value in settings.to_dict().items():
                self.db.execute("INSERT INTO settings (key, value) VALUES (?, ?) "
                                "ON CONFLICT(key) DO UPDATE SET value = excluded.value", (key, str(value)))
        return settings
