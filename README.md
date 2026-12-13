# MedBook: online doctor booking system

Course project for "Software Documentation and Design Patterns"
(Lviv Polytechnic National University, variant 9).

MedBook is a web application for booking doctor appointments online. It has separate accounts for
patients, doctors and administrators, reminders (e-mail / SMS / in-app) and reports for clinic management.
The backend is a Flask REST API with data stored in SQLite; the interface is a single-page application (SPA)
in plain JavaScript. The architecture uses 11 GoF patterns and follows the SOLID and GRASP principles.

![Home page](docs/screenshots/01_home.png)

## Features

**Patient**
- sign up (full name, phone, e-mail, date of birth) and sign in;
- doctor catalog by specialization, search by name;
- view a doctor's free slots and book the chosen time online;
- "My appointments": upcoming visits and history with the doctor's conclusions, cancellation;
- in-app notifications, choice of reminder channel (e-mail, SMS or both).

**Doctor**
- daily appointment schedule with actions: confirm, complete (with a conclusion), no-show, cancel;
- appointment history filtered by status;
- profile and working hours.

**Administrator**
- dashboard with statistics;
- management of doctors (including working hours), specializations and patients (registration by reception, editing, blocking);
- appointment management: filtered list, booking on behalf of a patient, status changes;
- notification log and event (audit) log, manual reminder run;
- clinic settings (reminder lead time, booking horizon, limits);
- reports with charts and CSV export:
  - number of appointments per day / month / doctor;
  - doctor workload;
  - new patients over time.

**The system** sends appointment reminders automatically (background scheduler, or the
`flask --app run send-reminders` command for cron).

## Tech stack

| Part | Technologies |
|---|---|
| Backend | Python 3.10+, Flask 3 (REST API, Blueprints), pydantic 2 (DTO validation), PyJWT (authentication), Werkzeug (PBKDF2 password hashing) |
| Database | SQLite 3 (foreign keys, partial unique index against double booking, WAL) |
| Frontend | HTML5, CSS3, JavaScript (ES modules), custom SVG charts; no frameworks, no build step |
| Tests | pytest (54 tests: unit tests for the patterns + integration tests for the REST API) |
| CI | GitHub Actions (pytest on Python 3.10 and 3.12) |
| Documentation | Graphviz, Mermaid, matplotlib (UML diagrams) |

## Quick start

Requires **Python 3.10 or newer** (`python3 --version`). The system `python3` on macOS is usually
3.9: install a newer one from [python.org](https://www.python.org/downloads/) or with
`brew install python@3.12`, and create the virtual environment with it: `python3.12 -m venv .venv`.

```bash
git clone https://github.com/Maik1234567/medbook.git
cd medbook

python3 -m venv .venv              # or: python3.12 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

flask --app run seed               # creates instance/medbook.db and fills it with demo data
python run.py                      # starts the server
```

Open **http://127.0.0.1:8000** in your browser.

> Port 8000 is used on purpose: on macOS port 5000 is taken by the AirPlay Receiver service.
> To use another port: `PORT=8080 python run.py`.

### Demo accounts

| Role | E-mail | Password |
|---|---|---|
| Administrator | `admin@medbook.ua` | `admin123` |
| Doctor (general practitioner) | `o.kovalenko@medbook.ua` | `doctor123` |
| Patient | `patient@medbook.ua` | `patient123` |

All other doctors use the password `doctor123` (their e-mails are shown in the admin panel), and the
generated patients use `patient123`. Demo data is built relative to the current date (about 150 days of
history and 2 weeks ahead), so before a demo just run `flask --app run seed` again.

### Useful commands

```bash
pytest                                   # run the tests
flask --app run seed                     # reseed the database with demo data
flask --app run init-db --reset          # empty database
flask --app run create-admin you@mail.ua secret123 --name "Reception"
flask --app run send-reminders           # send reminders manually (for cron)
FLASK_DEBUG=1 python run.py              # development mode with auto-reload
```

### Configuration

Settings come from environment variables or a `.env` file (see `.env.example`):

| Variable | Default | Purpose |
|---|---|---|
| `MEDBOOK_SECRET_KEY` | dev key | secret for signing JWTs (always set your own in production) |
| `MEDBOOK_DATABASE` | `instance/medbook.db` | path to the SQLite file |
| `MEDBOOK_REMINDER_INTERVAL` | `300` | how often (in seconds) the background scheduler checks for reminders; `0` disables it |
| `MEDBOOK_SMTP_HOST`, `_PORT`, `_USER`, `_PASSWORD` | — | real SMTP for e-mail; without it, messages are saved to `instance/outbox/email/*.eml` |

The SMS provider is emulated in this course project (independently of SMTP): requests to it are written to `instance/outbox/sms.log`. For real SMS, write an adapter for the provider's API.

## Architecture

![Architecture](docs/diagrams/architecture.png)

The application follows a layered architecture:

```
frontend/                  SPA: router, ApiClient, Store, pages, SVG charts
app/
├── api/                   REST controllers (Flask Blueprints), DTOs (pydantic), JWT, error handling
├── services/
│   ├── booking/           BookingFacade, validator chain, AppointmentBuilder, access policy, slots
│   ├── reports/           ReportTemplate, grouping strategies, ReportFactory
│   ├── accounts.py        sign-up, sign-in (JWT), profile
│   ├── admin.py           clinic administration
│   └── reminders.py       reminders + background scheduler
├── domain/                entities, appointment states (State), UserFactory, Clock, settings
├── events/                EventBus (Observer), domain events, listeners
├── notifications/         Notifier, e-mail/SMS adapters, decorators, factory method
├── infrastructure/        Database (Singleton), schema.sql, repositories
├── container.py           Composition Root: creates and wires objects (DI)
├── seed.py, cli.py        demo data, CLI commands
tests/                     pytest
docs/                      API.md, UML diagrams, screenshots
```

## Design patterns

![Class diagram](docs/diagrams/class_overview.png)

| Pattern | Where | Why |
|---|---|---|
| **Singleton** | `Database`, `EventBus` (`SingletonMeta` metaclass): `app/infrastructure/database.py`, `app/events/event_bus.py` | one database access point and one event bus per process |
| **Factory Method** | `NotifierCreator` and its subclasses (`create_notifier()`), the `NotifierFactory` registry: `app/notifications/factory.py` | creating channel notifiers without depending on concrete classes (alongside the simple factories `UserFactory`, `ReportFactory`) |
| **Builder** | `AppointmentBuilder`: `app/services/booking/builder.py` | step-by-step creation of a valid appointment |
| **Adapter** | `EmailNotifierAdapter`, `SmsNotifierAdapter`: `app/notifications/adapters.py` | fitting the SMTP client and the SMS provider API to the common `Notifier` interface |
| **Decorator** | `RetryNotifierDecorator`, `LoggingNotifierDecorator`, `PersistingNotifierDecorator`: `app/notifications/decorators.py` | retries, logging and delivery records without changing the notifiers |
| **Facade** | `BookingFacade`: `app/services/booking/facade.py` | one simple entry point to the booking subsystem for the REST controllers |
| **Observer** | `EventBus` + `NotificationListener`, `AuditLogListener`: `app/events/` | booking knows nothing about notifications or auditing; new reactions are added by subscribing |
| **State** | `AppointmentState` and 5 states: `app/domain/appointment_states.py` | allowed appointment transitions (scheduled → confirmed → completed / cancelled / no-show) |
| **Strategy** | `GroupingStrategy` by day / month / doctor: `app/services/reports/grouping.py` | interchangeable grouping of report data |
| **Template Method** | `ReportTemplate.generate()`, `BaseRepository`: `app/services/reports/base.py`, `app/infrastructure/repositories/base.py` | a shared algorithm for building a report / running a query, with the steps in subclasses |
| **Chain of Responsibility** | `BookingValidator` and 8 rules: `app/services/booking/validators.py` | booking rules checked one after another; a new rule is a new class |

Also used: **Repository**, **Service Layer**, **Dependency Injection / Composition Root**, **DTO**,
**Simple Factory** (`UserFactory`, `ReportFactory`), **Application Factory** (Flask), and the **SOLID** and **GRASP** principles (Information Expert, Creator, Controller,
Low Coupling, High Cohesion, Polymorphism, Pure Fabrication, Indirection, Protected Variations).

Detailed diagrams: [docs/diagrams](docs/diagrams/README.md).

## REST API

All endpoints and formats are described in [docs/API.md](docs/API.md). In short:

```
POST /api/v1/auth/register | /auth/login        GET /api/v1/auth/me
GET  /api/v1/specializations | /doctors | /doctors/{id} | /doctors/{id}/slots?date=
GET  /api/v1/me/appointments?scope=upcoming|past  PATCH /api/v1/me/profile  GET /api/v1/me/notifications
POST /api/v1/appointments                        POST /api/v1/appointments/{id}/confirm|cancel|complete|no-show
     /api/v1/admin/...  (doctors, specializations, patients, appointments, notifications, audit, settings)
GET  /api/v1/reports/appointments-count|doctor-workload|new-patients?from=&to=&group_by=&format=csv
```

Example:

```bash
TOKEN=$(curl -s -X POST localhost:8000/api/v1/auth/login -H 'Content-Type: application/json' \
  -d '{"email":"patient@medbook.ua","password":"patient123"}' | python3 -c 'import sys,json;print(json.load(sys.stdin)["token"])')
curl -s localhost:8000/api/v1/me/appointments?scope=upcoming -H "Authorization: Bearer $TOKEN"
```

## Screenshots

| | |
|---|---|
| ![](docs/screenshots/03_doctor_booking.png) | ![](docs/screenshots/05_my_appointments.png) |
| ![](docs/screenshots/11_doctor_schedule.png) | ![](docs/screenshots/20_admin_reports.png) |

## License

Educational project. The code may be used for learning purposes.
