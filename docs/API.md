# MedBook REST API (v1)

Base path: `/api/v1`. Format: JSON (UTF-8). Authentication: `Authorization: Bearer <JWT>`.

Dates: `YYYY-MM-DD`. Date and time (clinic local time): `YYYY-MM-DDTHH:MM`.
Weekdays: `0` = Monday … `6` = Sunday.

## Errors

All errors share the same format:

```json
{ "error": { "code": "validation_error", "message": "Human-readable description", "details": {} } }
```

| HTTP | code |
|------|------|
| 400 | `validation_error` |
| 401 | `unauthorized` |
| 403 | `forbidden` |
| 404 | `not_found` |
| 409 | `conflict`, `invalid_transition`, `booking_rejected` |

## Objects

**User** (fields depend on the role):

```json
{
  "id": 1, "email": "patient@medbook.ua", "full_name": "Olena Petrenko",
  "phone": "+380671112233", "role": "patient", "is_active": true,
  "created_at": "2026-12-01T10:00",
  "birth_date": "1990-05-01", "preferred_channel": "email",          // patient only
  "specialization_id": 2, "specialization_name": "Cardiologist",      // doctor only
  "room": "204", "bio": "...", "experience_years": 12, "slot_minutes": 30
}
```

`preferred_channel`: `email` | `sms` | `both` (in-app notifications are always sent).

**Specialization**: `{ "id": 1, "name": "Cardiologist", "description": "...", "doctors_count": 2 }`

**Doctor**:

```json
{
  "id": 5, "full_name": "...", "email": "...", "phone": "...",
  "specialization_id": 2, "specialization_name": "Cardiologist",
  "bio": "...", "room": "204", "experience_years": 12, "slot_minutes": 30,
  "is_active": true,
  "working_hours": [ { "weekday": 0, "start": "09:00", "end": "15:00" } ]
}
```

**Slots** (response of `GET /doctors/{id}/slots`):

```json
{
  "doctor_id": 5, "date": "2026-12-08", "slot_minutes": 30,
  "slots": [ { "start": "2026-12-08T09:00", "end": "2026-12-08T09:30", "available": true } ]
}
```

**Appointment**:

```json
{
  "id": 10, "patient_id": 3, "patient_name": "...", "patient_phone": "...",
  "doctor_id": 5, "doctor_name": "...", "specialization_name": "Cardiologist", "room": "204",
  "starts_at": "2026-12-08T09:00", "ends_at": "2026-12-08T09:30",
  "status": "scheduled", "reason": "...", "doctor_notes": null,
  "cancelled_by": null, "created_at": "2026-12-07T13:00",
  "allowed_actions": ["confirm", "cancel", "complete", "no_show"]
}
```

`status`: `scheduled` → `confirmed` → `completed` | `cancelled` | `no_show` (the patient did not show up).
`allowed_actions`: the actions the current user may perform in the appointment's current state.

**Notification**:

```json
{ "id": 1, "user_id": 3, "user_name": "...", "channel": "email", "subject": "...",
  "body": "...", "status": "sent", "event": "appointment_booked", "created_at": "2026-12-07T13:00" }
```

`channel`: `email` | `sms` | `in_app`. `status`: `sent` | `failed`.

**Report**:

```json
{
  "report": "appointments-count", "title": "Number of appointments",
  "params": { "from": "2026-11-01", "to": "2026-12-31", "group_by": "day" },
  "columns": [ { "key": "label", "title": "Day" }, { "key": "total", "title": "Total" } ],
  "rows": [ { "label": "2026-12-01", "total": 5 } ],
  "chart": { "type": "bar", "labels": ["2026-12-01"], "series": [ { "name": "Total", "data": [5] } ] },
  "summary": { "total": 123 }
}
```

## Endpoints

### Authentication

| Method | Path | Who | Body / parameters | Response |
|---|---|---|---|---|
| POST | `/auth/register` | guest | `full_name, email, phone, birth_date, password` | 201 `{token, user}` |
| POST | `/auth/login` | guest | `email, password` | `{token, user}` |
| GET | `/auth/me` | everyone | — | User |

### Public catalog

| Method | Path | Parameters | Response |
|---|---|---|---|
| GET | `/clinic` | — | `{clinic_name, clinic_phone, clinic_address, booking_horizon_days}` |
| GET | `/specializations` | — | `[Specialization]` |
| GET | `/doctors` | `specialization_id`, `q` | `[Doctor]` (active only) |
| GET | `/doctors/{id}` | — | Doctor |
| GET | `/doctors/{id}/slots` | `date` | Slots |

### Personal account (patient / doctor)

| Method | Path | Who | Body / parameters | Response |
|---|---|---|---|---|
| GET | `/me/profile` | everyone | — | User |
| PATCH | `/me/profile` | everyone | `full_name, phone`; patient: `birth_date, preferred_channel`; doctor: `bio` | User |
| GET | `/me/appointments` | patient, doctor | `scope=upcoming\|past\|all`, `date`, `from`, `to`, `status` | `[Appointment]` |
| GET | `/me/notifications` | everyone | — | `[Notification]` |
| GET | `/me/working-hours` | doctor | — | `[{weekday,start,end}]` |

### Appointments

| Method | Path | Who | Body | Response |
|---|---|---|---|---|
| POST | `/appointments` | patient, admin | `doctor_id, starts_at, reason`; an admin also passes `patient_id` | 201 Appointment |
| GET | `/appointments/{id}` | owner, doctor, admin | — | Appointment |
| POST | `/appointments/{id}/cancel` | patient, doctor, admin | — | Appointment |
| POST | `/appointments/{id}/confirm` | doctor, admin | — | Appointment |
| POST | `/appointments/{id}/complete` | doctor, admin | `notes?` | Appointment |
| POST | `/appointments/{id}/no-show` | doctor, admin | — | Appointment |

### Administration (`admin` role)

| Method | Path | Body / parameters | Response |
|---|---|---|---|
| GET | `/admin/stats` | — | `{patients, doctors, appointments_today, appointments_upcoming, notifications_sent, new_patients_month}` |
| GET, POST | `/admin/specializations` | `name, description` | `[Specialization]` / 201 Specialization |
| PUT, DELETE | `/admin/specializations/{id}` | `name, description` | Specialization / 204 |
| GET, POST | `/admin/doctors` | `full_name, email, phone, password, specialization_id, room, bio, experience_years, slot_minutes, working_hours?` | `[Doctor]` (all) / 201 Doctor |
| GET, PUT, DELETE | `/admin/doctors/{id}` | the same fields (without `password`) + `is_active` | Doctor / 204 (deactivation) |
| PUT | `/admin/doctors/{id}/working-hours` | `[{weekday, start, end}]` | Doctor |
| GET, POST | `/admin/patients` | `q` / `full_name, email, phone, birth_date?, preferred_channel?, password?` | `[User]` / 201 User + `temporary_password` (if no password was given) |
| PUT | `/admin/patients/{id}` | `full_name, email, phone, birth_date, preferred_channel, is_active` | User |
| PATCH | `/admin/patients/{id}` | `is_active` | User |
| GET | `/admin/appointments` | `status, doctor_id, patient_id, from, to` | `[Appointment]` |
| GET | `/admin/notifications` | `channel` | `[Notification]` (latest 300) |
| GET | `/admin/audit-log` | — | `[{id, event, payload, created_at}]` (latest 300) |
| POST | `/admin/reminders/run` | — | `{sent}` |
| GET, PUT | `/admin/settings` | `reminder_hours_before, booking_horizon_days, max_active_appointments, cancel_min_hours, clinic_name, clinic_phone, clinic_address` | Settings |

### Reports (`admin` role)

All reports accept `from`, `to` (dates) and `format=json|csv`.

| Method | Path | Extra parameters |
|---|---|---|
| GET | `/reports/appointments-count` | `group_by=day\|month\|doctor` |
| GET | `/reports/doctor-workload` | — |
| GET | `/reports/new-patients` | `group_by=day\|month` |
