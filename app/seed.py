"""Демонстраційні дані: спеціалізації, лікарі, пацієнти, історія прийомів.

Дані генеруються відносно поточної дати, тому звіти й розклад завжди
виглядають «живими». Генератор детермінований (фіксоване зерно random).
"""
from __future__ import annotations

import random
from datetime import date, datetime, time, timedelta

from app.container import Container
from app.domain.entities import Admin, Doctor, Patient, Specialization, WorkingHours
from app.domain.enums import AppointmentStatus, ChannelPreference
from app.domain.settings import ClinicSettings
from app.services.booking import AppointmentBuilder

DEMO_PASSWORDS = {"admin": "admin123", "doctor": "doctor123", "patient": "patient123"}

SPECIALIZATIONS = [
    ("Терапевт", "Первинна консультація, діагностика й лікування загальних захворювань, направлення до вузьких спеціалістів."),
    ("Педіатр", "Спостереження за здоров'ям дітей від народження до 18 років, щеплення, профілактичні огляди."),
    ("Кардіолог", "Діагностика та лікування захворювань серця й судин, контроль артеріального тиску, ЕКГ."),
    ("Невролог", "Головний біль, запаморочення, біль у спині, порушення сну та інші розлади нервової системи."),
    ("Дерматолог", "Захворювання шкіри, волосся та нігтів, огляд родимок, алергічні висипання."),
    ("Офтальмолог", "Перевірка зору, підбір окулярів, діагностика й лікування захворювань очей."),
    ("Ендокринолог", "Щитоподібна залоза, цукровий діабет, гормональні порушення, контроль ваги."),
    ("Отоларинголог", "Захворювання вуха, горла й носа: отити, синусити, тонзиліти, порушення слуху."),
]

WEEKDAYS_ALL = [0, 1, 2, 3, 4]
# (ПІБ, e-mail, спеціалізація, кабінет, стаж, тривалість прийому, дні, початок, кінець, опис)
DOCTORS = [
    ("Коваленко Олександр Петрович", "o.kovalenko@medbook.ua", "Терапевт", "101", 15, 30, WEEKDAYS_ALL, "08:00", "14:00",
     "Лікар загальної практики вищої категорії. Веде пацієнтів з хронічними захворюваннями, проводить профілактичні огляди."),
    ("Мельник Ірина Василівна", "i.melnyk@medbook.ua", "Терапевт", "102", 9, 30, WEEKDAYS_ALL, "13:00", "19:00",
     "Сімейний лікар, спеціалізується на респіраторних інфекціях і веденні пацієнтів з артеріальною гіпертензією."),
    ("Шевчук Андрій Миколайович", "a.shevchuk@medbook.ua", "Кардіолог", "204", 18, 30, [0, 2, 4], "09:00", "15:00",
     "Кандидат медичних наук. Діагностика ішемічної хвороби серця, порушень ритму, підбір терапії."),
    ("Бондаренко Наталія Сергіївна", "n.bondarenko@medbook.ua", "Педіатр", "110", 12, 20, WEEKDAYS_ALL + [5], "08:00", "13:00",
     "Педіатр вищої категорії. Профілактичні огляди, щеплення, консультації батьків з питань розвитку дитини."),
    ("Ткаченко Віктор Іванович", "v.tkachenko@medbook.ua", "Невролог", "210", 20, 30, [1, 3], "10:00", "17:00",
     "Лікування головного болю, остеохондрозу, наслідків травм. Член Української асоціації неврологів."),
    ("Кравченко Оксана Андріївна", "o.kravchenko@medbook.ua", "Дерматолог", "305", 7, 20, [0, 2, 4], "12:00", "18:00",
     "Дерматоскопія новоутворень, лікування акне, атопічного дерматиту та алергічних уражень шкіри."),
    ("Олійник Тарас Богданович", "t.oliinyk@medbook.ua", "Офтальмолог", "307", 11, 20, [1, 3, 5], "09:00", "14:00",
     "Комп'ютерна діагностика зору, підбір окулярів і контактних лінз, спостереження при глаукомі."),
    ("Савченко Марія Олегівна", "m.savchenko@medbook.ua", "Ендокринолог", "212", 14, 30, [0, 1, 3], "09:00", "15:00",
     "Захворювання щитоподібної залози, цукровий діабет 1 і 2 типу, корекція гормональних порушень."),
    ("Лисенко Юрій Володимирович", "y.lysenko@medbook.ua", "Отоларинголог", "301", 10, 20, WEEKDAYS_ALL, "14:00", "18:00",
     "Ендоскопічний огляд ЛОР-органів, лікування синуситів і отитів, аудіометрія."),
    ("Руденко Світлана Миколаївна", "s.rudenko@medbook.ua", "Педіатр", "111", 6, 20, WEEKDAYS_ALL, "13:00", "18:00",
     "Педіатр першої категорії, ведення дітей раннього віку, консультації з харчування."),
]

REASONS = {
    "Терапевт": ["Кашель і температура", "Профілактичний огляд", "Підвищений тиск", "Слабкість, втома",
                 "Консультація за результатами аналізів", "Довідка для роботи"],
    "Педіатр": ["Плановий огляд дитини", "Щеплення", "Нежить і кашель у дитини", "Висипання у дитини",
                "Довідка для садочка"],
    "Кардіолог": ["Біль у грудях", "Підвищений тиск", "Перебої в роботі серця", "Контроль після лікування"],
    "Невролог": ["Головний біль", "Біль у спині", "Запаморочення", "Порушення сну"],
    "Дерматолог": ["Огляд родимок", "Висипання на шкірі", "Акне", "Свербіж шкіри"],
    "Офтальмолог": ["Погіршення зору", "Підбір окулярів", "Почервоніння очей", "Профілактичний огляд"],
    "Ендокринолог": ["Контроль цукру крові", "Обстеження щитоподібної залози", "Зміна ваги",
                     "Результати аналізів на гормони"],
    "Отоларинголог": ["Біль у горлі", "Закладеність носа", "Біль у вусі", "Зниження слуху"],
}

NOTES = {
    "Терапевт": ["ГРВІ. Рекомендовано рясне пиття, відпочинок, контроль через 5 днів.",
                 "Стан задовільний. Призначено загальний аналіз крові та сечі.",
                 "Артеріальна гіпертензія I ст. Рекомендовано щоденний контроль тиску, повторний огляд через місяць."],
    "Педіатр": ["Дитина здорова, розвиток відповідає віку.", "Щеплення проведено, реакції немає.",
                "Гострий риніт. Промивання носа сольовим розчином, огляд через 7 днів."],
    "Кардіолог": ["ЕКГ без патологічних змін. Рекомендовано добовий моніторинг тиску.",
                  "Скоригована терапія, контроль ліпідограми через 3 місяці."],
    "Невролог": ["Головний біль напруги. Рекомендовано режим сну, ЛФК, повторний огляд за потреби.",
                 "Дорсалгія. Призначено курс фізіотерапії."],
    "Дерматолог": ["Новоутворення доброякісні, контроль через 12 місяців.",
                   "Контактний дерматит. Місцева терапія, уникати контакту з алергеном."],
    "Офтальмолог": ["Міопія слабкого ступеня. Видано рецепт на окуляри.", "Очне дно без змін."],
    "Ендокринолог": ["Показники в межах норми, контроль через 6 місяців.",
                     "Призначено аналіз на ТТГ і вільний Т4, повторна консультація з результатами."],
    "Отоларинголог": ["Гострий фарингіт. Полоскання, рясне пиття.", "Слух у межах норми."],
}

FIRST_M = ["Олександр", "Андрій", "Максим", "Дмитро", "Іван", "Богдан", "Тарас", "Олег", "Роман", "Сергій",
           "Василь", "Юрій", "Назар", "Остап", "Михайло", "Володимир"]
FIRST_F = ["Олена", "Ірина", "Наталія", "Оксана", "Марія", "Софія", "Анна", "Юлія", "Катерина", "Христина",
           "Тетяна", "Галина", "Вікторія", "Дарина", "Соломія", "Людмила"]
PATRONYMIC_BASE = [("Іван", "Іванович", "Іванівна"), ("Петро", "Петрович", "Петрівна"),
                   ("Михайло", "Михайлович", "Михайлівна"), ("Андрій", "Андрійович", "Андріївна"),
                   ("Василь", "Васильович", "Василівна"), ("Олег", "Олегович", "Олегівна"),
                   ("Степан", "Степанович", "Степанівна"), ("Богдан", "Богданович", "Богданівна")]
SURNAMES = ["Петренко", "Іваненко", "Гнатюк", "Ковальчук", "Мороз", "Марченко", "Левченко", "Поліщук",
            "Бойко", "Ткачук", "Кузьмич", "Литвиненко", "Онищенко", "Романюк", "Демченко", "Савчук",
            "Гаврилюк", "Пономаренко", "Костенко", "Шевченко", "Яковенко", "Остапчук", "Харченко", "Мазур"]


def _random_patient_name(rng: random.Random) -> str:
    female = rng.random() < 0.55
    first = rng.choice(FIRST_F if female else FIRST_M)
    patronymic = rng.choice(PATRONYMIC_BASE)[2 if female else 1]
    return f"{rng.choice(SURNAMES)} {first} {patronymic}"


def seed(c: Container, *, patients_count: int = 160, history_days: int = 150) -> dict:
    rng = random.Random(2026)
    now = c.clock.now()
    today = now.date()

    def pw(role: str) -> str:
        return c.hasher.hash(DEMO_PASSWORDS[role])

    c.settings.save(ClinicSettings())  # значення налаштувань за замовчуванням

    # ---- адміністратор ------------------------------------------------------
    c.users.add(Admin(email="admin@medbook.ua", full_name="Адміністратор реєстратури", phone="+380322000000",
                      password_hash=pw("admin"), created_at=now - timedelta(days=400)))

    # ---- спеціалізації ------------------------------------------------------
    spec_ids = {}
    for name, desc in SPECIALIZATIONS:
        spec_ids[name] = c.specializations.add(Specialization(name=name, description=desc)).id

    # ---- лікарі ---------------------------------------------------------------
    doctors: list[Doctor] = []
    doctor_hash = pw("doctor")
    for i, (name, email, spec, room, exp, slot, days, start, end, bio) in enumerate(DOCTORS):
        hours = [WorkingHours(d, time.fromisoformat(start), time.fromisoformat(end)) for d in days]
        doctor = Doctor(email=email, full_name=name, phone=f"+38067{5550000 + i * 111:07d}", password_hash=doctor_hash,
                        specialization_id=spec_ids[spec], specialization_name=spec, room=room, bio=bio,
                        experience_years=exp, slot_minutes=slot, working_hours=hours,
                        created_at=now - timedelta(days=400))
        c.users.add(doctor)
        doctors.append(doctor)

    # ---- пацієнти (реєстрації частішають з часом — для звіту «динаміка») -------
    patient_hash = pw("patient")
    patients: list[Patient] = []
    for i in range(patients_count):
        # квадратичний розподіл: більше нових пацієнтів в останні місяці
        age_days = int(360 * (1 - rng.random() ** 0.6))
        created = datetime.combine(today - timedelta(days=age_days), time(rng.randint(8, 21), rng.randint(0, 59)))
        if created > now:
            created = now - timedelta(hours=1)
        birth = date(rng.randint(1950, 2020), rng.randint(1, 12), rng.randint(1, 28))
        p = Patient(email=f"patient{i + 1:03d}@example.com", full_name=_random_patient_name(rng),
                    phone=f"+38050{rng.randint(1000000, 9999999)}", password_hash=patient_hash,
                    birth_date=birth, preferred_channel=rng.choice(list(ChannelPreference)), created_at=created)
        c.users.add(p)
        patients.append(p)

    demo = Patient(email="patient@medbook.ua", full_name="Петренко Олена Іванівна", phone="+380671112233",
                   password_hash=patient_hash, birth_date=date(1992, 4, 17), preferred_channel=ChannelPreference.BOTH,
                   created_at=now - timedelta(days=200))
    c.users.add(demo)

    # ---- історія прийомів і майбутні записи --------------------------------
    stats = {"appointments": 0}
    future_per_patient: dict[int, int] = {}
    with c.db.transaction():
        for day_offset in range(-history_days, 15):
            day = today + timedelta(days=day_offset)
            for doctor in doctors:
                spec = doctor.specialization_name
                for start in doctor.slot_starts(day):
                    if start < now:
                        fill = 0.55
                    elif day_offset <= 2:
                        fill = 0.45
                    else:
                        fill = max(0.08, 0.38 - day_offset * 0.02)
                    if rng.random() > fill:
                        continue
                    candidates = [p for p in patients if p.created_at <= start - timedelta(hours=2)]
                    if not candidates:
                        continue
                    patient = rng.choice(candidates)
                    builder = (AppointmentBuilder().for_patient(patient.id).with_doctor(doctor).starting_at(start)
                               .with_reason(rng.choice(REASONS[spec]))
                               .created_at(max(patient.created_at, start - timedelta(days=rng.randint(1, 10)))))
                    if start < now and day_offset == 0 and rng.random() < 0.5:
                        # частина сьогоднішніх прийомів ще не опрацьована лікарем — їх можна завершити в демо
                        builder.with_status(AppointmentStatus.CONFIRMED)
                    elif start < now:
                        roll = rng.random()
                        if roll < 0.80:
                            builder.with_status(AppointmentStatus.COMPLETED, rng.choice(NOTES[spec]))
                        elif roll < 0.90:
                            builder.with_status(AppointmentStatus.CANCELLED)
                        else:
                            builder.with_status(AppointmentStatus.NO_SHOW)
                    else:
                        if future_per_patient.get(patient.id, 0) >= 2:
                            continue
                        future_per_patient[patient.id] = future_per_patient.get(patient.id, 0) + 1
                        status = AppointmentStatus.CONFIRMED if day_offset <= 2 and rng.random() < 0.6 \
                            else AppointmentStatus.SCHEDULED
                        builder.with_status(status)
                    appt = builder.build()
                    if appt.status is AppointmentStatus.CANCELLED:
                        appt.cancelled_by = rng.choice(["patient", "patient", "admin"])
                    if appt.starts_at < now:
                        appt.reminder_sent_at = appt.starts_at - timedelta(hours=24)
                    if appt.is_active and appt.starts_at < now:
                        future_per_patient[patient.id] = future_per_patient.get(patient.id, 0) + 1
                    c.appointments.add(appt)
                    stats["appointments"] += 1

        # історія демо-пацієнтки (завершені прийоми з висновками лікаря)
        for days_ago, doc_idx in ((95, 0), (61, 2), (34, 5), (12, 0)):
            doctor = doctors[doc_idx]
            day = today - timedelta(days=days_ago)
            while not doctor.slot_starts(day):
                day -= timedelta(days=1)
            for start in doctor.slot_starts(day)[2:]:
                taken = c.db.query_one("SELECT 1 FROM appointments WHERE doctor_id = ? AND starts_at = ?",
                                       (doctor.id, start.strftime("%Y-%m-%dT%H:%M:%S")))
                if not taken:
                    c.appointments.add(
                        AppointmentBuilder().for_patient(demo.id).with_doctor(doctor).starting_at(start)
                        .with_reason(REASONS[doctor.specialization_name][0])
                        .with_status(AppointmentStatus.COMPLETED, NOTES[doctor.specialization_name][0])
                        .created_at(start - timedelta(days=3)).build())
                    break

    # ---- записи демо-пацієнтки через фасад: так створюються й реальні сповіщення
    booked = 0
    for doc_idx, min_days in ((0, 1), (2, 4)):
        doctor = c.doctors.get_doctor(doctors[doc_idx].id)
        for offset in range(min_days, 15):
            _, slots = c.booking.available_slots(doctor.id, today + timedelta(days=offset))
            free = [s for s in slots if s.available]
            if free:
                c.booking.book(demo, doctor.id, free[len(free) // 2].start,
                               "Профілактичний огляд" if doc_idx == 0 else "Контроль тиску")
                booked += 1
                break
    stats["reminders"] = c.reminders.send_due_reminders()
    stats.update(doctors=len(doctors), patients=len(patients) + 1, demo_bookings=booked)
    return stats
