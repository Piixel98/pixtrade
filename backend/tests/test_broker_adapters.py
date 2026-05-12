from decimal import Decimal

import httpx
import pytest
import respx
from pydantic import SecretStr

from forexbot.config.settings import Settings
from forexbot.domain.value_objects import Symbol
from forexbot.infrastructure.brokers.base import BrokerAdapterNotConfigured
from forexbot.infrastructure.brokers.oanda import OandaBroker


def oanda_settings() -> Settings:
    return Settings(
        oanda_account_id="account",
        oanda_api_token=SecretStr("token"),
        oanda_api_url="https://example.test/v3",
    )


def test_oanda_requires_credentials() -> None:
    with pytest.raises(BrokerAdapterNotConfigured):
        OandaBroker(Settings(oanda_account_id=None, oanda_api_token=None))


@pytest.mark.asyncio
@respx.mock
async def test_oanda_get_quote_maps_bid_ask() -> None:
    respx.get("https://example.test/v3/accounts/account/pricing").mock(
        return_value=httpx.Response(
            200,
            json={
                "prices": [
                    {
                        "instrument": "EUR_USD",
                        "time": "2024-01-02T12:00:00Z",
                        "bids": [{"price": "1.1000"}],
                        "asks": [{"price": "1.1002"}],
                    }
                ]
            },
        )
    )
    broker = OandaBroker(oanda_settings())

    quote = await broker.get_quote(Symbol("EUR_USD"))

    assert quote.bid.value == Decimal("1.1000")
    assert quote.ask.value == Decimal("1.1002")
