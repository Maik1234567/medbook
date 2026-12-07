"""Use Case діаграма MedBook (ручне розміщення для читабельності)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, FancyBboxPatch, FancyArrowPatch, Circle

plt.rcParams["font.family"] = "DejaVu Sans"
W, H = 16, 21
fig = plt.figure(figsize=(8, 8 * H / W), dpi=220)
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis("off")

EW, EH = 3.5, 0.82
COL_A, COL_B = 5.45, 10.55
FS = 6.9

def actor(x, y, name):
    lw = 1.1
    ax.add_patch(Circle((x, y + 0.62), 0.2, fill=False, lw=lw))
    ax.plot([x, x], [y + 0.42, y - 0.05], "k", lw=lw)
    ax.plot([x - 0.3, x + 0.3], [y + 0.25, y + 0.25], "k", lw=lw)
    ax.plot([x, x - 0.25], [y - 0.05, y - 0.45], "k", lw=lw)
    ax.plot([x, x + 0.25], [y - 0.05, y - 0.45], "k", lw=lw)
    ax.text(x, y - 0.62, name, ha="center", va="top", fontsize=FS + 0.4, fontweight="bold")
    return (x, y)

UC = {}
def uc(key, col, y, text, strong=False):
    x = COL_A if col == "A" else COL_B
    ax.add_patch(Ellipse((x, y), EW, EH, facecolor="#bbdefb" if strong else "#e3f2fd",
                         edgecolor="#2c6e8f", lw=0.9, zorder=3))
    ax.text(x, y, text, ha="center", va="center", fontsize=FS, zorder=4, linespacing=1.15)
    UC[key] = (x, y)

def edge_point(key, toward):
    """Точка на межі еліпса в напрямку toward."""
    import math
    cx, cy = UC[key]; tx, ty = toward
    ang = math.atan2(ty - cy, tx - cx)
    a, b = EW / 2, EH / 2
    r = a * b / math.sqrt((b * math.cos(ang)) ** 2 + (a * math.sin(ang)) ** 2)
    return cx + r * math.cos(ang), cy + r * math.sin(ang)

def assoc(actor_pos, key, side):
    ax_, ay = actor_pos
    start = (ax_ + (0.45 if side == "L" else -0.45), ay + 0.2)
    cx, cy = UC[key]
    # кріпимо лінію до крайньої точки еліпса з боку актора: так лінії не перетинають інші прецеденти
    if (side == "L" and cx < 8) or (side == "R" and cx > 8):
        end = (cx - EW / 2 if side == "L" else cx + EW / 2, cy)
    else:
        end = (cx + EW / 2 if side == "R" else cx - EW / 2, cy)
    ax.plot([start[0], end[0]], [start[1], end[1]], color="#333", lw=0.7, zorder=2)

def dep(src, dst, label, label_pos=0.5, dx=0, dy=0.13):
    p1 = edge_point(src, UC[dst]); p2 = edge_point(dst, UC[src])
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="-|>,head_length=4,head_width=2.4", linestyle=(0, (4, 3)),
                                 color="#1f4e79", lw=0.8, zorder=2, mutation_scale=1.2))
    mx = p1[0] + (p2[0] - p1[0]) * label_pos + dx; my = p1[1] + (p2[1] - p1[1]) * label_pos + dy
    ax.text(mx, my, label, fontsize=FS - 0.9, color="#1f4e79", ha="center", va="bottom", zorder=5,
            bbox=dict(boxstyle="round,pad=0.08", fc="#f7fbfd", ec="none"))

# --- межа системи ---------------------------------------------------------------
ax.add_patch(FancyBboxPatch((3.25, 1.75), 9.5, 18.75, boxstyle="round,pad=0.02,rounding_size=0.3",
                            facecolor="#f7fbfd", edgecolor="#2c6e8f", lw=1.3, zorder=1))
ax.text(8.0, 20.05, "MedBook — система онлайн-запису до лікаря", ha="center", fontsize=FS + 1.6, fontweight="bold",
        color="#1f4e79")

# --- прецеденти ----------------------------------------------------------------
uc("browse", "A", 19.1, "Переглянути каталог лікарів\nза спеціалізаціями")
uc("register", "A", 17.95, "Зареєструватися")
uc("slots", "A", 16.8, "Переглянути вільний\nчас лікаря")
uc("book", "A", 15.4, "Записатися на прийом", strong=True)
uc("cancel", "A", 14.2, "Скасувати запис")
uc("my", "A", 13.0, "Переглянути свої записи\nта висновки лікаря")
uc("profile", "A", 11.8, "Редагувати профіль\nі канал сповіщень")
uc("notif", "A", 10.6, "Переглянути сповіщення")
uc("login", "A", 9.0, "Увійти в систему", strong=True)
uc("schedule", "A", 7.4, "Переглянути розклад\nприйомів")
uc("confirm", "A", 6.2, "Підтвердити запис")
uc("complete", "A", 5.0, "Завершити прийом\n(висновок лікаря)")
uc("noshow", "A", 3.8, "Позначити неявку\nпацієнта")
uc("dhist", "A", 2.6, "Переглянути історію\nприйомів")

uc("search", "B", 19.1, "Шукати лікаря за ПІБ\nабо спеціалізацією")
uc("send", "B", 17.95, "Надіслати сповіщення\n(e-mail / SMS / кабінет)")
uc("remind", "B", 16.8, "Надіслати нагадування\nпро прийом")
uc("check", "B", 15.4, "Перевірити правила запису\n(графік, слот, ліміти)")
uc("appts", "B", 14.2, "Керувати записами\n(запис за пацієнта)")
uc("doctors", "B", 13.0, "Керувати лікарями\nта їхнім графіком")
uc("specs", "B", 11.8, "Керувати спеціалізаціями")
uc("patients", "B", 10.6, "Керувати пацієнтами")
uc("settings", "B", 7.4, "Налаштувати параметри\nклініки")
uc("log", "B", 6.2, "Переглядати журнал\nсповіщень і подій")
uc("reports", "B", 5.0, "Формувати звіти")
uc("csv", "B", 3.8, "Експортувати звіт у CSV")

# --- актори ----------------------------------------------------------------------
guest = actor(1.3, 18.0, "Гість")
patient = actor(1.3, 12.6, "Пацієнт")
doctor = actor(1.3, 5.2, "Лікар")
gateway = actor(14.7, 17.75, "Сервіс\ne-mail / SMS")
sched = actor(14.7, 15.2, "Планувальник\nнагадувань")
admin = actor(14.7, 9.0, "Адміністратор")

for k in ("browse", "register", "slots"):
    assoc(guest, k, "L")
for k in ("book", "cancel", "my", "profile", "notif", "login"):
    assoc(patient, k, "L")
for k in ("login", "schedule", "confirm", "complete", "noshow", "dhist"):
    assoc(doctor, k, "L")
for k in ("remind", "appts", "doctors", "specs", "patients", "login", "settings", "log", "reports"):
    assoc(admin, k, "R")
assoc(sched, "remind", "R")
assoc(gateway, "send", "R")

# узагальнення: Пацієнт — це Гість, що увійшов у систему
ax.add_patch(FancyArrowPatch((1.3, 13.55), (1.3, 16.85), arrowstyle="-|>,head_length=7,head_width=4",
                             color="#333", lw=0.8, mutation_scale=1, fill=False))
ax.add_patch(FancyArrowPatch((1.3, 13.55), (1.3, 16.85), arrowstyle="-|>,head_length=7,head_width=4",
                             facecolor="white", edgecolor="#333", lw=0.8, mutation_scale=1))

# --- include / extend -------------------------------------------------------------
dep("book", "slots", "«include»", dx=0.55, dy=-0.12)
dep("book", "check", "«include»")
dep("appts", "check", "«include»", dx=0.6, dy=-0.12)
dep("book", "send", "«include»", label_pos=0.62)
dep("remind", "send", "«include»", dx=0.6, dy=-0.12)
dep("search", "browse", "«extend»")
dep("noshow", "complete", "«extend»", dx=0.55, dy=-0.12)
dep("csv", "reports", "«extend»", dx=0.55, dy=-0.12)

fig.savefig("../use_cases.png", dpi=220, facecolor="white", bbox_inches="tight", pad_inches=0.08)
