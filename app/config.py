"""Конфігурація застосунку.

Значення читаються зі змінних середовища, щоб один і той самий код
працював локально, у тестах і на сервері (12-factor app).
"""
from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _load_dotenv(path: Path) -> None:
    """Мінімальний завантажувач .env без зовнішніх залежностей."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


_load_dotenv(BASE_DIR / ".env")


class Config:
    SECRET_KEY = os.environ.get("MEDBOOK_SECRET_KEY", "dev-only-secret-key-change-me-in-production")
    DATABASE = os.environ.get("MEDBOOK_DATABASE", str(BASE_DIR / "instance" / "medbook.db"))
    JWT_TTL_HOURS = int(os.environ.get("MEDBOOK_JWT_TTL_HOURS", "8"))
    REMINDER_INTERVAL_SECONDS = int(os.environ.get("MEDBOOK_REMINDER_INTERVAL", "300"))
    OUTBOX_DIR = os.environ.get("MEDBOOK_OUTBOX", str(BASE_DIR / "instance" / "outbox"))
    SMTP_HOST = os.environ.get("MEDBOOK_SMTP_HOST", "")
    SMTP_PORT = int(os.environ.get("MEDBOOK_SMTP_PORT", "587"))
    SMTP_USER = os.environ.get("MEDBOOK_SMTP_USER", "")
    SMTP_PASSWORD = os.environ.get("MEDBOOK_SMTP_PASSWORD", "")
    FRONTEND_DIR = str(BASE_DIR / "frontend")
    TESTING = False


class TestConfig(Config):
    TESTING = True
    SECRET_KEY = "test-secret-key-with-enough-length-32b"
    REMINDER_INTERVAL_SECONDS = 0
