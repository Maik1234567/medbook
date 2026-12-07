"""GoF Observer: шина подій.

Сервіси (Subject) лише публікують подію і нічого не знають про те, хто на неї
реагує. Слухачі (Observers) підписуються на потрібні типи подій. Так
бронювання не залежить від сповіщень і журналу аудиту (Low Coupling, OCP):
новий слухач додається без зміни коду бронювання.
"""
from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from collections import defaultdict
from typing import Callable, Union

from app.infrastructure.database import SingletonMeta

from .events import DomainEvent

log = logging.getLogger(__name__)


class EventSubscriber(ABC):
    """Інтерфейс спостерігача."""

    @abstractmethod
    def handle(self, event: DomainEvent) -> None: ...


Handler = Union[EventSubscriber, Callable[[DomainEvent], None]]


class EventBus(metaclass=SingletonMeta):
    """Єдина в застосунку шина подій (Singleton + Observer)."""

    def __init__(self) -> None:
        self._subscribers: dict[type, list[Handler]] = defaultdict(list)

    def subscribe(self, event_type: type, handler: Handler) -> None:
        self._subscribers[event_type].append(handler)

    def unsubscribe(self, event_type: type, handler: Handler) -> None:
        if handler in self._subscribers.get(event_type, []):
            self._subscribers[event_type].remove(handler)

    def clear(self) -> None:
        self._subscribers.clear()

    def publish(self, event: DomainEvent) -> None:
        # Підписка на базовий клас означає підписку на всі його підкласи
        for event_type in type(event).__mro__:
            for handler in list(self._subscribers.get(event_type, [])):
                try:
                    if isinstance(handler, EventSubscriber):
                        handler.handle(event)
                    else:
                        handler(event)
                except Exception:  # збій слухача не повинен зламати бізнес-операцію
                    log.exception("Event handler failed for %s", event.event_name())
