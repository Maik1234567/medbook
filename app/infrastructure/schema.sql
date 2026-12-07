-- MedBook: схема бази даних (SQLite)
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    email           TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    password_hash   TEXT    NOT NULL,
    role            TEXT    NOT NULL CHECK (role IN ('patient', 'doctor', 'admin')),
    full_name       TEXT    NOT NULL,
    phone           TEXT    NOT NULL DEFAULT '',
    is_active       INTEGER NOT NULL DEFAULT 1,
    created_at      TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS patients (
    user_id           INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    birth_date        TEXT,
    preferred_channel TEXT NOT NULL DEFAULT 'email' CHECK (preferred_channel IN ('email', 'sms', 'both'))
);

CREATE TABLE IF NOT EXISTS specializations (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS doctors (
    user_id           INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    specialization_id INTEGER NOT NULL REFERENCES specializations(id),
    bio               TEXT    NOT NULL DEFAULT '',
    room              TEXT    NOT NULL DEFAULT '',
    experience_years  INTEGER NOT NULL DEFAULT 0,
    slot_minutes      INTEGER NOT NULL DEFAULT 30 CHECK (slot_minutes BETWEEN 10 AND 120)
);

CREATE TABLE IF NOT EXISTS working_hours (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    doctor_id  INTEGER NOT NULL REFERENCES doctors(user_id) ON DELETE CASCADE,
    weekday    INTEGER NOT NULL CHECK (weekday BETWEEN 0 AND 6),
    start_time TEXT    NOT NULL,
    end_time   TEXT    NOT NULL,
    UNIQUE (doctor_id, weekday),
    CHECK (start_time < end_time)
);

CREATE TABLE IF NOT EXISTS appointments (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id       INTEGER NOT NULL REFERENCES patients(user_id),
    doctor_id        INTEGER NOT NULL REFERENCES doctors(user_id),
    starts_at        TEXT    NOT NULL,
    ends_at          TEXT    NOT NULL,
    status           TEXT    NOT NULL CHECK (status IN ('scheduled', 'confirmed', 'completed', 'cancelled', 'no_show')),
    reason           TEXT    NOT NULL DEFAULT '',
    doctor_notes     TEXT,
    cancelled_by     TEXT,
    reminder_sent_at TEXT,
    created_at       TEXT    NOT NULL,
    updated_at       TEXT    NOT NULL
);

-- Гарантія на рівні БД: один лікар не може мати два активні записи на той самий час
CREATE UNIQUE INDEX IF NOT EXISTS ux_appointments_doctor_slot_active
    ON appointments (doctor_id, starts_at)
    WHERE status IN ('scheduled', 'confirmed');

CREATE INDEX IF NOT EXISTS ix_appointments_patient ON appointments (patient_id, starts_at);
CREATE INDEX IF NOT EXISTS ix_appointments_doctor  ON appointments (doctor_id, starts_at);
CREATE INDEX IF NOT EXISTS ix_appointments_status  ON appointments (status, starts_at);

CREATE TABLE IF NOT EXISTS notifications (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    channel    TEXT    NOT NULL CHECK (channel IN ('email', 'sms', 'in_app')),
    recipient  TEXT    NOT NULL DEFAULT '',
    subject    TEXT    NOT NULL,
    body       TEXT    NOT NULL,
    status     TEXT    NOT NULL CHECK (status IN ('sent', 'failed')),
    event      TEXT    NOT NULL DEFAULT '',
    created_at TEXT    NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_notifications_user ON notifications (user_id, created_at);

CREATE TABLE IF NOT EXISTS audit_log (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    event      TEXT NOT NULL,
    payload    TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
