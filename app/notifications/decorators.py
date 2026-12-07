"""GoF Decorator: додаткова поведінка доставки без зміни самих нотифікаторів.

Декоратори мають той самий інтерфейс Notifier, тому їх можна вкладати один в
одного у будь-якому порядку:  Persisting( Logging( Retry( EmailAdapter ) ) ).
"""
from __future__ import annotations

import logging
import time
from typing import Callable

from app.domain.clock import Clock
from app.domain.entities import Message, Notification

from .notifier import DeliveryResult, Notifier

log = logging.getLogger("medbook.notifications")


class NotifierDecorator(Notifier):
    def __init__(self, wrapped: Notifier) -> None:
        self._wrapped = wrapped
        self.channel = wrapped.channel

    def send(self, message: Message) -> DeliveryResult:
        return self._wrapped.send(message)


class RetryNotifierDecorator(NotifierDecorator):
    """Повторює спробу, якщо зовнішній сервіс тимчасово недоступний."""

    def __init__(self, wrapped: Notifier, attempts: int = 3, delay: float = 0.2,
                 sleep: Callable[[float], None] = time.sleep) -> None:
        super().__init__(wrapped)
        self.attempts, self.delay, self._sleep = attempts, delay, sleep

    def send(self, message: Message) -> DeliveryResult:
        last_error = ""
        for attempt in range(1, self.attempts + 1):
            try:
                return self._wrapped.send(message)
            except Exception as exc:  # мережеві збої тощо
                last_error = str(exc)
                log.warning("Delivery attempt %s/%s via %s failed: %s",
                            attempt, self.attempts, self.channel.value, exc)
                if attempt < self.attempts:
                    self._sleep(self.delay)
        return DeliveryResult(False, info=f"Помилка після {self.attempts} спроб: {last_error}")


class LoggingNotifierDecorator(NotifierDecorator):
    def send(self, message: Message) -> DeliveryResult:
        result = self._wrapped.send(message)
        log.info("[%s] %s -> %s (%s)", self.channel.value, message.subject,
                 result.recipient or "-", "ok" if result.success else f"failed: {result.info}")
        return result


class PersistingNotifierDecorator(NotifierDecorator):
    """Зберігає кожне сповіщення в журнал (таблиця notifications)."""

    def __init__(self, wrapped: Notifier, repository, clock: Clock) -> None:
        super().__init__(wrapped)
        self._repo = repository
        self._clock = clock

    def send(self, message: Message) -> DeliveryResult:
        result = self._wrapped.send(message)
        self._repo.add(Notification(
            user_id=message.user_id, channel=self.channel, subject=message.subject, body=message.body,
            status="sent" if result.success else "failed", recipient=result.recipient or result.info,
            event=message.event, created_at=self._clock.now()))
        return result
