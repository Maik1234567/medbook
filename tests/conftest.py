"""Shared test fixtures: a separate temporary database and "frozen" time."""
from __future__ import annotations

from datetime import date, datetime, time

import pytest

from app import create_app
from app.config import TestConfig
from app.domain.clock import FixedClock
from app.domain.entities import Admin, Doctor, Patient, Specialization, WorkingHours
from app.events.event_bus import EventBus
from app.infrastructure.database import Database

NOW = datetime(2026, 12, 7, 8, 0)
PASSWORD = "secret123"


@pytest.fixture
def clock():
    return FixedClock(NOW)


@pytest.fixture
def app(tmp_path, clock):
    class Cfg(TestConfig):
        DATABASE = str(tmp_path / "test.db")
        OUTBOX_DIR = str(tmp_path / "outbox")

    application = create_app(Cfg, clock=clock)
    yield application
    Database().close()
    EventBus().clear()


@pytest.fixture
def container(app):
    return app.extensions["container"]


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def world(container):
    """Minimal data set: a specialization, a doctor (Mon-Fri 9-12, 30 min), two patients, an admin."""
    c = container
    pw = c.hasher.hash(PASSWORD)
    spec = c.specializations.add(Specialization(name="General practitioner"))
    doctor = c.users.add(Doctor(
        email="doc@test.ua", full_name="Test Doctor", password_hash=pw, specialization_id=spec.id, room="101",
        created_at=NOW, slot_minutes=30, working_hours=[WorkingHours(d, time(9), time(12)) for d in range(5)]))
    patient = c.users.add(Patient(email="pat@test.ua", full_name="First Patient", phone="+380671234567",
                                  password_hash=pw, birth_date=date(1990, 1, 1), created_at=NOW))
    other = c.users.add(Patient(email="other@test.ua", full_name="Second Patient", phone="+380501234567",
                                password_hash=pw, created_at=NOW))
    admin = c.users.add(Admin(email="admin@test.ua", full_name="Admin", password_hash=pw, created_at=NOW))
    return {
        "spec": spec,
        "doctor": c.doctors.get_doctor(doctor.id),
        "patient": c.users.get(patient.id),
        "other": c.users.get(other.id),
        "admin": c.users.get(admin.id),
    }


@pytest.fixture
def login(client):
    def _login(email: str, password: str = PASSWORD) -> dict:
        resp = client.post("/api/v1/auth/login", json={"email": email, "password": password})
        assert resp.status_code == 200, resp.get_json()
        return {"Authorization": f"Bearer {resp.get_json()['token']}"}
    return _login
