"""Інтеграційні тести REST API (Flask test client)."""
from datetime import date

from tests.conftest import PASSWORD


def error_code(resp):
    return resp.get_json()["error"]["code"]


def test_register_login_and_me(client, world):
    resp = client.post("/api/v1/auth/register", json={
        "full_name": "Новий Пацієнт", "email": "new@test.ua", "phone": "+380671112233",
        "birth_date": "2000-02-02", "password": "qwerty1"})
    assert resp.status_code == 201
    token = resp.get_json()["token"]
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).get_json()
    assert me["role"] == "patient" and me["birth_date"] == "2000-02-02"
    notes = client.get("/api/v1/me/notifications", headers={"Authorization": f"Bearer {token}"}).get_json()
    assert notes and notes[0]["event"] == "patient_registered"


def test_register_validation_and_duplicates(client, world):
    bad = client.post("/api/v1/auth/register", json={"full_name": "X", "email": "nope", "phone": "1", "password": "1"})
    assert bad.status_code == 400 and error_code(bad) == "validation_error"
    assert "email" in bad.get_json()["error"]["details"]["fields"]
    dup = client.post("/api/v1/auth/register", json={
        "full_name": "Дублікат", "email": "PAT@test.ua", "phone": "+380671112233", "password": "qwerty1"})
    assert dup.status_code == 409


def test_login_wrong_password_and_blocked(client, world, container, login):
    assert client.post("/api/v1/auth/login", json={"email": "pat@test.ua", "password": "bad"}).status_code == 401
    container.admin.set_patient_active(world["patient"].id, False)
    resp = client.post("/api/v1/auth/login", json={"email": "pat@test.ua", "password": PASSWORD})
    assert resp.status_code == 401


def test_requires_auth_and_roles(client, world, login):
    assert client.get("/api/v1/me/appointments").status_code == 401
    assert client.get("/api/v1/admin/stats", headers=login("pat@test.ua")).status_code == 403
    assert client.get("/api/v1/admin/stats", headers=login("admin@test.ua")).status_code == 200


def test_public_catalog(client, world):
    doctors = client.get("/api/v1/doctors?q=Тест").get_json()
    assert doctors[0]["working_hours"][0] == {"weekday": 0, "start": "09:00", "end": "12:00"}
    slots = client.get(f"/api/v1/doctors/{world['doctor'].id}/slots?date=2026-12-08").get_json()
    assert len(slots["slots"]) == 6 and all(s["available"] for s in slots["slots"])
    assert client.get("/api/v1/doctors/999").status_code == 404


def test_full_booking_flow(client, world, login, clock):
    patient, doctor = login("pat@test.ua"), login("doc@test.ua")
    created = client.post("/api/v1/appointments", headers=patient,
                          json={"doctor_id": world["doctor"].id, "starts_at": "2026-12-07T10:00", "reason": "Огляд"})
    assert created.status_code == 201
    appt = created.get_json()
    assert appt["status"] == "scheduled" and appt["allowed_actions"] == ["cancel"]

    # пацієнт не може підтвердити, лікар — може
    assert client.post(f"/api/v1/appointments/{appt['id']}/confirm", headers=patient).status_code == 403
    confirmed = client.post(f"/api/v1/appointments/{appt['id']}/confirm", headers=doctor).get_json()
    assert confirmed["status"] == "confirmed"

    schedule = client.get("/api/v1/me/appointments?date=2026-12-07", headers=doctor).get_json()
    assert [a["id"] for a in schedule] == [appt["id"]]

    done = client.post(f"/api/v1/appointments/{appt['id']}/complete", headers=doctor, json={"notes": "Здоровий"})
    assert done.get_json()["status"] == "completed"

    history = client.get("/api/v1/me/appointments?scope=all", headers=patient).get_json()
    assert history[0]["doctor_notes"] == "Здоровий" and history[0]["allowed_actions"] == []

    again = client.post(f"/api/v1/appointments/{appt['id']}/cancel", headers=patient)
    assert again.status_code == 409 and error_code(again) == "invalid_transition"


def test_booking_conflict_returns_409(client, world, login):
    body = {"doctor_id": world["doctor"].id, "starts_at": "2026-12-08T09:00"}
    assert client.post("/api/v1/appointments", headers=login("pat@test.ua"), json=body).status_code == 201
    resp = client.post("/api/v1/appointments", headers=login("other@test.ua"), json=body)
    assert resp.status_code == 409 and resp.get_json()["error"]["details"]["rule"] == "slot_free"


def test_patient_cannot_see_foreign_appointment(client, world, login):
    appt = client.post("/api/v1/appointments", headers=login("pat@test.ua"),
                       json={"doctor_id": world["doctor"].id, "starts_at": "2026-12-08T09:00"}).get_json()
    assert client.get(f"/api/v1/appointments/{appt['id']}", headers=login("other@test.ua")).status_code == 403


def test_admin_books_for_patient_and_manages_catalog(client, world, login):
    admin = login("admin@test.ua")
    appt = client.post("/api/v1/appointments", headers=admin, json={
        "doctor_id": world["doctor"].id, "patient_id": world["other"].id, "starts_at": "2026-12-09T11:30"})
    assert appt.status_code == 201 and appt.get_json()["patient_id"] == world["other"].id

    spec = client.post("/api/v1/admin/specializations", headers=admin, json={"name": "Кардіолог"}).get_json()
    doc = client.post("/api/v1/admin/doctors", headers=admin, json={
        "full_name": "Новий Лікар", "email": "new.doc@test.ua", "password": "doctor1",
        "specialization_id": spec["id"], "slot_minutes": 20,
        "working_hours": [{"weekday": 1, "start": "10:00", "end": "12:00"}]})
    assert doc.status_code == 201 and doc.get_json()["working_hours"][0]["weekday"] == 1

    updated = client.put(f"/api/v1/admin/doctors/{doc.get_json()['id']}/working-hours", headers=admin,
                         json=[{"weekday": 3, "start": "08:00", "end": "09:00"}]).get_json()
    assert [h["weekday"] for h in updated["working_hours"]] == [3]

    bad_hours = client.put(f"/api/v1/admin/doctors/{doc.get_json()['id']}/working-hours", headers=admin,
                           json=[{"weekday": 3, "start": "12:00", "end": "09:00"}])
    assert bad_hours.status_code == 400

    assert client.delete(f"/api/v1/admin/specializations/{spec['id']}", headers=admin).status_code == 409
    assert client.delete(f"/api/v1/admin/doctors/{doc.get_json()['id']}", headers=admin).status_code == 204
    assert all(d["email"] != "new.doc@test.ua" for d in client.get("/api/v1/doctors").get_json())


def test_admin_settings_and_reports(client, world, login):
    admin = login("admin@test.ua")
    s = client.put("/api/v1/admin/settings", headers=admin, json={"cancel_min_hours": 6, "clinic_name": "Клініка"})
    assert s.get_json()["cancel_min_hours"] == 6
    assert client.get("/api/v1/clinic").get_json()["clinic_name"] == "Клініка"
    rep = client.get("/api/v1/reports/appointments-count?from=2026-12-01&to=2026-12-07&group_by=month", headers=admin)
    assert rep.status_code == 200 and rep.get_json()["rows"][0]["label"] == "гру 2026"
    csv = client.get("/api/v1/reports/new-patients?format=csv", headers=admin)
    assert csv.headers["Content-Type"].startswith("text/csv")
    assert client.get("/api/v1/reports/unknown", headers=admin).status_code == 404


def test_profile_update(client, world, login):
    patient = login("pat@test.ua")
    resp = client.patch("/api/v1/me/profile", headers=patient, json={"preferred_channel": "both", "phone": "+380991112233"})
    assert resp.get_json()["preferred_channel"] == "both"
    future = client.patch("/api/v1/me/profile", headers=patient, json={"birth_date": "2030-01-01"})
    assert future.status_code == 400


def test_unknown_api_route_is_json_404(client):
    resp = client.get("/api/v1/does-not-exist")
    assert resp.status_code == 404 and error_code(resp) == "not_found"


def test_token_expires_by_application_clock(client, world, login, clock):
    from datetime import timedelta
    headers = login("pat@test.ua")
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 200
    clock.moment = clock.moment + timedelta(hours=9)  # TTL у тестах — 8 год
    resp = client.get("/api/v1/auth/me", headers=headers)
    assert resp.status_code == 401 and "Сесія завершилась" in resp.get_json()["error"]["message"]


def test_admin_registers_and_edits_patient(client, world, login):
    admin = login("admin@test.ua")
    created = client.post("/api/v1/admin/patients", headers=admin, json={
        "full_name": "Телефонний Пацієнт", "email": "phone@test.ua", "phone": "+380631112233"})
    assert created.status_code == 201
    body = created.get_json()
    assert body["preferred_channel"] == "sms" and len(body["temporary_password"]) >= 6
    assert client.post("/api/v1/auth/login", json={"email": "phone@test.ua",
                                                   "password": body["temporary_password"]}).status_code == 200
    updated = client.put(f"/api/v1/admin/patients/{body['id']}", headers=admin,
                         json={"phone": "+380671234567", "birth_date": "1985-03-03"}).get_json()
    assert updated["phone"] == "+380671234567" and updated["birth_date"] == "1985-03-03"
    dup = client.post("/api/v1/admin/patients", headers=admin, json={
        "full_name": "Дубль", "email": "pat@test.ua", "phone": "+380631112233"})
    assert dup.status_code == 409
