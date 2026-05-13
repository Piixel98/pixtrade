from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta


class BrokerAdapterError(RuntimeError):
    """Raised when a broker adapter cannot complete an operation."""


class BrokerAdapterNotConfigured(BrokerAdapterError):
    """Raised when a broker adapter is missing required credentials or settings."""


@dataclass(slots=True)
class CircuitBreaker:
    failure_threshold: int = 3
    reset_after: timedelta = timedelta(seconds=30)
    failures: int = 0
    opened_at: datetime | None = None

    def before_call(self) -> None:
        if self.opened_at is None:
            return
        if datetime.now(UTC) - self.opened_at >= self.reset_after:
            self.failures = 0
            self.opened_at = None
            return
        raise BrokerAdapterError("broker_circuit_open")

    def record_success(self) -> None:
        self.failures = 0
        self.opened_at = None

    def record_failure(self) -> None:
        self.failures += 1
        if self.failures >= self.failure_threshold:
            self.opened_at = datetime.now(UTC)
