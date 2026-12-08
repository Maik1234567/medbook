"""Схема багатошарової архітектури MedBook."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

plt.rcParams["font.family"] = "DejaVu Sans"
W, H = 17, 11.2
fig = plt.figure(figsize=(W * 0.62, H * 0.62), dpi=220)
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis("off")
FS = 6.6

def band(x, y, w, h, title, fc, ec):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.15", fc=fc, ec=ec, lw=1.0))
    ax.text(x + 0.15, y + h - 0.12, title, fontsize=FS + 0.8, fontweight="bold", va="top", color="#263238")

def box(x, y, w, h, text, fc="#ffffff", ec="#2c6e8f", bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=fc, ec=ec, lw=0.8, zorder=3))
    ax.text(x + w / 2, y + h / 2, text, fontsize=FS, ha="center", va="center", zorder=4, linespacing=1.2,
            fontweight="bold" if bold else "normal")

def arrow(p1, p2, text="", style="-|>", ls="-", color="#37474F", offset=(0.08, 0)):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle=style + ",head_length=4,head_width=2.5", color=color, lw=0.9,
                                 linestyle=ls, zorder=5, mutation_scale=1.2))
    if text:
        ax.text((p1[0] + p2[0]) / 2 + offset[0], (p1[1] + p2[1]) / 2 + offset[1], text, fontsize=FS - 0.6,
                color="#37474F", va="center", zorder=6, bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none"))

C_FACADE, C_COR, C_BUILDER, C_STATE = "#EF9A9A", "#9FA8DA", "#FFB74D", "#FFF176"
C_TM, C_FACT, C_SING, C_OBS, C_DEC, C_AD, C_REPO = "#DCE775", "#BCAAA4", "#F48FB1", "#A5D6A7", "#B39DDB", "#81D4FA", "#CFD8DC"

# 1. Клієнт
band(1.6, 9.35, 10.6, 1.65, "Клієнт — браузер (SPA: HTML5, CSS3, JavaScript ES-модулі, без збирання)", "#E3F2FD", "#90CAF9")
for i, t in enumerate(["Router\n(hash-маршрути,\nперевірка ролей)", "Сторінки\nпацієнт / лікар /\nадміністратор",
                       "Store\n(сесія, «Observer»)", "ApiClient\n(fetch + JWT,\nApiError)", "SVG-графіки\nзвітів"]):
    box(1.8 + i * 2.07, 9.5, 1.9, 1.08, t)

# 2. REST API
band(1.6, 7.3, 10.6, 1.5, "Шар представлення — REST API (Flask Blueprints, /api/v1, JSON)", "#FFF3E0", "#FFCC80")
for i, t in enumerate(["auth", "catalog", "me", "appointments", "admin", "reports"]):
    box(1.8 + i * 1.12, 7.48, 1.02, 0.7, t + "\n_routes")
box(8.6, 7.48, 1.65, 0.7, "@auth_required\n(JWT, ролі)", fc="#FFE0B2")
box(10.35, 7.48, 1.7, 0.7, "pydantic DTO +\nобробник помилок", fc="#FFE0B2")
arrow((7.0, 9.35), (7.0, 8.81), "HTTP + JSON, Authorization: Bearer <JWT>", style="<|-|>", offset=(0.12, 0))

# 3. Прикладний шар
band(1.6, 4.55, 10.6, 2.3, "Прикладний шар — сервіси (сценарії використання)", "#E8F5E9", "#A5D6A7")
box(1.8, 5.55, 2.3, 0.85, "BookingFacade\n«Facade»", fc=C_FACADE, bold=True)
box(1.8, 4.7, 2.3, 0.72, "BookingValidator ×8\n«Chain of Responsibility»", fc=C_COR)
box(4.25, 5.55, 2.0, 0.85, "AppointmentBuilder\n«Builder»", fc=C_BUILDER)
box(4.25, 4.7, 2.0, 0.72, "AppointmentPolicy\nSlotService")
box(6.4, 5.55, 1.85, 0.85, "AuthService\nProfileService\n(JWT, pbkdf2)")
box(6.4, 4.7, 1.85, 0.72, "ClinicAdminService")
box(8.4, 5.55, 1.75, 0.85, "ReminderService\n+ Scheduler")
box(10.3, 5.55, 1.75, 0.85, "ReportFactory\n«Simple Factory»", fc="#E8DDD8")
box(8.4, 4.7, 3.65, 0.72, "ReportTemplate «Template Method»\n+ GroupingStrategy «Strategy»", fc=C_TM)
arrow((6.0, 7.48), (6.0, 6.86))

# 4. Доменний шар
band(1.6, 2.65, 10.6, 1.55, "Доменний шар (чисті Python-класи, без залежності від Flask і БД)", "#FFFDE7", "#FFF59D")
box(1.8, 2.8, 3.6, 0.95, "Сутності: User ← Patient / Doctor / Admin,\nSpecialization, WorkingHours,\nAppointment, ClinicSettings")
box(5.55, 2.8, 2.1, 0.95, "AppointmentState\n«State» (5 станів)", fc=C_STATE)
box(7.8, 2.8, 1.7, 0.95, "UserFactory\n«Simple Factory»", fc="#E8DDD8")
box(9.65, 2.8, 2.4, 0.95, "Clock (System / Fixed),\nдоменні винятки")
arrow((5.0, 4.55), (5.0, 4.21))

# 5. Інфраструктура
band(1.6, 0.25, 10.6, 2.0, "Інфраструктура — доступ до даних", "#ECEFF1", "#B0BEC5")
box(1.8, 0.45, 4.3, 1.25, "Репозиторії «Repository»\nBaseRepository «Template Method»:\nUser / Doctor / Patient / Appointment /\nSpecialization / Notification / AuditLog / Settings", fc=C_REPO)
box(6.5, 0.6, 2.4, 0.95, "Database\n«Singleton», транзакції\n(BEGIN IMMEDIATE)", fc=C_SING)
box(9.4, 0.6, 2.6, 0.95, "SQLite\ninstance/medbook.db\n(9 таблиць, індекси)", fc="#FFFFFF")
arrow((6.1, 1.08), (6.5, 1.08)); arrow((8.9, 1.08), (9.4, 1.08))
arrow((3.0, 2.65), (3.0, 1.71))
arrow((1.95, 4.7), (1.95, 1.71), style="-|>")

# 6. Події та сповіщення (праворуч)
band(12.55, 0.25, 4.25, 8.7, "Події та сповіщення", "#F3E5F5", "#CE93D8")
ys = [7.35, 6.15, 4.95, 3.75, 2.55, 1.35]
items = [("EventBus\n«Singleton» «Observer»", C_OBS), ("NotificationListener,\nAuditLogListener «Observer»", C_OBS),
         ("NotifierFactory + Creator-и\n«Factory Method»", C_FACT), ("Persisting → Logging → Retry\n«Decorator»", C_DEC),
         ("EmailNotifierAdapter,\nSmsNotifierAdapter «Adapter»", C_AD), ("SMTP-сервер / SMS-провайдер\n(dev: instance/outbox)", "#FFFFFF")]
for y, (t, c) in zip(ys, items):
    box(12.75, y, 3.85, 0.9, t, fc=c)
for a, b in zip(ys, ys[1:]):
    arrow((14.675, a), (14.675, b + 0.9))
arrow((12.2, 6.62), (12.75, 7.8), "publish(event)", offset=(-0.62, 0.05))

# Composition root (ліворуч)
ax.add_patch(FancyBboxPatch((0.2, 0.25), 1.15, 8.7, boxstyle="round,pad=0.02,rounding_size=0.12", fc="#FAFAFA",
                            ec="#546E7A", lw=0.9, ls="--"))
ax.text(0.775, 4.6, "Container — Composition Root\n(Dependency Injection: створює й зв'язує всі об'єкти)",
        rotation=90, fontsize=FS, ha="center", va="center", color="#37474F")
fig.savefig("../architecture.png", dpi=220, facecolor="white", bbox_inches="tight", pad_inches=0.05)
