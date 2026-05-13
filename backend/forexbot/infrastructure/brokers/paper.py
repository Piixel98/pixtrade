from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from decimal import Decimal
from uuid import uuid4

from forexbot.domain.calculations import ExchangeRateBook, ForexCalculator, standard_instrument
from forexbot.domain.entities import Account, Candle, Instrument, Order, Position, Quote, Trade
from forexbot.domain.enums import (
    OrderSide,
    OrderStatus,
    OrderType,
    PositionSide,
    PriceType,
    Timeframe,
)
from forexbot.domain.order_state import transition_order
from forexbot.domain.value_objects import Currency, Money, Price, Quantity, Symbol


class DuplicateClientOrderError(ValueError):
    """Raised when a client order id is submitted more than once."""


class PaperBroker:
    def __init__(
        self,
        account_currency: Currency | None = None,
        initial_balance: Decimal = Decimal("100000"),
        instruments: Sequence[Instrument] | None = None,
    ) -> None:
        self.account_currency = account_currency or Currency("USD")
        self.balance = Money(initial_balance, self.account_currency)
        self.instruments = {
            instrument.symbol: instrument for instrument in instruments or _default_instruments()
        }
        self.quotes: dict[Symbol, Quote] = {}
        self.candles: dict[tuple[Symbol, Timeframe], list[Candle]] = {}
        self.orders: dict[str, Order] = {}
        self.positions: dict[str, Position] = {}
        self.client_order_ids: set[str] = set()

    def seed_quote(self, quote: Quote) -> None:
        self.quotes[quote.symbol] = quote

    def seed_candles(self, candles: Sequence[Candle]) -> None:
        for candle in candles:
            self.candles.setdefault((candle.symbol, candle.timeframe), []).append(candle)
            self.seed_quote(
                Quote(
                    candle.symbol,
                    Price.of(candle.bid_close),
                    Price.of(candle.ask_close),
                    candle.timestamp,
                )
            )

    async def get_account(self) -> Account:
        margin_used = sum(
            (position.margin_used.amount for position in self.positions.values()), Decimal("0")
        )
        equity = self.balance.amount + self._floating_pnl()
        return Account(
            id="paper",
            currency=self.account_currency,
            balance=self.balance,
            equity=Money(equity, self.account_currency),
            margin_used=Money(margin_used, self.account_currency),
            margin_available=Money(equity - margin_used, self.account_currency),
            open_trade_count=len(self.positions),
            leverage=Decimal("30"),
        )

    async def get_positions(self) -> Sequence[Position]:
        return list(self.positions.values())

    async def get_open_orders(self) -> Sequence[Order]:
        return [
            order
            for order in self.orders.values()
            if order.status not in {OrderStatus.FILLED, OrderStatus.CANCELLED, OrderStatus.REJECTED}
        ]

    async def get_instruments(self) -> Sequence[Instrument]:
        return list(self.instruments.values())

    async def get_quote(self, symbol: Symbol) -> Quote:
        if symbol not in self.quotes:
            raise ValueError(f"No paper quote seeded for {symbol.value}")
        return self.quotes[symbol]

    async def get_candles(
        self,
        symbol: Symbol,
        timeframe: Timeframe,
        start: datetime,
        end: datetime,
        price_type: PriceType,
    ) -> Sequence[Candle]:
        del price_type
        return [
            candle
            for candle in self.candles.get((symbol, timeframe), [])
            if start <= candle.timestamp <= end
        ]

    async def place_market_order(
        self,
        symbol: Symbol,
        side: str,
        quantity: Quantity,
        client_order_id: str | None = None,
    ) -> Order:
        self._check_client_order_id(client_order_id)
        parsed_side = OrderSide(side)
        order = Order(
            symbol=symbol,
            side=parsed_side,
            order_type=OrderType.MARKET,
            quantity=quantity,
            client_order_id=client_order_id,
            created_at=datetime.now().astimezone(),
        )
        transition_order(order, OrderStatus.SUBMITTED)
        transition_order(order, OrderStatus.ACCEPTED)
        await self._fill_order(order)
        self.orders[str(order.id)] = order
        return order

    async def place_limit_order(
        self, symbol: Symbol, side: str, quantity: Quantity, price: Price
    ) -> Order:
        return self._store_pending_order(symbol, side, quantity, OrderType.LIMIT, limit_price=price)

    async def place_stop_order(
        self, symbol: Symbol, side: str, quantity: Quantity, price: Price
    ) -> Order:
        return self._store_pending_order(symbol, side, quantity, OrderType.STOP, stop_price=price)

    async def place_stop_loss(self, position_id: str, price: Price) -> Order:
        position = self.positions[position_id]
        position.stop_loss = price
        return self._store_pending_order(
            position.symbol,
            _opposite(position.side),
            position.quantity,
            OrderType.STOP_LOSS,
            stop_price=price,
        )

    async def place_take_profit(self, position_id: str, price: Price) -> Order:
        position = self.positions[position_id]
        position.take_profit = price
        return self._store_pending_order(
            position.symbol,
            _opposite(position.side),
            position.quantity,
            OrderType.TAKE_PROFIT,
            limit_price=price,
        )

    async def modify_order(self, order_id: str, **changes: object) -> Order:
        order = self.orders[order_id]
        if "limit_price" in changes and changes["limit_price"] is not None:
            order.limit_price = Price.of(str(changes["limit_price"]))
        if "stop_price" in changes and changes["stop_price"] is not None:
            order.stop_price = Price.of(str(changes["stop_price"]))
        return order

    async def cancel_order(self, order_id: str) -> Order:
        order = self.orders[order_id]
        transition_order(order, OrderStatus.CANCELLED)
        return order

    async def close_position(self, position_id: str, quantity: Quantity | None = None) -> Trade:
        position = self.positions[position_id]
        close_quantity = quantity or position.quantity
        quote = await self.get_quote(position.symbol)
        side = OrderSide.BUY if position.side == PositionSide.LONG else OrderSide.SELL
        calculator = self._calculator(quote)
        exit_price = calculator.bid_ask_execution_price(quote, side, is_entry=False)
        pnl = calculator.price_pnl(
            position.symbol, side, position.average_price.value, exit_price, close_quantity
        )
        self.balance = Money(self.balance.amount + pnl.amount, self.account_currency)
        trade = Trade(
            order_id=uuid4(),
            symbol=position.symbol,
            side=side,
            quantity=close_quantity,
            price=Price.of(exit_price),
            realized_pnl=pnl,
            commission=Money.of("0", self.account_currency),
            spread_cost=calculator.spread_cost(
                self.instruments[position.symbol], quote, close_quantity
            ),
            slippage_cost=Money.of("0", self.account_currency),
            swap=Money.of("0", self.account_currency),
            timestamp=quote.timestamp,
            strategy_id=position.strategy_id,
        )
        if close_quantity.units >= position.quantity.units:
            self.positions.pop(position_id)
        else:
            position.quantity = Quantity.units_of(position.quantity.units - close_quantity.units)
        return trade

    async def close_all_positions(self) -> Sequence[Trade]:
        trades = []
        for position_id in list(self.positions):
            trades.append(await self.close_position(position_id))
        return trades

    async def health_check(self) -> bool:
        return True

    async def _fill_order(self, order: Order) -> None:
        quote = await self.get_quote(order.symbol)
        calculator = self._calculator(quote)
        entry_price = calculator.bid_ask_execution_price(quote, order.side, is_entry=True)
        margin = calculator.margin_required(
            self.instruments[order.symbol], order.quantity, entry_price
        )
        account = await self.get_account()
        if margin.amount > account.margin_available.amount:
            transition_order(order, OrderStatus.REJECTED, "insufficient_margin")
            return
        order.filled_price = Price.of(entry_price)
        order.filled_units = order.quantity.units
        transition_order(order, OrderStatus.FILLED)
        position = Position(
            symbol=order.symbol,
            side=PositionSide.LONG if order.side == OrderSide.BUY else PositionSide.SHORT,
            quantity=order.quantity,
            average_price=Price.of(entry_price),
            unrealized_pnl=Money.of("0", self.account_currency),
            margin_used=margin,
            strategy_id=order.strategy_id,
        )
        self.positions[str(position.id)] = position

    def _store_pending_order(
        self,
        symbol: Symbol,
        side: str,
        quantity: Quantity,
        order_type: OrderType,
        limit_price: Price | None = None,
        stop_price: Price | None = None,
    ) -> Order:
        order = Order(
            symbol=symbol,
            side=OrderSide(side),
            order_type=order_type,
            quantity=quantity,
            limit_price=limit_price,
            stop_price=stop_price,
            created_at=datetime.now().astimezone(),
        )
        transition_order(order, OrderStatus.SUBMITTED)
        transition_order(order, OrderStatus.ACCEPTED)
        self.orders[str(order.id)] = order
        return order

    def _check_client_order_id(self, client_order_id: str | None) -> None:
        if client_order_id is None:
            return
        if client_order_id in self.client_order_ids:
            raise DuplicateClientOrderError(client_order_id)
        self.client_order_ids.add(client_order_id)

    def _calculator(self, quote: Quote) -> ForexCalculator:
        return ForexCalculator(
            self.account_currency,
            ExchangeRateBook(self.account_currency, {quote.symbol.value: quote}),
        )

    def _floating_pnl(self) -> Decimal:
        pnl = Decimal("0")
        for position in self.positions.values():
            quote = self.quotes.get(position.symbol)
            if quote is None:
                continue
            side = OrderSide.BUY if position.side == PositionSide.LONG else OrderSide.SELL
            exit_price = self._calculator(quote).bid_ask_execution_price(
                quote, side, is_entry=False
            )
            pnl += (
                self._calculator(quote)
                .price_pnl(
                    position.symbol,
                    side,
                    position.average_price.value,
                    exit_price,
                    position.quantity,
                )
                .amount
            )
        return pnl


def _default_instruments() -> list[Instrument]:
    return [
        standard_instrument(symbol)
        for symbol in ["EUR_USD", "GBP_USD", "USD_JPY", "EUR_JPY", "AUD_USD", "USD_CHF"]
    ]


def _opposite(side: PositionSide) -> str:
    return OrderSide.SELL.value if side == PositionSide.LONG else OrderSide.BUY.value
