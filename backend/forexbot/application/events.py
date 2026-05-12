from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import uuid4


@dataclass(frozen=True, slots=True)
class AuditEvent:
    id: str
    kind: str
    source: str
    message: str
    correlation_id: str
    timestamp: datetime


class InMemoryEventBus:
    def __init__(self) -> None:
        self.events: list[AuditEvent] = []
        self.subscriptions: dict[str, list[AuditEvent]] = defaultdict(list)

    async def publish(self, topic: str, payload: dict[str, object]) -> None:
        event = AuditEvent(
            id=str(uuid4()),
            kind=topic,
            source=str(payload.get("source", "system")),
            message=str(payload.get("message", "")),
            correlation_id=str(payload.get("correlation_id", "")),
            timestamp=datetime.now(UTC),
        )
        self.events.append(event)
        self.subscriptions[topic].append(event)

    async def subscribe(self, topic: str) -> list[AuditEvent]:
        return list(self.subscriptions[topic])


event_bus = InMemoryEventBus()
