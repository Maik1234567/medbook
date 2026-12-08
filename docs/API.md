# MedBook REST API (v1)

Базовий шлях: `/api/v1`. Формат: JSON (UTF-8). Автентифікація: `Authorization: Bearer <JWT>`.

Дати: `YYYY-MM-DD`. Дата й час (локальний час клініки): `YYYY-MM-DDTHH:MM`.
Дні тижня: `0` = понеділок … `6` = неділя.

## Помилки

Усі помилки мають однаковий формат:

```json
{ "error": { "code": "validation_error", "message": "Людський опис", "details": {} } }
```

| HTTP | code |
|------|------|
| 400 | `validation_error` |
| 401 | `unauthorized` |
| 403 | `forbidden` |
| 404 | `not_found` |
| 409 | `conflict`, `invalid_transition`, `booking_rejected` |

## Об'єкти

**User** (поля залежать від ролі):

```json
{
  "id": 1, "email": "patient@medbook.ua", "full_name": "Олена Петренко",
  "phone": "+380671112233", "role": "patient", "is_active": true,
  "created_at": "2026-12-01T10:00",
  "birth_date": "1990-05-01", "preferred_channel": "email",          // лише patient
  "specialization_id": 2, "specialization_name": "Кардіолог",         // лише doctor
  "room": "204", "bio": "...", "experience_years": 12, "slot_minutes": 30
}
```

`preferred_channel`: `email` | `sms` | `both` (сповіщення в кабінеті надсилаються завжди).

**Specialization**: `{ "id": 1, "name": "Кардіолог", "description": "...", "doctors_count": 2 }`

**Doctor**:

```json
{
  "id": 5, "full_name": "...", "email": "...", "phone": "...",
  "specialization_id": 2, "specialization_name": "Кардіолог",
  "bio": "...", "room": "204", "experience_years": 12, "slot_minutes": 30,
  "is_active": true,
  "working_hours": [ { "weekday": 0, "start": "09:00", "end": "15:00" } ]
}
```

**Slots** (відповідь `GET /doctors/{id}/slots`):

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
  "doctor_id": 5, "doctor_name": "...", "specialization_name": "Кардіолог", "room": "204",
  "starts_at": "2026-12-08T09:00", "ends_at": "2026-12-08T09:30",
  "status": "scheduled", "reason": "...", "doctor_notes": null,
  "cancelled_by": null, "created_at": "2026-12-07T13:00",
  "allowed_actions": ["confirm", "cancel", "complete", "no_show"]
}
```

`status`: `scheduled` (заплановано) → `confirmed` (підтверджено) → `completed` (відбувся) | `cancelled` (скасовано) | `no_show` (пацієнт не прийшов).
`allowed_actions` — дії, дозволені поточному користувачу в поточному стані запису.

**Notification**:

```json
{ "id": 1, "user_id": 3, "user_name": "...", "channel": "email", "subject": "...",
  "body": "...", "status": "sent", "event": "appointment_booked", "created_at": "2026-12-07T13:00" }
```

`channel`: `email` | `sms` | `in_app`. `status`: `sent` | `failed`.

**Report**:

```json
{
  "report": "appointments-count", "title": "Кількість прийомів",
  "params": { "from": "2026-11-01", "to": "2026-12-31", "group_by": "day" },
  "columns": [ { "key": "label", "title": "День" }, { "key": "total", "title": "Усього" } ],
  "rows": [ { "label": "2026-12-01", "total": 5 } ],
  "chart": { "type": "bar", "labels": ["2026-12-01"], "series": [ { "name": "Усього", "data": [5] } ] },
  "summary": { "total": 123 }
}
```

## Ендпоінти

### Автентифікація

| Метод | Шлях | Хто | Тіло / параметри | Відповідь |
|---|---|---|---|---|
| POST | `/auth/register` | гість | `full_name, email, phone, birth_date, password` | 201 `{token, user}` |
| POST | `/auth/login` | гість | `email, password` | `{token, user}` |
| GET | `/auth/me` | усі | — | User |

### Публічний каталог

| Метод | Шлях | Параметри | Відповідь |
|---|---|---|---|
| GET | `/clinic` | — | `{clinic_name, clinic_phone, clinic_address, booking_horizon_days}` |
| GET | `/specializations` | — | `[Specialization]` |
| GET | `/doctors` | `specialization_id`, `q` | `[Doctor]` (лише активні) |
| GET | `/doctors/{id}` | — | Doctor |
| GET | `/doctors/{id}/slots` | `date` | Slots |

### Особистий кабінет (пацієнт / лікар)

| Метод | Шлях | Хто | Тіло / параметри | Відповідь |
|---|---|---|---|---|
| GET | `/me/profile` | усі | — | User |
| PATCH | `/me/profile` | усі | `full_name, phone`; пацієнт: `birth_date, preferred_channel`; лікар: `bio` | User |
| GET | `/me/appointments` | пацієнт, лікар | `scope=upcoming\|past\|all`, `date`, `from`, `to`, `status` | `[Appointment]` |
| GET | `/me/notifications` | усі | — | `[Notification]` |
| GET | `/me/working-hours` | лікар | — | `[{weekday,start,end}]` |

### Записи на прийом

| Метод | Шлях | Хто | Тіло | Відповідь |
|---|---|---|---|---|
| POST | `/appointments` | пацієнт, адмін | `doctor_id, starts_at, reason`; адмін додає `patient_id` | 201 Appointment |
| GET | `/appointments/{id}` | власник, лікар, адмін | — | Appointment |
| POST | `/appointments/{id}/cancel` | пацієнт, лікар, адмін | — | Appointment |
| POST | `/appointments/{id}/confirm` | лікар, адмін | — | Appointment |
| POST | `/appointments/{id}/complete` | лікар, адмін | `notes?` | Appointment |
| POST | `/appointments/{id}/no-show` | лікар, адмін | — | Appointment |

### Адміністрування (роль `admin`)

| Метод | Шлях | Тіло / параметри | Відповідь |
|---|---|---|---|
| GET | `/admin/stats` | — | `{patients, doctors, appointments_today, appointments_upcoming, notifications_sent, new_patients_month}` |
| GET, POST | `/admin/specializations` | `name, description` | `[Specialization]` / 201 Specialization |
| PUT, DELETE | `/admin/specializations/{id}` | `name, description` | Specialization / 204 |
| GET, POST | `/admin/doctors` | `full_name, email, phone, password, specialization_id, room, bio, experience_years, slot_minutes, working_hours?` | `[Doctor]` (усі) / 201 Doctor |
| GET, PUT, DELETE | `/admin/doctors/{id}` | ті самі поля (без `password`) + `is_active` | Doctor / 204 (деактивація) |
| PUT | `/admin/doctors/{id}/working-hours` | `[{weekday, start, end}]` | Doctor |
| GET, POST | `/admin/patients` | `q` / `full_name, email, phone, birth_date?, preferred_channel?, password?` | `[User]` / 201 User + `temporary_password` (якщо пароль не задано) |
| PUT | `/admin/patients/{id}` | `full_name, email, phone, birth_date, preferred_channel, is_active` | User |
| PATCH | `/admin/patients/{id}` | `is_active` | User |
| GET | `/admin/appointments` | `status, doctor_id, patient_id, from, to` | `[Appointment]` |
| GET | `/admin/notifications` | `channel` | `[Notification]` (останні 300) |
| GET | `/admin/audit-log` | — | `[{id, event, payload, created_at}]` (останні 300) |
| POST | `/admin/reminders/run` | — | `{sent}` |
| GET, PUT | `/admin/settings` | `reminder_hours_before, booking_horizon_days, max_active_appointments, cancel_min_hours, clinic_name, clinic_phone, clinic_address` | Settings |

### Звіти (роль `admin`)

Усі звіти приймають `from`, `to` (дати) і `format=json|csv`.

| Метод | Шлях | Додаткові параметри |
|---|---|---|
| GET | `/reports/appointments-count` | `group_by=day\|month\|doctor` |
| GET | `/reports/doctor-workload` | — |
| GET | `/reports/new-patients` | `group_by=day\|month` |
