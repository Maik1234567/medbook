"""GoF Factory Method: створення нотифікаторів для кожного каналу.

``NotifierCreator.build()`` — загальний алгоритм (створити базовий
нотифікатор і обгорнути декораторами), а фабричний метод
``create_notifier()`` перевизначають підкласи-творці для конкретного каналу.
``NotifierFactory`` — реєстр творців: клієнт просить нотифікатор за каналом
і не знає конкретних класів адаптерів.
"""
from __future__ import annotations

from abc import ABC, abstractmethod

from app.domain.clock import Clock
from app.domain.enums import NotificationChannel

from .adapters import EmailNotifierAdapter, SmsNotifierAdapter
from .decorators import LoggingNotifierDecorator, PersistingNotifierDecorator, RetryNotifierDecorator
from .gateways import EmailClient, SmsGatewayClient
from .notifier import InAppNotifier, Notifier


class NotifierCreator(ABC):
    def __init__(self, repository, clock: Clock) -> None:
        self._repo = repository
        self._clock = clock

    @abstractmethod
    def create_notifier(self) -> Notifier:
        """Фабричний метод."""

    def build(self) -> Notifier:
        notifier = self.create_notifier()
        notifier = RetryNotifierDecorator(notifier)
        notifier = LoggingNotifierDecorator(notifier)
        return PersistingNotifierDecorator(notifier, self._repo, self._clock)


class EmailNotifierCreator(NotifierCreator):
    def __init__(self, repository, clock: Clock, client: EmailClient) -> None:
        super().__init__(repository, clock)
        self._client = client

    def create_notifier(self) -> Notifier:
        return EmailNotifierAdapter(self._client)


class SmsNotifierCreator(NotifierCreator):
    def __init__(self, repository, clock: Clock, gateway: SmsGatewayClient) -> None:
        super().__init__(repository, clock)
        self._gateway = gateway

    def create_notifier(self) -> Notifier:
        return SmsNotifierAdapter(self._gateway)


class InAppNotifierCreator(NotifierCreator):
    def create_notifier(self) -> Notifier:
        return InAppNotifier()


class NotifierFactory:
    def __init__(self) -> None:
        self._creators: dict[NotificationChannel, NotifierCreator] = {}
        self._cache: dict[NotificationChannel, Notifier] = {}

    def register(self, channel: NotificationChannel, creator: NotifierCreator) -> None:
        self._creators[channel] = creator
        self._cache.pop(channel, None)

    def get(self, channel: NotificationChannel) -> Notifier:
        if channel not in self._cache:
            try:
                creator = self._creators[channel]
            except KeyError as exc:
                raise ValueError(f"No notifier registered for channel {channel}") from exc
            self._cache[channel] = creator.build()
        return self._cache[channel]
