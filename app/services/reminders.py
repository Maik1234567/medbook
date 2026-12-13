"""Reminders about upcoming appointments (e-mail / SMS / in-app)."""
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
        """Finds appointments starting within N hours and publishes an
        AppointmentReminderDue event. The e-mails/SMS themselves are sent by NotificationListener."""
        now = self._clock.now()
        hours = self._settings.load().reminder_hours_before
        due = self._appointments.due_for_reminder(now, now + timedelta(hours=hours))
        for appt in due:
            appt.reminder_sent_at = now
            self._appointments.save_state(appt)
            self._bus.publish(ev.AppointmentReminderDue(now, appt, "system"))
        if due:
            log.info("Sent %s reminder(s)", len(due))
        return len(due)


class ReminderScheduler:
    """Simple background scheduler: calls ReminderService every interval seconds."""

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
