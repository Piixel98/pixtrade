from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

from forexbot.domain.enums import OrderSide, OrderStatus, OrderType, PositionSide, Timeframe
from forexbot.domain.value_objects import Currency, Money, Price, Quantity, Symbol


@dataclass(frozen=True, slots=True)
class Instrument:
    symbol: Symbol
    pip_size: Decimal
    margin_rate: Decimal
    min_trade_units: Decimal = Decimal("1")
    lot_size: Decimal = Decimal("100000")

    @property
    def base_currency(self) -> Currency:
        return self.symbol.base_currency

    @property
    def quote_currency(self) -> Currency:
        return self.symbol.quote_currency

    @property
    def mini_lot_units(self) -> Decimal:
        return self.lot_size / Decimal("10")

    @property
    def micro_lot_units(self) -> Decimal:
        return self.lot_size / Decimal("100")


@dataclass(frozen=True, slots=True)
class Quote:
    symbol: Symbol
    bid: Price
    ask: Price
    timestamp: datetime

    @property
    def mid(self) -> Price:
        return Price.of((self.bid.value + self.ask.value) / Decimal("2"))

    @property
    def spread(self) -> Decimal:
        return self.ask.value - self.bid.value


@dataclass(frozen=True, slots=True)
class Candle:
    symbol: Symbol
    timeframe: Timeframe
    timestamp: datetime
    bid_open: Decimal
    bid_high: Decimal
    bid_low: Decimal
    bid_close: Decimal
    ask_open: Decimal
    ask_high: Decimal
    ask_low: Decimal
    ask_close: Decimal
    volume: Decimal = Decimal("0")

    @property
    def mid_close(self) -> Decimal:
        return (self.bid_close + self.ask_close) / Decimal("2")


@dataclass(slots=True)
class Order:
    symbol: Symbol
    side: OrderSide
    order_type: OrderType
    quantity: Quantity
    id: UUID = field(default_factory=uuid4)
    status: OrderStatus = OrderStatus.CREATED
    limit_price: Price | None = None
    stop_price: Price | None = None
    client_order_id: str | None = None
    strategy_id: str | None = None
    created_at: datetime | None = None
    filled_price: Price | None = None
    filled_units: Decimal = Decimal("0")
    reject_reason: str | None = None


@dataclass(frozen=True, slots=True)
class Trade:
    order_id: UUID
    symbol: Symbol
    side: OrderSide
    quantity: Quantity
    price: Price
    realized_pnl: Money
    commission: Money
    spread_cost: Money
    slippage_cost: Money
    swap: Money
    timestamp: datetime
    strategy_id: str | None = None


@dataclass(slots=True)
class Position:
    symbol: Symbol
    side: PositionSide
    quantity: Quantity
    average_price: Price
    unrealized_pnl: Money
    margin_used: Money
    id: UUID = field(default_factory=uuid4)
    stop_loss: Price | None = None
    take_profit: Price | None = None
    strategy_id: str | None = None


@dataclass(slots=True)
class Account:
    id: str
    currency: Currency
    balance: Money
    equity: Money
    margin_used: Money
    margin_available: Money
    open_trade_count: int
    leverage: Decimal

    @property
    def margin_level(self) -> Decimal:
        if self.margin_used.amount == 0:
            return Decimal("999999")
        return (self.equity.amount / self.margin_used.amount) * Decimal("100")
