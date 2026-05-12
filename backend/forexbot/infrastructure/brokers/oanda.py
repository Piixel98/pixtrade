from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from decimal import Decimal
from typing import Any

import httpx
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from forexbot.config.settings import Settings
from forexbot.domain.calculations import standard_instrument
from forexbot.domain.entities import Account, Candle, Instrument, Order, Position, Quote, Trade
from forexbot.domain.enums import (
    OrderSide,
    OrderStatus,
    OrderType,
    PositionSide,
    PriceType,
    Timeframe,
)
from forexbot.domain.value_objects import Currency, Money, Price, Quantity, Symbol
from forexbot.infrastructure.brokers.base import (
    BrokerAdapterError,
    BrokerAdapterNotConfigured,
    CircuitBreaker,
)


class OandaBroker:
    def __init__(self, settings: Settings, client: httpx.AsyncClient | None = None) -> None:
        if not settings.oanda_account_id or not settings.oanda_api_token:
            raise BrokerAdapterNotConfigured("OANDA account id and token are required")
        self.settings = settings
        self.account_id = settings.oanda_account_id
        token = settings.oanda_api_token.get_secret_value()
        self.client = client or httpx.AsyncClient(
            base_url=settings.oanda_api_url,
            headers={"Authorization": f"Bearer {token}"},
            timeout=settings.request_timeout_seconds,
        )
        self.breaker = CircuitBreaker()

    async def get_account(self) -> Account:
        data = await self._request("GET", f"/accounts/{self.account_id}/summary")
        account = data["account"]
        currency = Currency(account["currency"])
        return Account(
            id=self.account_id,
            currency=currency,
            balance=Money.of(account["balance"], currency),
            equity=Money.of(account["NAV"], currency),
            margin_used=Money.of(account["marginUsed"], currency),
            margin_available=Money.of(account["marginAvailable"], currency),
            open_trade_count=int(account.get("openTradeCount", 0)),
            leverage=Decimal("1") / Decimal(account.get("marginRate", "0.033333")),
        )

    async def get_positions(self) -> Sequence[Position]:
        data = await self._request("GET", f"/accounts/{self.account_id}/openPositions")
        return [
            Position(
                symbol=Symbol(item["instrument"]),
                side=_position_side(item),
                quantity=Quantity.units_of(
                    abs(Decimal(item["long"]["units"]) + Decimal(item["short"]["units"]))
                ),
                average_price=Price.of(
                    item["long"]["averagePrice"] or item["short"]["averagePrice"] or "1"
                ),
                unrealized_pnl=Money.of(item["unrealizedPL"], (await self.get_account()).currency),
                margin_used=Money.of("0", (await self.get_account()).currency),
            )
            for item in data.get("positions", [])
        ]

    async def get_open_orders(self) -> Sequence[Order]:
        data = await self._request("GET", f"/accounts/{self.account_id}/pendingOrders")
        return [
            Order(
                symbol=Symbol(item["instrument"]),
                side=OrderSide.BUY if Decimal(item.get("units", "0")) > 0 else OrderSide.SELL,
                order_type=OrderType(item["type"].lower()),
                quantity=Quantity.units_of(abs(Decimal(item.get("units", "0")))),
                id=item["id"],
                status=OrderStatus.ACCEPTED,
            )
            for item in data.get("orders", [])
        ]

    async def get_instruments(self) -> Sequence[Instrument]:
        data = await self._request("GET", f"/accounts/{self.account_id}/instruments")
        return [
            standard_instrument(item["name"], Decimal(item.get("marginRate", "0.033333")))
            for item in data.get("instruments", [])
        ]

    async def get_quote(self, symbol: Symbol) -> Quote:
        params = {"instruments": symbol.value}
        data = await self._request("GET", f"/accounts/{self.account_id}/pricing", params=params)
        price = data["prices"][0]
        return Quote(
            symbol,
            Price.of(price["bids"][0]["price"]),
            Price.of(price["asks"][0]["price"]),
            datetime.fromisoformat(price["time"].replace("Z", "+00:00")),
        )

    async def get_candles(
        self,
        symbol: Symbol,
        timeframe: Timeframe,
        start: datetime,
        end: datetime,
        price_type: PriceType,
    ) -> Sequence[Candle]:
        params = {
            "from": start.isoformat(),
            "to": end.isoformat(),
            "granularity": _granularity(timeframe),
            "price": {"bid": "B", "ask": "A", "mid": "BA"}[price_type.value],
        }
        data = await self._request("GET", f"/instruments/{symbol.value}/candles", params=params)
        candles: list[Candle] = []
        for item in data.get("candles", []):
            if not item.get("complete", True):
                continue
            bid = item.get("bid") or item["mid"]
            ask = item.get("ask") or item["mid"]
            candles.append(
                Candle(
                    symbol=symbol,
                    timeframe=timeframe,
                    timestamp=datetime.fromisoformat(item["time"].replace("Z", "+00:00")),
                    bid_open=Decimal(bid["o"]),
                    bid_high=Decimal(bid["h"]),
                    bid_low=Decimal(bid["l"]),
                    bid_close=Decimal(bid["c"]),
                    ask_open=Decimal(ask["o"]),
                    ask_high=Decimal(ask["h"]),
                    ask_low=Decimal(ask["l"]),
                    ask_close=Decimal(ask["c"]),
                    volume=Decimal(str(item.get("volume", "0"))),
                )
            )
        return candles

    async def place_market_order(self, symbol: Symbol, side: str, quantity: Quantity) -> Order:
        units = quantity.units if OrderSide(side) == OrderSide.BUY else -quantity.units
        payload = {"order": {"type": "MARKET", "instrument": symbol.value, "units": str(units)}}
        data = await self._request("POST", f"/accounts/{self.account_id}/orders", json=payload)
        transaction = data.get("orderFillTransaction") or data.get("orderCreateTransaction")
        transaction_id = transaction.get("id") if isinstance(transaction, dict) else None
        return Order(
            symbol=symbol,
            side=OrderSide(side),
            order_type=OrderType.MARKET,
            quantity=quantity,
            status=OrderStatus.FILLED if "orderFillTransaction" in data else OrderStatus.ACCEPTED,
            client_order_id=str(transaction_id) if transaction_id is not None else None,
        )

    async def place_limit_order(
        self, symbol: Symbol, side: str, quantity: Quantity, price: Price
    ) -> Order:
        return await self._pending_order(symbol, side, quantity, OrderType.LIMIT, price)

    async def place_stop_order(
        self, symbol: Symbol, side: str, quantity: Quantity, price: Price
    ) -> Order:
        return await self._pending_order(symbol, side, quantity, OrderType.STOP, price)

    async def place_stop_loss(self, position_id: str, price: Price) -> Order:
        raise BrokerAdapterError(
            f"OANDA stop loss requires trade id mapping, got {position_id}:{price.value}"
        )

    async def place_take_profit(self, position_id: str, price: Price) -> Order:
        raise BrokerAdapterError(
            f"OANDA take profit requires trade id mapping, got {position_id}:{price.value}"
        )

    async def modify_order(self, order_id: str, **changes: object) -> Order:
        await self._request("PUT", f"/accounts/{self.account_id}/orders/{order_id}", json=changes)
        return (await self.get_open_orders())[0]

    async def cancel_order(self, order_id: str) -> Order:
        data = await self._request("PUT", f"/accounts/{self.account_id}/orders/{order_id}/cancel")
        transaction = data["orderCancelTransaction"]
        return Order(
            symbol=Symbol(transaction.get("instrument", "EUR_USD")),
            side=OrderSide.BUY,
            order_type=OrderType.MARKET,
            quantity=Quantity.units_of(1),
            status=OrderStatus.CANCELLED,
            client_order_id=str(transaction["id"]),
        )

    async def close_position(self, position_id: str, quantity: Quantity | None = None) -> Trade:
        del quantity
        raise BrokerAdapterError(
            f"OANDA close position requires instrument-side mapping, got {position_id}"
        )

    async def close_all_positions(self) -> Sequence[Trade]:
        trades: list[Trade] = []
        for position in await self.get_positions():
            trades.append(await self.close_position(str(position.id)))
        return trades

    async def health_check(self) -> bool:
        try:
            await self.get_account()
        except BrokerAdapterError:
            return False
        return True

    async def _pending_order(
        self, symbol: Symbol, side: str, quantity: Quantity, order_type: OrderType, price: Price
    ) -> Order:
        units = quantity.units if OrderSide(side) == OrderSide.BUY else -quantity.units
        payload = {
            "order": {
                "type": order_type.value.upper(),
                "instrument": symbol.value,
                "units": str(units),
                "price": str(price.value),
            }
        }
        data = await self._request("POST", f"/accounts/{self.account_id}/orders", json=payload)
        transaction = data["orderCreateTransaction"]
        return Order(
            symbol=symbol,
            side=OrderSide(side),
            order_type=order_type,
            quantity=quantity,
            status=OrderStatus.ACCEPTED,
            client_order_id=str(transaction["id"]),
        )

    @retry(
        retry=retry_if_exception_type(httpx.HTTPError),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=0.2, max=2),
        reraise=True,
    )
    async def _request(self, method: str, url: str, **kwargs: Any) -> dict[str, Any]:
        self.breaker.before_call()
        try:
            response = await self.client.request(method, url, **kwargs)
            response.raise_for_status()
            self.breaker.record_success()
            result = response.json()
            if not isinstance(result, dict):
                raise BrokerAdapterError("OANDA returned non-object JSON")
            return result
        except httpx.HTTPError as exc:
            self.breaker.record_failure()
            raise BrokerAdapterError("OANDA request failed") from exc


def _granularity(timeframe: Timeframe) -> str:
    return {
        Timeframe.M1: "M1",
        Timeframe.M5: "M5",
        Timeframe.M15: "M15",
        Timeframe.M30: "M30",
        Timeframe.H1: "H1",
        Timeframe.H4: "H4",
        Timeframe.D: "D",
    }[timeframe]


def _position_side(item: dict[str, Any]) -> PositionSide:
    long_units = Decimal(item["long"]["units"])
    short_units = Decimal(item["short"]["units"])
    if long_units > abs(short_units):
        return PositionSide.LONG
    if short_units < 0:
        return PositionSide.SHORT
    return PositionSide.FLAT
