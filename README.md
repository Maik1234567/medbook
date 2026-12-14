# MedBook — система онлайн-запису до лікаря

Курсова робота з дисципліни «Документування програмного забезпечення та шаблони проектування»
(НУ «Львівська політехніка», варіант 9).

MedBook — веб-застосунок для онлайн-запису пацієнтів до лікарів з кабінетами пацієнта, лікаря й
адміністратора, нагадуваннями (e-mail / SMS / у кабінеті) та звітами для адміністрації.
Бекенд — REST API на Flask, дані зберігаються в SQLite, інтерфейс — односторінковий застосунок (SPA)
на чистому JavaScript. В архітектурі застосовано 11 GoF-патернів, принципи SOLID і GRASP.

![Головна сторінка](docs/screenshots/01_home.png)

## Можливості

**Пацієнт**
- реєстрація (ПІБ, телефон, e-mail, дата народження) і вхід;
- каталог лікарів за спеціалізаціями, пошук за ПІБ;
- перегляд вільних слотів лікаря й онлайн-запис на обраний час;
- «Мої записи»: майбутні прийоми та історія з висновками лікаря, скасування запису;
- сповіщення в кабінеті, вибір каналу нагадувань (e-mail, SMS або обидва).

**Лікар**
- розклад прийомів на день з діями: підтвердити, завершити (з висновком), «не з'явився», скасувати;
- історія прийомів з фільтром за статусом;
- профіль і графік роботи.

**Адміністратор**
- дашборд зі статистикою;
- керування лікарями (включно з графіком роботи), спеціалізаціями, пацієнтами (реєстрація пацієнта реєстратурою, редагування, блокування);
- керування записами: перегляд з фільтрами, запис пацієнта на прийом, зміна статусу;
- журнал сповіщень і журнал подій (аудит), ручний запуск нагадувань;
- налаштування клініки (за скільки годин нагадувати, горизонт запису, ліміти);
- звіти з графіками й експортом у CSV:
  - кількість прийомів за день / місяць / лікаря;
  - завантаженість лікарів;
  - динаміка нових пацієнтів.

**Система** автоматично надсилає нагадування про прийоми (фоновий планувальник або команда
`flask --app run send-reminders` для cron).

## Технологічний стек

| Частина | Технології |
|---|---|
| Бекенд | Python 3.10+, Flask 3 (REST API, Blueprints), pydantic 2 (валідація DTO), PyJWT (автентифікація), Werkzeug (хешування паролів PBKDF2) |
| База даних | SQLite 3 (зовнішні ключі, частковий унікальний індекс від подвійного бронювання, WAL) |
| Фронтенд | HTML5, CSS3, JavaScript (ES-модулі), власні SVG-графіки — без фреймворків і збирання |
| Тести | pytest (55 тестів: модульні для патернів + інтеграційні для REST API) |
| CI | GitHub Actions (pytest на Python 3.10 і 3.12) |
| Документація | Graphviz, Mermaid, matplotlib (UML-діаграми) |

## Швидкий старт

Потрібен **Python 3.10 або новіший** (`python3 --version`). Системний `python3` на macOS зазвичай
версії 3.9 — встановіть новішу з [python.org](https://www.python.org/downloads/) або командою
`brew install python@3.12` і створюйте віртуальне середовище саме нею: `python3.12 -m venv .venv`.

```bash
git clone https://github.com/Maik1234567/medbook.git
cd medbook

python3 -m venv .venv              # або python3.12 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

flask --app run seed               # створює БД instance/medbook.db і заповнює демо-даними
python run.py                      # запускає сервер
```

Відкрийте у браузері **http://127.0.0.1:8000**.

> Порт 8000 обрано навмисно: на macOS порт 5000 зайнятий службою AirPlay Receiver.
> Інший порт: `PORT=8080 python run.py`.

### Демо-акаунти

| Роль | E-mail | Пароль |
|---|---|---|
| Адміністратор | `admin@medbook.ua` | `admin123` |
| Лікар (терапевт) | `o.kovalenko@medbook.ua` | `doctor123` |
| Пацієнт | `patient@medbook.ua` | `patient123` |

Решта лікарів мають пароль `doctor123` (e-mail видно в адмін-панелі), згенеровані пацієнти —
`patient123`. Демо-дані будуються відносно поточної дати (≈150 днів історії та 2 тижні вперед), тому
перед захистом достатньо ще раз виконати `flask --app run seed`.

### Корисні команди

```bash
pytest                                   # запустити тести
flask --app run seed                     # перезаповнити БД демо-даними
flask --app run init-db --reset          # порожня БД
flask --app run create-admin you@mail.ua secret123 --name "Реєстратура"
flask --app run send-reminders           # надіслати нагадування вручну (для cron)
FLASK_DEBUG=1 python run.py              # режим розробки з автоперезапуском
```

### Налаштування

Параметри задаються змінними середовища або файлом `.env` (див. `.env.example`):

| Змінна | За замовчуванням | Призначення |
|---|---|---|
| `MEDBOOK_SECRET_KEY` | dev-ключ | секрет для підпису JWT (у продакшені — обов'язково свій) |
| `MEDBOOK_DATABASE` | `instance/medbook.db` | шлях до файлу SQLite |
| `MEDBOOK_REMINDER_INTERVAL` | `300` | як часто (с) фоновий планувальник перевіряє нагадування; `0` — вимкнути |
| `MEDBOOK_SMTP_HOST`, `_PORT`, `_USER`, `_PASSWORD` | — | реальний SMTP для e-mail; без нього листи зберігаються в `instance/outbox/email/*.eml` |
| `MEDBOOK_DEMO_EMAIL_DOMAINS` | `example.com,medbook.ua` | листи на ці домени (вигадані адреси демо-даних) не йдуть у SMTP, а зберігаються в outbox — щоб не розсилати їх на неіснуючі адреси |

SMS-провайдер у навчальному проєкті емулюється (незалежно від SMTP): запити до нього записуються в `instance/outbox/sms.log`. Для реальних SMS достатньо написати адаптер до API провайдера.

## Архітектура

![Архітектура](docs/diagrams/architecture.png)

Застосунок побудовано за багатошаровою архітектурою:

```
frontend/                  SPA: router, ApiClient, Store, сторінки, SVG-графіки
app/
├── api/                   REST-контролери (Flask Blueprints), DTO (pydantic), JWT, обробка помилок
├── services/
│   ├── booking/           BookingFacade, ланцюжок валідаторів, AppointmentBuilder, політика доступу, слоти
│   ├── reports/           ReportTemplate, стратегії групування, ReportFactory
│   ├── accounts.py        реєстрація, вхід (JWT), профіль
│   ├── admin.py           адміністрування клініки
│   └── reminders.py       нагадування + фоновий планувальник
├── domain/                сутності, стани запису (State), UserFactory, Clock, налаштування
├── events/                EventBus (Observer), доменні події, слухачі
├── notifications/         Notifier, адаптери e-mail/SMS, декоратори, фабричний метод
├── infrastructure/        Database (Singleton), schema.sql, репозиторії
├── container.py           Composition Root — створення й зв'язування об'єктів (DI)
├── seed.py, cli.py        демо-дані, CLI-команди
tests/                     pytest
docs/                      API.md, UML-діаграми, скріншоти
```

## Шаблони проєктування

![Діаграма класів](docs/diagrams/class_overview.png)

| Патерн | Де застосовано | Навіщо |
|---|---|---|
| **Singleton** | `Database`, `EventBus` (метаклас `SingletonMeta`) — `app/infrastructure/database.py`, `app/events/event_bus.py` | одна точка доступу до БД і одна шина подій на процес |
| **Factory Method** | `NotifierCreator` і його підкласи (`create_notifier()`), реєстр `NotifierFactory` — `app/notifications/factory.py` | створення нотифікаторів каналів без залежності від конкретних класів (поряд — прості фабрики `UserFactory`, `ReportFactory`) |
| **Builder** | `AppointmentBuilder` — `app/services/booking/builder.py` | покрокове створення коректного запису на прийом |
| **Adapter** | `EmailNotifierAdapter`, `SmsNotifierAdapter` — `app/notifications/adapters.py` | приведення SMTP-клієнта та API SMS-провайдера до спільного інтерфейсу `Notifier` |
| **Decorator** | `RetryNotifierDecorator`, `LoggingNotifierDecorator`, `PersistingNotifierDecorator` — `app/notifications/decorators.py` | повтори, логування та журналювання доставки без зміни нотифікаторів |
| **Facade** | `BookingFacade` — `app/services/booking/facade.py` | один простий вхід у підсистему бронювання для REST-контролерів |
| **Observer** | `EventBus` + `NotificationListener`, `AuditLogListener` — `app/events/` | бронювання не знає про сповіщення й аудит; нові реакції додаються підпискою |
| **State** | `AppointmentState` і 5 станів — `app/domain/appointment_states.py` | дозволені переходи запису (запланований → підтверджений → завершений / скасований / неявка) |
| **Strategy** | `GroupingStrategy`: за днями / місяцями / лікарями — `app/services/reports/grouping.py` | змінний спосіб групування даних у звітах |
| **Template Method** | `ReportTemplate.generate()`, `BaseRepository` — `app/services/reports/base.py`, `app/infrastructure/repositories/base.py` | спільний алгоритм побудови звіту / вибірки, кроки — у підкласах |
| **Chain of Responsibility** | `BookingValidator` і 8 правил — `app/services/booking/validators.py` | послідовна перевірка правил запису; нове правило — новий клас |

Також застосовано: **Repository**, **Service Layer**, **Dependency Injection / Composition Root**, **DTO**,
**Simple Factory** (`UserFactory`, `ReportFactory`), **Application Factory** (Flask), принципи **SOLID** і **GRASP** (Information Expert, Creator, Controller,
Low Coupling, High Cohesion, Polymorphism, Pure Fabrication, Indirection, Protected Variations).

Детальні діаграми: [docs/diagrams](docs/diagrams/README.md).

## REST API

Повний опис ендпоінтів і форматів — у [docs/API.md](docs/API.md). Коротко:

```
POST /api/v1/auth/register | /auth/login        GET /api/v1/auth/me
GET  /api/v1/specializations | /doctors | /doctors/{id} | /doctors/{id}/slots?date=
GET  /api/v1/me/appointments?scope=upcoming|past  PATCH /api/v1/me/profile  GET /api/v1/me/notifications
POST /api/v1/appointments                        POST /api/v1/appointments/{id}/confirm|cancel|complete|no-show
     /api/v1/admin/...  (лікарі, спеціалізації, пацієнти, записи, сповіщення, аудит, налаштування)
GET  /api/v1/reports/appointments-count|doctor-workload|new-patients?from=&to=&group_by=&format=csv
```

Приклад:

```bash
TOKEN=$(curl -s -X POST localhost:8000/api/v1/auth/login -H 'Content-Type: application/json' \
  -d '{"email":"patient@medbook.ua","password":"patient123"}' | python3 -c 'import sys,json;print(json.load(sys.stdin)["token"])')
curl -s localhost:8000/api/v1/me/appointments?scope=upcoming -H "Authorization: Bearer $TOKEN"
```

## Скріншоти

| | |
|---|---|
| ![](docs/screenshots/03_doctor_booking.png) | ![](docs/screenshots/05_my_appointments.png) |
| ![](docs/screenshots/11_doctor_schedule.png) | ![](docs/screenshots/20_admin_reports.png) |

## Ліцензія

Навчальний проєкт. Код можна використовувати з навчальною метою.
