"""Demo data: specializations, doctors, patients, appointment history.

Data is generated relative to the current date, so reports and schedules always
look "live". The generator is deterministic (fixed random seed).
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
    ("General practitioner", "Initial consultation, diagnosis and treatment of common illnesses, referrals to specialists."),
    ("Pediatrician", "Health monitoring for children from birth to 18 years, vaccinations, preventive check-ups."),
    ("Cardiologist", "Diagnosis and treatment of heart and vascular diseases, blood pressure control, ECG."),
    ("Neurologist", "Headache, dizziness, back pain, sleep disorders and other nervous system disorders."),
    ("Dermatologist", "Skin, hair and nail conditions, mole checks, allergic rashes."),
    ("Ophthalmologist", "Eye tests, glasses fitting, diagnosis and treatment of eye diseases."),
    ("Endocrinologist", "Thyroid, diabetes, hormonal disorders, weight management."),
    ("Otolaryngologist", "Ear, nose and throat conditions: otitis, sinusitis, tonsillitis, hearing loss."),
]

WEEKDAYS_ALL = [0, 1, 2, 3, 4]
DOCTORS = [
    ("Oleksandr Kovalenko", "o.kovalenko@medbook.ua", "General practitioner", "101", 15, 30, WEEKDAYS_ALL, "08:00", "14:00",
     "Senior-category general practitioner. Manages patients with chronic conditions and runs preventive check-ups."),
    ("Iryna Melnyk", "i.melnyk@medbook.ua", "General practitioner", "102", 9, 30, WEEKDAYS_ALL, "13:00", "19:00",
     "Family doctor specializing in respiratory infections and the care of patients with hypertension."),
    ("Andrii Shevchuk", "a.shevchuk@medbook.ua", "Cardiologist", "204", 18, 30, [0, 2, 4], "09:00", "15:00",
     "PhD in medicine. Diagnosis of coronary heart disease and arrhythmias, choice of therapy."),
    ("Nataliia Bondarenko", "n.bondarenko@medbook.ua", "Pediatrician", "110", 12, 20, WEEKDAYS_ALL + [5], "08:00", "13:00",
     "Senior-category pediatrician. Preventive check-ups, vaccinations, advice to parents on child development."),
    ("Viktor Tkachenko", "v.tkachenko@medbook.ua", "Neurologist", "210", 20, 30, [1, 3], "10:00", "17:00",
     "Treatment of headaches, osteochondrosis and after-effects of injuries. Member of the Ukrainian Association of Neurologists."),
    ("Oksana Kravchenko", "o.kravchenko@medbook.ua", "Dermatologist", "305", 7, 20, [0, 2, 4], "12:00", "18:00",
     "Dermatoscopy of skin lesions, treatment of acne, atopic dermatitis and allergic skin conditions."),
    ("Taras Oliinyk", "t.oliinyk@medbook.ua", "Ophthalmologist", "307", 11, 20, [1, 3, 5], "09:00", "14:00",
     "Computerized eye examination, fitting of glasses and contact lenses, glaucoma monitoring."),
    ("Mariia Savchenko", "m.savchenko@medbook.ua", "Endocrinologist", "212", 14, 30, [0, 1, 3], "09:00", "15:00",
     "Thyroid disease, type 1 and type 2 diabetes, correction of hormonal disorders."),
    ("Yurii Lysenko", "y.lysenko@medbook.ua", "Otolaryngologist", "301", 10, 20, WEEKDAYS_ALL, "14:00", "18:00",
     "Endoscopic ENT examination, treatment of sinusitis and otitis, audiometry."),
    ("Svitlana Rudenko", "s.rudenko@medbook.ua", "Pediatrician", "111", 6, 20, WEEKDAYS_ALL, "13:00", "18:00",
     "First-category pediatrician, care of young children, nutrition advice."),
]

REASONS = {
    "General practitioner": ["Cough and fever", "Preventive check-up", "High blood pressure", "Weakness, fatigue",
                             "Consultation on test results", "Medical certificate for work"],
    "Pediatrician": ["Routine child check-up", "Vaccination", "Child has a runny nose and cough", "Child has a rash",
                     "Certificate for kindergarten"],
    "Cardiologist": ["Chest pain", "High blood pressure", "Irregular heartbeat", "Follow-up after treatment"],
    "Neurologist": ["Headache", "Back pain", "Dizziness", "Sleep problems"],
    "Dermatologist": ["Mole check", "Skin rash", "Acne", "Itchy skin"],
    "Ophthalmologist": ["Worsening eyesight", "Glasses fitting", "Red eyes", "Preventive check-up"],
    "Endocrinologist": ["Blood sugar check", "Thyroid examination", "Weight change",
                        "Hormone test results"],
    "Otolaryngologist": ["Sore throat", "Blocked nose", "Earache", "Hearing loss"],
}

NOTES = {
    "General practitioner": ["Acute respiratory viral infection. Plenty of fluids and rest recommended, follow-up in 5 days.",
                             "Condition satisfactory. Complete blood count and urinalysis ordered.",
                             "Stage I hypertension. Daily blood pressure monitoring recommended, follow-up in a month."],
    "Pediatrician": ["The child is healthy, development is age-appropriate.", "Vaccination done, no reaction.",
                     "Acute rhinitis. Saline nasal rinse, follow-up in 7 days."],
    "Cardiologist": ["ECG without pathological changes. 24-hour blood pressure monitoring recommended.",
                     "Therapy adjusted, lipid profile check in 3 months."],
    "Neurologist": ["Tension headache. Regular sleep and exercise therapy recommended, follow-up if needed.",
                    "Back pain. A course of physiotherapy prescribed."],
    "Dermatologist": ["Lesions are benign, check again in 12 months.",
                      "Contact dermatitis. Topical therapy, avoid contact with the allergen."],
    "Ophthalmologist": ["Mild myopia. Prescription for glasses issued.", "Fundus unchanged."],
    "Endocrinologist": ["Results within normal range, check again in 6 months.",
                        "TSH and free T4 tests ordered, follow-up consultation with the results."],
    "Otolaryngologist": ["Acute pharyngitis. Gargling, plenty of fluids.", "Hearing within normal range."],
}

FIRST_M = ["Oleksandr", "Andrii", "Maksym", "Dmytro", "Ivan", "Bohdan", "Taras", "Oleh", "Roman", "Serhii",
           "Vasyl", "Yurii", "Nazar", "Ostap", "Mykhailo", "Volodymyr"]
FIRST_F = ["Olena", "Iryna", "Nataliia", "Oksana", "Mariia", "Sofiia", "Anna", "Yuliia", "Kateryna", "Khrystyna",
           "Tetiana", "Halyna", "Viktoriia", "Daryna", "Solomiia", "Liudmyla"]
SURNAMES = ["Petrenko", "Ivanenko", "Hnatiuk", "Kovalchuk", "Moroz", "Marchenko", "Levchenko", "Polishchuk",
            "Boiko", "Tkachuk", "Kuzmych", "Lytvynenko", "Onyshchenko", "Romaniuk", "Demchenko", "Savchuk",
            "Havryliuk", "Ponomarenko", "Kostenko", "Shevchenko", "Yakovenko", "Ostapchuk", "Kharchenko", "Mazur"]


def _random_patient_name(rng: random.Random) -> str:
    female = rng.random() < 0.55
    first = rng.choice(FIRST_F if female else FIRST_M)
    return f"{first} {rng.choice(SURNAMES)}"


def seed(c: Container, *, patients_count: int = 160, history_days: int = 150) -> dict:
    rng = random.Random(2026)
    now = c.clock.now()
    today = now.date()

    def pw(role: str) -> str:
        return c.hasher.hash(DEMO_PASSWORDS[role])

    c.settings.save(ClinicSettings())

    c.users.add(Admin(email="admin@medbook.ua", full_name="Reception administrator", phone="+380322000000",
                      password_hash=pw("admin"), created_at=now - timedelta(days=400)))

    spec_ids = {}
    for name, desc in SPECIALIZATIONS:
        spec_ids[name] = c.specializations.add(Specialization(name=name, description=desc)).id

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

    patient_hash = pw("patient")
    patients: list[Patient] = []
    for i in range(patients_count):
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

    demo = Patient(email="patient@medbook.ua", full_name="Olena Petrenko", phone="+380671112233",
                   password_hash=patient_hash, birth_date=date(1992, 4, 17), preferred_channel=ChannelPreference.BOTH,
                   created_at=now - timedelta(days=200))
    c.users.add(demo)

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

    booked = 0
    for doc_idx, min_days in ((0, 1), (2, 4)):
        doctor = c.doctors.get_doctor(doctors[doc_idx].id)
        for offset in range(min_days, 15):
            _, slots = c.booking.available_slots(doctor.id, today + timedelta(days=offset))
            free = [s for s in slots if s.available]
            if free:
                c.booking.book(demo, doctor.id, free[len(free) // 2].start,
                               "Preventive check-up" if doc_idx == 0 else "Blood pressure check")
                booked += 1
                break
    stats["reminders"] = c.reminders.send_due_reminders()
    stats.update(doctors=len(doctors), patients=len(patients) + 1, demo_bookings=booked)
    return stats
