"""Target interface for message delivery (Target for Adapter and Component for Decorator)."""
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
    """In-app notification: there is no external API; the database record is
    written by PersistingNotifierDecorator."""

    channel = NotificationChannel.IN_APP

    def send(self, message: Message) -> DeliveryResult:
        return DeliveryResult(True, recipient=f"user#{message.user_id}")
