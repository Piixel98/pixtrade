from dataclasses import dataclass

from forexbot.config.settings import Settings
from forexbot.infrastructure.brokers.base import BrokerAdapterNotConfigured


@dataclass(slots=True)
class IBKRBroker:
    settings: Settings

    def __post_init__(self) -> None:
        if self.settings.ibkr_port <= 0:
            raise BrokerAdapterNotConfigured("IBKR port must be configured")

    async def health_check(self) -> bool:
        return bool(self.settings.ibkr_host and self.settings.ibkr_port)
