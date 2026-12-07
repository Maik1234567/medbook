"""Нагадування про майбутні прийоми (e-mail / SMS / кабінет)."""
from __future__ import annotations

import logging
import threading
from datetime import timedelta

from app.domain.clock import Clock
from app.events import events as ev
from app.events.event_bus import EventBus

log = logging.getLogger(__name__)


class ReminderService:
    def __init__(self, appointments, settings_repo, bus: EventBus, clock: Clock) -> None:
        self._appointments = appointments
        self._settings = settings_repo
        self._bus = bus
        self._clock = clock

    def send_due_reminders(self) -> int:
        """Знаходить записи, що почнуться протягом N годин, і публікує подію
        AppointmentReminderDue. Самі листи/SMS надсилає NotificationListener."""
        now = self._clock.now()
        hours = self._settings.load().reminder_hours_before
        due = self._appointments.due_for_reminder(now, now + timedelta(hours=hours))
        for appt in due:
            appt.reminder_sent_at = now  # спершу позначаємо, щоб не надіслати двічі
            self._appointments.save_state(appt)
            self._bus.publish(ev.AppointmentReminderDue(now, appt, "system"))
        if due:
            log.info("Sent %s reminder(s)", len(due))
        return len(due)


class ReminderScheduler:
    """Простий фоновий планувальник: раз на interval секунд викликає ReminderService."""

    def __init__(self, service: ReminderService, interval_seconds: int, on_tick_end=None) -> None:
        self._service = service
        self._interval = interval_seconds
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="reminder-scheduler", daemon=True)
        self._on_tick_end = on_tick_end

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()

    def _run(self) -> None:
        while not self._stop.wait(self._interval):
            try:
                self._service.send_due_reminders()
            except Exception:
                log.exception("Reminder job failed")
            finally:
                if self._on_tick_end:
                    self._on_tick_end()
