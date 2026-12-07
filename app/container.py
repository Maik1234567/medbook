"""Composition Root: єдине місце, де створюються й зв'язуються всі об'єкти.

Сервіси отримують залежності через конструктор (Dependency Injection), тому
вони залежать від абстракцій, а не від конкретних класів (DIP), і їх легко
підмінити в тестах (наприклад, FixedClock замість SystemClock).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Optional

from app.domain.clock import Clock, SystemClock
from app.domain.enums import NotificationChannel
from app.events.event_bus import EventBus
from app.events.listeners import AuditLogListener, NotificationListener
from app.infrastructure.database import Database
from app.infrastructure.repositories import (AppointmentRepository, AuditLogRepository, DoctorRepository,
                                             NotificationRepository, PatientRepository, SettingsRepository,
                                             SpecializationRepository, UserRepository)
from app.notifications.factory import (EmailNotifierCreator, InAppNotifierCreator, NotifierFactory,
                                       SmsNotifierCreator)
from app.notifications.gateways import OutboxEmailClient, SmsGatewayClient, SmtpEmailClient
from app.services.accounts import AuthService, PasswordHasher, ProfileService, TokenService
from app.services.admin import ClinicAdminService
from app.services.booking import AppointmentPolicy, BookingFacade, SlotService, build_booking_chain
from app.services.reminders import ReminderService
from app.services.reports import ReportFactory


@dataclass
class Container:
    db: Database
    bus: EventBus
    clock: Clock
    users: UserRepository
    doctors: DoctorRepository
    patients: PatientRepository
    specializations: SpecializationRepository
    appointments: AppointmentRepository
    notifications: NotificationRepository
    audit: AuditLogRepository
    settings: SettingsRepository
    notifier_factory: NotifierFactory
    hasher: PasswordHasher
    auth: AuthService
    profiles: ProfileService
    booking: BookingFacade
    reminders: ReminderService
    admin: ClinicAdminService
    reports: ReportFactory


def build_container(config: Mapping[str, Any], clock: Optional[Clock] = None) -> Container:
    clock = clock or SystemClock()

    db = Database()                      # Singleton
    db.configure(config["DATABASE"])
    db.init_schema()

    bus = EventBus()                     # Singleton
    bus.clear()

    users = UserRepository(db)
    doctors = DoctorRepository(db)
    patients = PatientRepository(db)
    specializations = SpecializationRepository(db)
    appointments = AppointmentRepository(db)
    notifications = NotificationRepository(db)
    audit = AuditLogRepository(db)
    settings = SettingsRepository(db)

    # --- нотифікатори: Factory Method + Adapter + Decorator -----------------
    email_client = (SmtpEmailClient(config["SMTP_HOST"], config["SMTP_PORT"], config["SMTP_USER"],
                                    config["SMTP_PASSWORD"])
                    if config.get("SMTP_HOST") else OutboxEmailClient(config["OUTBOX_DIR"]))
    factory = NotifierFactory()
    factory.register(NotificationChannel.EMAIL, EmailNotifierCreator(notifications, clock, email_client))
    factory.register(NotificationChannel.SMS,
                     SmsNotifierCreator(notifications, clock, SmsGatewayClient(config["OUTBOX_DIR"])))
    factory.register(NotificationChannel.IN_APP, InAppNotifierCreator(notifications, clock))

    # --- спостерігачі (Observer) -------------------------------------------
    NotificationListener(users, factory, settings).subscribe(bus)
    AuditLogListener(audit).subscribe(bus)

    hasher = PasswordHasher()
    tokens = TokenService(config["SECRET_KEY"], config["JWT_TTL_HOURS"], clock)

    booking = BookingFacade(db, appointments, doctors, patients, settings, build_booking_chain(),
                            AppointmentPolicy(), SlotService(appointments), bus, clock)

    return Container(
        db=db, bus=bus, clock=clock, users=users, doctors=doctors, patients=patients,
        specializations=specializations, appointments=appointments, notifications=notifications,
        audit=audit, settings=settings, notifier_factory=factory, hasher=hasher,
        auth=AuthService(users, hasher, tokens, bus, clock),
        profiles=ProfileService(users, clock),
        booking=booking,
        reminders=ReminderService(appointments, settings, bus, clock),
        admin=ClinicAdminService(users, doctors, patients, specializations, appointments, notifications,
                                 settings, hasher, clock),
        reports=ReportFactory(appointments, doctors, patients),
    )
