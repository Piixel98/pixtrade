from dataclasses import dataclass

from forexbot.config.settings import Settings
from forexbot.infrastructure.brokers.base import BrokerAdapterNotConfigured


@dataclass(slots=True)
class MT5Broker:
    settings: Settings

    def __post_init__(self) -> None:
        if not self.settings.mt5_login or not self.settings.mt5_server:
            raise BrokerAdapterNotConfigured("MT5 login and server are required")

    async def health_check(self) -> bool:
        return bool(self.settings.mt5_login and self.settings.mt5_server)
