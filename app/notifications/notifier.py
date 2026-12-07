"""Цільовий інтерфейс доставки повідомлень (Target для Adapter і Component для Decorator)."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.domain.entities import Message
from app.domain.enums import NotificationChannel


@dataclass(frozen=True)
class DeliveryResult:
    success: bool
    recipient: str = ""
    info: str = ""


class Notifier(ABC):
    channel: NotificationChannel

    @abstractmethod
    def send(self, message: Message) -> DeliveryResult: ...


class InAppNotifier(Notifier):
    """Сповіщення в особистому кабінеті: зовнішнього API немає, запис у БД
    робить декоратор PersistingNotifierDecorator."""

    channel = NotificationChannel.IN_APP

    def send(self, message: Message) -> DeliveryResult:
        return DeliveryResult(True, recipient=f"user#{message.user_id}")
