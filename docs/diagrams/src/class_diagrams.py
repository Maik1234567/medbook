"""Генератор UML-діаграм класів MedBook (Graphviz).

Кольорами позначено GoF-патерни (як у Додатку В методички). Скрипт будує:
  * class_overview.png      — діаграма класів системи в цілому;
  * class_<підсистема>.png  — детальні фрагменти з атрибутами й методами.
Запуск:  python3 class_diagrams.py   (потрібен Graphviz: dot)
"""
from __future__ import annotations

import html
import subprocess
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent

PATTERNS = {
    "singleton": ("Singleton", "#F48FB1"),
    "factory": ("Factory Method", "#BCAAA4"),
    "simplefactory": ("Simple Factory (не GoF)", "#E8DDD8"),
    "builder": ("Builder", "#FFB74D"),
    "adapter": ("Adapter", "#81D4FA"),
    "decorator": ("Decorator", "#B39DDB"),
    "facade": ("Facade", "#EF9A9A"),
    "observer": ("Observer", "#A5D6A7"),
    "state": ("State", "#FFF176"),
    "strategy": ("Strategy", "#80CBC4"),
    "template": ("Template Method", "#DCE775"),
    "cor": ("Chain of Responsibility", "#9FA8DA"),
    "repository": ("Repository (не GoF)", "#CFD8DC"),
}

# id: (назва, патерни, вид, атрибути, методи, пакет)
# вид: "" | "abstract" | "interface"
C: dict[str, tuple] = {}


def cls(cid, name, patterns=(), kind="", attrs=(), methods=(), pkg=""):
    C[cid] = (name, tuple(patterns), kind, tuple(attrs), tuple(methods), pkg)


# ---------------------------------------------------------------- API
cls("Api", "REST-контролери\n(Flask Blueprints)", (), "", ("api: Blueprint /api/v1",),
    ("auth_routes, catalog_routes", "me_routes, appointment_routes", "admin_routes, report_routes",
     "@auth_required(*roles)"), "api")
cls("Container", "Container", (), "", ("booking, auth, admin,", "reports, reminders, ..."),
    ("build_container(config, clock)",), "api")

# ---------------------------------------------------------------- domain
cls("User", "User", (), "abstract",
    ("id: int", "email: str", "full_name: str", "phone: str", "password_hash: str", "is_active: bool",
     "role: Role {static}"), ("can_login(): bool", "has_role(*roles): bool"), "domain")
cls("Patient", "Patient", (), "", ("birth_date: date", "preferred_channel: ChannelPreference"),
    ("notification_channels(): list",), "domain")
cls("Doctor", "Doctor", (), "", ("specialization_id: int", "room: str", "experience_years: int",
                                 "slot_minutes: int", "working_hours: list"),
    ("hours_for(day)", "slot_starts(day): list", "is_valid_slot(dt): bool"), "domain")
cls("Admin", "Admin", (), "", (), (), "domain")
cls("WorkingHours", "WorkingHours", (), "", ("weekday: int", "start: time", "end: time"), (), "domain")
cls("Specialization", "Specialization", (), "", ("id: int", "name: str", "description: str"), (), "domain")
cls("Appointment", "Appointment", ("state",), "",
    ("id: int", "patient_id: int", "doctor_id: int", "starts_at: datetime", "ends_at: datetime",
     "status: AppointmentStatus", "reason: str", "doctor_notes: str"),
    ("state: AppointmentState", "confirm()", "cancel(by: Role)", "complete(notes)", "mark_no_show()",
     "transition_to(status)"), "domain")
cls("UserFactory", "UserFactory", ("simplefactory",), "", ("_registry: dict[Role, type]",),
    ("create(role, **fields): User", "register(role, cls)"), "domain")
cls("ClinicSettings", "ClinicSettings", (), "", ("reminder_hours_before", "booking_horizon_days",
                                                 "max_active_appointments", "cancel_min_hours"), (), "domain")
cls("Clock", "Clock", (), "abstract", (), ("now(): datetime", "today(): date"), "domain")
cls("SystemClock", "SystemClock / FixedClock", (), "", (), ("now(): datetime",), "domain")

# ---------------------------------------------------------------- state
cls("AppointmentState", "AppointmentState", ("state",), "abstract", ("status", "actions: frozenset"),
    ("confirm(a)", "cancel(a, by)", "complete(a, notes)", "mark_no_show(a)", "can(action): bool"), "state")
cls("ActiveState", "_ActiveState", ("state",), "abstract", (), ("cancel(a, by)", "complete(a, notes)",
                                                                 "mark_no_show(a)"), "state")
cls("ScheduledState", "ScheduledState", ("state",), "", (), ("confirm(a)",), "state")
cls("ConfirmedState", "ConfirmedState", ("state",), "", (), (), "state")
cls("CompletedState", "CompletedState", ("state",), "", (), (), "state")
cls("CancelledState", "CancelledState", ("state",), "", (), (), "state")
cls("NoShowState", "NoShowState", ("state",), "", (), (), "state")

# ---------------------------------------------------------------- booking
cls("BookingFacade", "BookingFacade", ("facade",), "", ("_chain: BookingValidator", "_bus: EventBus",
                                                         "_policy, _slots, _clock"),
    ("available_slots(doctor_id, day)", "book(actor, doctor_id, starts_at, reason)", "confirm(actor, id)",
     "cancel(actor, id)", "complete(actor, id, notes)", "mark_no_show(actor, id)"), "booking")
cls("AppointmentBuilder", "AppointmentBuilder", ("builder",), "", ("_patient_id", "_doctor_id", "_starts_at",
                                                                   "_duration", "_reason"),
    ("for_patient(id): Builder", "with_doctor(doctor): Builder", "starting_at(dt): Builder",
     "with_reason(text): Builder", "with_status(status): Builder", "build(): Appointment"), "booking")
cls("BookingValidator", "BookingValidator", ("cor",), "abstract", ("_next: BookingValidator", "rule: str"),
    ("set_next(v): BookingValidator", "validate(ctx)", "check(ctx) {abstract}", "reject(message)"), "booking")
VALIDATORS = ["PatientActiveValidator", "DoctorAvailableValidator", "NotInPastValidator",
              "BookingHorizonValidator", "WorkingHoursValidator", "SlotFreeValidator",
              "PatientOverlapValidator", "PatientLimitValidator"]
for v in VALIDATORS:
    cls(v, v, ("cor",), "", (), ("check(ctx)",), "booking")
cls("BookingContext", "BookingContext", (), "", ("patient: Patient", "doctor: Doctor", "starts_at: datetime",
                                                 "now: datetime", "settings: ClinicSettings"), ("ends_at",),
    "booking")
cls("AppointmentPolicy", "AppointmentPolicy", (), "", (), ("can_view(appt, user)", "allowed_actions(...)",
                                                           "ensure(action, appt, user, ...)"), "booking")
cls("SlotService", "SlotService", (), "", (), ("slots_for(doctor, day, now, horizon)",), "booking")

# ---------------------------------------------------------------- events
cls("EventBus", "EventBus", ("singleton", "observer"), "", ("_subscribers: dict[type, list]",),
    ("subscribe(event_type, handler)", "unsubscribe(event_type, handler)", "publish(event)"), "events")
cls("EventSubscriber", "EventSubscriber", ("observer",), "interface", (), ("handle(event)",), "events")
cls("NotificationListener", "NotificationListener", ("observer",), "", ("_users", "_factory: NotifierFactory"),
    ("handle(event)", "_notify_patient(event)", "_notify_doctor(event)"), "events")
cls("AuditLogListener", "AuditLogListener", ("observer",), "", ("_audit: AuditLogRepository",),
    ("handle(event)",), "events")
cls("DomainEvent", "DomainEvent", (), "abstract", ("occurred_at: datetime",), ("event_name(): str",
                                                                                "payload(): dict"), "events")
cls("AppointmentEvent", "AppointmentEvent", (), "", ("appointment: AppointmentView", "actor: str"),
    ("payload(): dict",), "events")
cls("AppointmentEvents", "AppointmentBooked | Confirmed |\nCancelled | Completed |\nNoShow | ReminderDue",
    (), "", (), (), "events")
cls("PatientRegistered", "PatientRegistered", (), "", ("patient: Patient",), (), "events")

# ---------------------------------------------------------------- notifications
cls("Notifier", "Notifier", ("adapter", "decorator"), "interface", ("channel: NotificationChannel",),
    ("send(message): DeliveryResult",), "notifications")
cls("EmailNotifierAdapter", "EmailNotifierAdapter", ("adapter",), "", ("_client: EmailClient",),
    ("send(message)",), "notifications")
cls("SmsNotifierAdapter", "SmsNotifierAdapter", ("adapter",), "", ("_gateway: SmsGatewayClient",),
    ("send(message)", "normalize_phone(phone)"), "notifications")
cls("InAppNotifier", "InAppNotifier", (), "", (), ("send(message)",), "notifications")
cls("EmailClient", "EmailClient", ("adapter",), "interface", (), ("sendmail(from, to, msg)",), "notifications")
cls("OutboxEmailClient", "OutboxEmailClient /\nSmtpEmailClient", ("adapter",), "", (),
    ("sendmail(from, to, msg)",), "notifications")
cls("SmsGatewayClient", "SmsGatewayClient", ("adapter",), "", (), ("post_message(payload): dict",),
    "notifications")
cls("NotifierDecorator", "NotifierDecorator", ("decorator",), "", ("_wrapped: Notifier",), ("send(message)",),
    "notifications")
cls("RetryNotifierDecorator", "RetryNotifierDecorator", ("decorator",), "", ("attempts: int",),
    ("send(message)",), "notifications")
cls("LoggingNotifierDecorator", "LoggingNotifierDecorator", ("decorator",), "", (), ("send(message)",),
    "notifications")
cls("PersistingNotifierDecorator", "PersistingNotifierDecorator", ("decorator",), "",
    ("_repo: NotificationRepository",), ("send(message)",), "notifications")
cls("NotifierCreator", "NotifierCreator", ("factory",), "abstract", (),
    ("create_notifier(): Notifier {abstract}", "build(): Notifier"), "notifications")
cls("EmailNotifierCreator", "EmailNotifierCreator", ("factory",), "", (), ("create_notifier()",),
    "notifications")
cls("SmsNotifierCreator", "SmsNotifierCreator", ("factory",), "", (), ("create_notifier()",), "notifications")
cls("InAppNotifierCreator", "InAppNotifierCreator", ("factory",), "", (), ("create_notifier()",),
    "notifications")
cls("NotifierFactory", "NotifierFactory", ("factory",), "", ("_creators: dict", "_cache: dict"),
    ("register(channel, creator)", "get(channel): Notifier"), "notifications")

# ---------------------------------------------------------------- reports
cls("ReportFactory", "ReportFactory", ("simplefactory",), "", ("_builders: dict",),
    ("create(slug): ReportTemplate", "available(): list"), "reports")
cls("ReportTemplate", "ReportTemplate", ("template",), "abstract", ("slug: str", "title: str"),
    ("generate(params): ReportResult", "validate(params)", "fetch(params) {abstract}",
     "aggregate(raw, params) {abstract}", "columns(params) {abstract}", "chart(rows, params) {abstract}",
     "summary(rows, raw, params)"), "reports")
cls("AppointmentsCountReport", "AppointmentsCountReport", ("template",), "", (),
    ("fetch()", "aggregate()", "columns()", "chart()"), "reports")
cls("DoctorWorkloadReport", "DoctorWorkloadReport", ("template",), "", (),
    ("fetch()", "aggregate()", "columns()", "chart()"), "reports")
cls("NewPatientsReport", "NewPatientsReport", ("template",), "", (),
    ("fetch()", "aggregate()", "columns()", "chart()"), "reports")
cls("GroupingStrategy", "GroupingStrategy", ("strategy",), "abstract", ("slug", "column_title"),
    ("key_for(moment, item): str", "buckets(start, end): list", "label(key): str"), "reports")
cls("GroupByDay", "GroupByDay", ("strategy",), "", (), ("key_for()", "buckets()"), "reports")
cls("GroupByMonth", "GroupByMonth", ("strategy",), "", (), ("key_for()", "buckets()"), "reports")
cls("GroupByDoctor", "GroupByDoctor", ("strategy",), "", (), ("key_for()",), "reports")
cls("ReportResult", "ReportResult", (), "", ("columns, rows", "chart, summary"), ("to_dict()", "to_csv()"),
    "reports")

# ---------------------------------------------------------------- infrastructure
cls("SingletonMeta", "SingletonMeta", ("singleton",), "", ("_instances: dict", "_lock: Lock"),
    ("__call__(*args)", "reset_instance()"), "infra")
cls("Database", "Database", ("singleton",), "", ("_path: str", "_local: threading.local"),
    ("configure(path)", "connection(): Connection", "transaction()", "query_all(sql, params)",
     "init_schema()"), "infra")
cls("BaseRepository", "BaseRepository<T>", ("template", "repository"), "abstract", ("db: Database",),
    ("_fetch_one(sql, params): T", "_fetch_all(sql, params): list[T]", "_to_entity(row): T {abstract}"),
    "infra")
cls("UserRepository", "UserRepository", ("repository",), "", (), ("get(id)", "get_by_email(email)",
                                                                  "add(user)", "update(user)"), "infra")
cls("DoctorRepository", "DoctorRepository", ("repository",), "", (), ("list_doctors(spec_id, q)",
                                                                      "set_working_hours(id, hours)"), "infra")
cls("PatientRepository", "PatientRepository", ("repository",), "", (), ("list_patients(q)",
                                                                        "registrations_between(a, b)"), "infra")
cls("AppointmentRepository", "AppointmentRepository", ("repository",), "", (),
    ("add(appt)", "save_state(appt)", "find(filter)", "is_doctor_slot_taken(...)", "due_for_reminder(...)"),
    "infra")
cls("SpecializationRepository", "SpecializationRepository", ("repository",), "", (), ("list()", "add()",
                                                                                      "update()", "delete()"),
    "infra")
cls("NotificationRepository", "NotificationRepository", ("repository",), "", (), ("add(n)", "for_user(id)"),
    "infra")
cls("AuditLogRepository", "AuditLogRepository", ("repository",), "", (), ("add(event, payload, at)",), "infra")
cls("SettingsRepository", "SettingsRepository", ("repository",), "", (), ("load()", "save(settings)"), "infra")

# ---------------------------------------------------------------- services
cls("AuthService", "AuthService", (), "", (), ("register_patient(...)", "login(email, password)",
                                               "user_from_token(token)"), "services")
cls("TokenService", "TokenService", (), "", (), ("issue(user): str", "decode(token): int"), "services")
cls("PasswordHasher", "PasswordHasher", (), "", (), ("hash(pw)", "verify(hash, pw)"), "services")
cls("ProfileService", "ProfileService", (), "", (), ("update(user, data)",), "services")
cls("ClinicAdminService", "ClinicAdminService", (), "", (), ("create_doctor(data)", "set_working_hours(...)",
                                                             "update_settings(data)", "stats()"), "services")
cls("ReminderService", "ReminderService", (), "", (), ("send_due_reminders(): int",), "services")
cls("ReminderScheduler", "ReminderScheduler", (), "", ("interval: int",), ("start()", "stop()"), "services")

# ------------------------------------------------------------------ зв'язки
# тип: inherit | realize | compose | aggregate | assoc | depend
R: list[tuple] = []


def rel(a, b, kind, label="", **attrs):
    R.append((a, b, kind, label, attrs))


for x in ("Patient", "Doctor", "Admin"):
    rel(x, "User", "inherit")
rel("Doctor", "WorkingHours", "compose", "0..7")
rel("Doctor", "Specialization", "assoc", "1")
rel("Appointment", "Patient", "assoc", "patient")
rel("Appointment", "Doctor", "assoc", "doctor")
rel("Appointment", "AppointmentState", "assoc", "state")
rel("UserFactory", "User", "depend", "«create»")
rel("SystemClock", "Clock", "realize")
rel("ActiveState", "AppointmentState", "inherit")
for s in ("ScheduledState", "ConfirmedState"):
    rel(s, "ActiveState", "inherit")
for s in ("CompletedState", "CancelledState", "NoShowState"):
    rel(s, "AppointmentState", "inherit")

rel("Api", "Container", "assoc")
rel("Api", "BookingFacade", "depend")
rel("Api", "AuthService", "depend")
rel("Api", "ClinicAdminService", "depend")
rel("Api", "ReportFactory", "depend")
rel("Container", "BookingFacade", "compose")
rel("Container", "NotifierFactory", "compose")
rel("Container", "ReminderService", "compose")

rel("BookingFacade", "BookingValidator", "assoc", "chain")
rel("BookingFacade", "AppointmentBuilder", "depend", "«use»")
rel("BookingFacade", "AppointmentPolicy", "assoc")
rel("BookingFacade", "SlotService", "assoc")
rel("BookingFacade", "EventBus", "assoc", "publish")
rel("BookingFacade", "AppointmentRepository", "assoc")
rel("BookingFacade", "Clock", "assoc")
rel("BookingValidator", "BookingValidator", "assoc", "_next")
for v in VALIDATORS:
    rel(v, "BookingValidator", "inherit")
rel("BookingValidator", "BookingContext", "depend")
rel("AppointmentBuilder", "Appointment", "depend", "«create»")
rel("AppointmentPolicy", "Appointment", "depend")
rel("SlotService", "Doctor", "depend")

rel("EventBus", "EventSubscriber", "aggregate", "*")
rel("EventBus", "SingletonMeta", "depend", "«metaclass»")
rel("NotificationListener", "EventSubscriber", "realize")
rel("AuditLogListener", "EventSubscriber", "realize")
rel("EventBus", "DomainEvent", "depend")
rel("AppointmentEvent", "DomainEvent", "inherit")
rel("PatientRegistered", "DomainEvent", "inherit")
rel("AppointmentEvents", "AppointmentEvent", "inherit")
rel("NotificationListener", "NotifierFactory", "assoc")
rel("AuditLogListener", "AuditLogRepository", "assoc")

rel("EmailNotifierAdapter", "Notifier", "realize")
rel("SmsNotifierAdapter", "Notifier", "realize")
rel("InAppNotifier", "Notifier", "realize")
rel("EmailNotifierAdapter", "EmailClient", "assoc", "adaptee")
rel("OutboxEmailClient", "EmailClient", "realize")
rel("SmsNotifierAdapter", "SmsGatewayClient", "assoc", "adaptee")
rel("NotifierDecorator", "Notifier", "realize")
rel("NotifierDecorator", "Notifier", "aggregate", "wrapped", constraint="false")
for d in ("RetryNotifierDecorator", "LoggingNotifierDecorator", "PersistingNotifierDecorator"):
    rel(d, "NotifierDecorator", "inherit")
rel("PersistingNotifierDecorator", "NotificationRepository", "assoc")
for cr in ("EmailNotifierCreator", "SmsNotifierCreator", "InAppNotifierCreator"):
    rel(cr, "NotifierCreator", "inherit")
rel("NotifierCreator", "Notifier", "depend", "«create»")
rel("NotifierFactory", "NotifierCreator", "aggregate", "*")

rel("ReportFactory", "ReportTemplate", "depend", "«create»")
for r_ in ("AppointmentsCountReport", "DoctorWorkloadReport", "NewPatientsReport"):
    rel(r_, "ReportTemplate", "inherit")
rel("ReportTemplate", "ReportResult", "depend", "«create»")
rel("AppointmentsCountReport", "GroupingStrategy", "assoc", "strategy")
rel("NewPatientsReport", "GroupingStrategy", "assoc", "strategy")
for g in ("GroupByDay", "GroupByMonth", "GroupByDoctor"):
    rel(g, "GroupingStrategy", "inherit")
rel("AppointmentsCountReport", "AppointmentRepository", "assoc")
rel("DoctorWorkloadReport", "DoctorRepository", "assoc")
rel("NewPatientsReport", "PatientRepository", "assoc")

rel("Database", "SingletonMeta", "depend", "«metaclass»")
rel("BaseRepository", "Database", "assoc", "db")
rel("SettingsRepository", "Database", "assoc")
for r_ in ("UserRepository", "AppointmentRepository", "SpecializationRepository", "NotificationRepository",
           "AuditLogRepository"):
    rel(r_, "BaseRepository", "inherit")
rel("DoctorRepository", "UserRepository", "inherit")
rel("PatientRepository", "UserRepository", "inherit")
rel("UserRepository", "UserFactory", "depend", "«use»")

rel("AuthService", "UserRepository", "assoc")
rel("AuthService", "PasswordHasher", "assoc")
rel("AuthService", "TokenService", "assoc")
rel("AuthService", "EventBus", "assoc", "publish")
rel("ProfileService", "UserRepository", "assoc")
rel("ClinicAdminService", "DoctorRepository", "assoc")
rel("ClinicAdminService", "SettingsRepository", "assoc")
rel("ReminderService", "AppointmentRepository", "assoc")
rel("ReminderService", "EventBus", "assoc", "publish")
rel("ReminderScheduler", "ReminderService", "assoc")

PACKAGES = {
    "api": "Шар представлення (REST API)",
    "booking": "services.booking — запис на прийом",
    "services": "services — облікові записи, адміністрування, нагадування",
    "reports": "services.reports — звіти",
    "events": "events — доменні події",
    "notifications": "notifications — доставка сповіщень",
    "domain": "domain — доменна модель",
    "state": "domain.appointment_states — стани запису",
    "infra": "infrastructure — доступ до даних",
}


# ---------------------------------------------------------------- рендеринг
def esc(text: str) -> str:
    return html.escape(text).replace("\n", "<BR/>")


def header_color(patterns) -> str:
    colors = [PATTERNS[p][1] for p in patterns if p in PATTERNS]
    if not colors:
        return "#FFFFFF"
    return colors[0] if len(colors) == 1 else f"{colors[0]}:{colors[1]}"


def label(cid: str, detailed: bool) -> str:
    name, patterns, kind, attrs, methods, _ = C[cid]
    stereo = []
    if kind == "interface":
        stereo.append("interface")
    stereo += [PATTERNS[p][0].split(" (")[0] for p in patterns]
    name_html = esc(name)
    name_html = f"<I>{name_html}</I>" if kind in ("abstract", "interface") else name_html
    color = header_color(patterns)
    grad = ' GRADIENTANGLE="0"' if ":" in color else ""
    head = (f'<TR><TD BGCOLOR="{color}"{grad} CELLPADDING="4">'
            + (f'<FONT POINT-SIZE="8">«{esc(", ".join(stereo))}»</FONT><BR/>' if stereo else "")
            + f"<B>{name_html}</B></TD></TR>")
    rows = [head]
    if detailed:
        a = "<BR ALIGN=\"LEFT\"/>".join(esc(x) for x in attrs) + '<BR ALIGN="LEFT"/>' if attrs else " "
        m = "<BR ALIGN=\"LEFT\"/>".join(esc("+ " + x) for x in methods) + '<BR ALIGN="LEFT"/>' if methods else " "
        rows.append(f'<TR><TD ALIGN="LEFT" BALIGN="LEFT"><FONT POINT-SIZE="9">{a}</FONT></TD></TR>')
        rows.append(f'<TR><TD ALIGN="LEFT" BALIGN="LEFT"><FONT POINT-SIZE="9">{m}</FONT></TD></TR>')
    return ('<<TABLE BORDER="1" CELLBORDER="1" CELLSPACING="0" COLOR="#37474F" BGCOLOR="white">'
            + "".join(rows) + "</TABLE>>")


EDGE_STYLE = {
    "inherit": 'arrowhead=onormal, arrowsize=1.1',
    "realize": 'arrowhead=onormal, arrowsize=1.1, style=dashed',
    "compose": 'dir=back, arrowtail=diamond, arrowsize=1.0',
    "aggregate": 'dir=back, arrowtail=odiamond, arrowsize=1.0',
    "assoc": 'arrowhead=vee, arrowsize=0.7',
    "depend": 'arrowhead=vee, arrowsize=0.7, style=dashed',
}


def legend(used: set[str]) -> str:
    rows = "".join(
        f'<TR><TD BGCOLOR="{PATTERNS[p][1]}" WIDTH="22"> </TD><TD ALIGN="LEFT">{esc(PATTERNS[p][0])}</TD></TR>'
        for p in PATTERNS if p in used)
    return ('legend [shape=plaintext, label=<<TABLE BORDER="1" CELLBORDER="0" CELLSPACING="3" COLOR="#37474F">'
            '<TR><TD COLSPAN="2"><B>Позначення патернів</B></TD></TR>' + rows + "</TABLE>>];")


def render(name: str, ids: list[str], detailed: bool, rankdir: str = "BT", extra: str = "",
           ranksep: float = 0.55, nodesep: float = 0.3, clusters: bool = True,
           rows: list[list[str]] | None = None) -> Path:
    ids_set = set(ids)
    lines = [f"digraph {name} {{",
             f'  graph [rankdir={rankdir}, fontname="DejaVu Sans", fontsize=13, splines=true, '
             f'nodesep={nodesep}, ranksep={ranksep}, newrank=true, compound=true, pad=0.25, dpi=200];',
             '  node [shape=plaintext, fontname="DejaVu Sans Condensed", fontsize=10.5];',
             '  edge [fontname="DejaVu Sans Condensed", fontsize=8.5, color="#455A64", fontcolor="#37474F"];']
    by_pkg: dict[str, list[str]] = {}
    for cid in ids:
        by_pkg.setdefault(C[cid][5], []).append(cid)
    for pkg, members in by_pkg.items():
        if clusters:
            lines.append(f'  subgraph cluster_{pkg} {{ label=<<B>{esc(PACKAGES[pkg])}</B>>; style="rounded,dashed"; '
                         f'color="#90A4AE"; fontsize=12; margin=12;')
        for cid in members:
            lines.append(f"    {cid} [label={label(cid, detailed)}];")
        if clusters:
            lines.append("  }")
    for a, b, kind, lbl, attrs in R:
        if a in ids_set and b in ids_set:
            extra_attrs = "".join(f", {k}={v}" for k, v in attrs.items())
            l = f', label="{lbl}"' if lbl else ""
            lines.append(f"  {a} -> {b} [{EDGE_STYLE[kind]}{l}{extra_attrs}];")
    if rows:
        # невидимі «розділювачі» між рядками пакетів: усі вузли нижнього рядка — нижче за всі вузли верхнього
        for i in range(len(rows) - 1):
            upper = [c for c in ids if C[c][5] in rows[i]]
            lower = [c for c in ids if C[c][5] in rows[i + 1]]
            sep = f"row_sep_{i}"
            lines.append(f'  {sep} [shape=point, style=invis, width=0, height=0];')
            for c in lower:
                lines.append(f"  {c} -> {sep} [style=invis, weight=0];")
            for c in upper:
                lines.append(f"  {sep} -> {c} [style=invis, weight=0];")
    used = {p for cid in ids for p in C[cid][1]}
    lines.append("  " + legend(used))
    lines.append(extra)
    lines.append("}")
    src = OUT / "src" / f"{name}.dot"
    src.write_text("\n".join(lines), encoding="utf-8")
    png = OUT / f"{name}.png"
    subprocess.run(["dot", "-Tpng", str(src), "-o", str(png)], check=True)
    subprocess.run(["dot", "-Tsvg", str(src), "-o", str(OUT / f"{name}.svg")], check=True)
    return png


import json
import re


def _shift_points(value: str, dx: float, dy: float) -> str:
    def shift(m):
        return f"{float(m.group(1)) + dx:.2f},{float(m.group(2)) + dy:.2f}"
    return re.sub(r"(-?\d+(?:\.\d+)?),(-?\d+(?:\.\d+)?)", shift, value)


def _layout_package(pkg: str, ids: list[str], detailed: bool, ranksep: float, nodesep: float) -> dict:
    """Розкладає один пакет утилітою dot і повертає координати вузлів/ребер."""
    ids_set = set(ids)
    lines = ["digraph P {",
             f'  graph [rankdir=BT, fontname="DejaVu Sans", fontsize=13, nodesep={nodesep}, ranksep={ranksep}];',
             '  node [shape=plaintext, fontname="DejaVu Sans Condensed", fontsize=10.5];',
             '  edge [fontname="DejaVu Sans Condensed", fontsize=8.5];',
             f'  subgraph cluster_{pkg} {{ label=<<B>{esc(PACKAGES[pkg])}</B>>; margin=14;']
    for cid in ids:
        lines.append(f"    {cid} [label={label(cid, detailed)}];")
    lines.append("  }")
    intra = []
    for i, (a, b, kind, lbl, attrs) in enumerate(R):
        if a in ids_set and b in ids_set:
            extra_attrs = "".join(f", {k}={v}" for k, v in attrs.items())
            l = f', label="{lbl}"' if lbl else ""
            lines.append(f"  {a} -> {b} [{EDGE_STYLE[kind]}{l}{extra_attrs}, id=\"r{i}\"];")
            intra.append(i)
    lines.append("}")
    src = "\n".join(lines)
    if detailed and len(ids) > 10:  # «розгладжуємо» широкі ряди підкласів у два рівні
        src = subprocess.run(["unflatten", "-l", "2"], input=src, capture_output=True, text=True, check=True).stdout
    out = subprocess.run(["dot", "-Tjson"], input=src, capture_output=True, text=True, check=True)
    data = json.loads(out.stdout)
    nodes = {o["name"]: o for o in data.get("objects", []) if "pos" in o and not o["name"].startswith("cluster")}
    cluster = next(o for o in data["objects"] if o["name"] == f"cluster_{pkg}")
    edges = {}
    for e in data.get("edges", []):
        if "id" in e:
            edges[int(e["id"][1:])] = e
    x1, y1, x2, y2 = (float(v) for v in cluster["bb"].split(","))
    return {"nodes": nodes, "edges": edges, "bb": (x1, y1, x2, y2), "lp": cluster.get("lp"), "intra": intra}


def render_grid(name: str, ids: list[str], rows: list[list[str]], detailed: bool, ranksep: float = 0.45,
                nodesep: float = 0.2, hgap: float = 40, vgap: float = 45, legend_after: str | None = None) -> Path:
    """Кожен пакет розкладається окремо (dot), потім пакети розміщуються сіткою,
    а міжпакетні зв'язки трасуються neato -n2 (splines)."""
    layouts = {}
    for row in rows:
        for pkg in row:
            members = [c for c in ids if C[c][5] == pkg]
            layouts[pkg] = _layout_package(pkg, members, detailed, ranksep, nodesep)
    size = {p: (l["bb"][2] - l["bb"][0], l["bb"][3] - l["bb"][1]) for p, l in layouts.items()}
    row_w = [sum(size[p][0] for p in row) + hgap * (len(row) - 1) for row in rows]
    total_w = max(row_w)
    offsets = {}
    y_top = 0.0
    for row, w in zip(rows, row_w):
        h = max(size[p][1] for p in row)
        # рівномірно розподіляємо пакети по ширині
        gap = (total_w - sum(size[p][0] for p in row)) / (len(row) - 1) if len(row) > 1 else 0
        x = 0.0 if len(row) > 1 else (total_w - w) / 2
        for p in row:
            bb = layouts[p]["bb"]
            offsets[p] = (x - bb[0], y_top - h + (h - size[p][1]) - bb[1])  # вирівнювання по верху рядка
            x += size[p][0] + gap
        y_top -= h + vgap

    ids_set = set(ids)
    used = {p for cid in ids for p in C[cid][1]}
    lines = [f"digraph {name} {{",
             '  graph [fontname="DejaVu Sans", fontsize=13, splines=true, pad=0.3, dpi=200, outputorder=edgesfirst];',
             '  node [shape=plaintext, fontname="DejaVu Sans Condensed", fontsize=10.5];',
             '  edge [fontname="DejaVu Sans Condensed", fontsize=8.5, color="#455A64", fontcolor="#37474F"];']
    for p, lay in layouts.items():
        dx, dy = offsets[p]
        x1, y1, x2, y2 = lay["bb"]
        lp = f' lp="{_shift_points(lay["lp"], dx, dy)}";' if lay["lp"] else ""
        lines.append(f'  subgraph cluster_{p} {{ bb="{x1 + dx:.2f},{y1 + dy:.2f},{x2 + dx:.2f},{y2 + dy:.2f}";{lp} '
                     f'label=<<B>{esc(PACKAGES[p])}</B>>; style="rounded,dashed"; color="#90A4AE"; fontsize=12;')
        for cid, node in lay["nodes"].items():
            lines.append(f'    {cid} [label={label(cid, detailed)}, pos="{_shift_points(node["pos"], dx, dy)}"];')
        lines.append("  }")
        for i in lay["intra"]:
            a, b, kind, lbl, attrs = R[i]
            e = lay["edges"].get(i)
            extra = ""
            if e is not None:
                extra = f', pos="{_shift_points(e["pos"], dx, dy)}"'
                if lbl and "lp" in e:
                    extra += f', lp="{_shift_points(e["lp"], dx, dy)}"'
            l = f', label="{lbl}"' if lbl else ""
            lines.append(f"  {a} -> {b} [{EDGE_STYLE[kind]}{l}{extra}];")
    pkg_of = {cid: C[cid][5] for cid in ids}
    for a, b, kind, lbl, attrs in R:
        if a in ids_set and b in ids_set and pkg_of[a] != pkg_of[b]:
            l = f', label="{lbl}"' if lbl else ""
            lines.append(f"  {a} -> {b} [{EDGE_STYLE[kind]}{l}];")
    # легенда — праворуч від вказаного пакета
    if legend_after:
        dx, dy = offsets[legend_after]
        bb = layouts[legend_after]["bb"]
        lx, ly = bb[2] + dx + 260, bb[3] + dy - 190
    else:
        lx, ly = total_w - 120, y_top + vgap + 160
    lines.append("  " + legend(used).replace("legend [", f'legend [pos="{lx:.1f},{ly:.1f}", '))
    lines.append("}")
    src = OUT / "src" / f"{name}.dot"
    src.write_text("\n".join(lines), encoding="utf-8")
    png = OUT / f"{name}.png"
    subprocess.run(["neato", "-n2", "-Tpng", str(src), "-o", str(png)], check=True)
    subprocess.run(["neato", "-n2", "-Tsvg", str(src), "-o", str(OUT / f"{name}.svg")], check=True)
    return png


# вузол-узагальнення для оглядової діаграми: 8 валідаторів в одному прямокутнику
cls("Validators", "PatientActiveValidator, DoctorAvailableValidator,\nNotInPastValidator, BookingHorizonValidator,\n"
    "WorkingHoursValidator, SlotFreeValidator,\nPatientOverlapValidator, PatientLimitValidator", ("cor",), "", (),
    (), "booking")
rel("Validators", "BookingValidator", "inherit", "8 класів")

# Розміщення пакетів рядками (невидимі ребра задають порядок рангів)
OVERVIEW_ROWS = """
  Appointment -> EventBus [style=invis, minlen=2];
  Appointment -> BookingFacade [style=invis];
  Validators -> Notifier [style=invis, minlen=2];
  AppointmentBuilder -> ReportTemplate [style=invis, minlen=2];
  GroupByDay -> BaseRepository [style=invis, minlen=2];
  RetryNotifierDecorator -> Database [style=invis, minlen=2];
  LoggingNotifierDecorator -> AuthService [style=invis, minlen=2];
  UserRepository -> Container [style=invis, minlen=2];
"""

if __name__ == "__main__":
    import sys
    overview = [c for c in C if c not in VALIDATORS]
    render_grid("class_overview", overview, detailed=False, hgap=70, vgap=55,
                rows=[["state", "domain", "events"], ["booking", "notifications"],
                      ["reports", "services", "api"], ["infra"]], legend_after="infra")

    detailed_ids = [c for c in C if c != "Validators"]
    pick = lambda pkgs: [c for c in detailed_ids if C[c][5] in pkgs]
    render_grid("class_domain", pick({"domain", "state"}), detailed=True, rows=[["domain"], ["state"]],
                legend_after="state")
    render_grid("class_booking", pick({"booking"}), detailed=True, rows=[["booking"]], legend_after="booking")
    render_grid("class_events_notifications", pick({"events", "notifications"}), detailed=True,
                rows=[["events"], ["notifications"]], legend_after="events")
    render_grid("class_reports", pick({"reports"}), detailed=True, rows=[["reports"]], legend_after="reports")
    render_grid("class_infrastructure", pick({"infra"}), detailed=True, rows=[["infra"]], legend_after="infra")
    render_grid("class_services", pick({"services", "api"}), detailed=True, rows=[["api", "services"]],
                legend_after="services")
