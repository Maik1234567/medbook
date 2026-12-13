"""GoF Observer: event bus.

Services (Subjects) only publish an event and know nothing about who reacts
to it. Listeners (Observers) subscribe to the event types they need. This way
booking does not depend on notifications or the audit log (Low Coupling, OCP):
a new listener is added without changing the booking code.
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
    """Observer interface."""

    @abstractmethod
    def handle(self, event: DomainEvent) -> None: ...


Handler = Union[EventSubscriber, Callable[[DomainEvent], None]]


class EventBus(metaclass=SingletonMeta):
    """The application's single event bus (Singleton + Observer)."""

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
        for event_type in type(event).__mro__:
            for handler in list(self._subscribers.get(event_type, [])):
                try:
                    if isinstance(handler, EventSubscriber):
                        handler.handle(event)
                    else:
                        handler(event)
                except Exception:
                    log.exception("Event handler failed for %s", event.event_name())
