from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from uuid import uuid4

from forexbot.domain.calculations import ExchangeRateBook, ForexCalculator
from forexbot.domain.entities import Candle, Instrument, Quote, Trade
from forexbot.domain.enums import OrderSide
from forexbot.domain.value_objects import Currency, Money, Price, Quantity, Symbol


@dataclass(frozen=True, slots=True)
class StrategySignal:
    symbol: Symbol
    side: OrderSide
    quantity: Quantity
    stop_loss: Decimal | None = None
    take_profit: Decimal | None = None
    strategy_id: str = "default"


class BacktestStrategy(ABC):
    name: str

    @property
    def warmup_candles(self) -> int:
        return 0

    @abstractmethod
    def on_candle(self, candle: Candle, history: Sequence[Candle]) -> Sequence[StrategySignal]:
        """Return strategy signals for a fully closed candle."""


@dataclass(slots=True)
class BacktestPosition:
    symbol: Symbol
    side: OrderSide
    quantity: Quantity
    entry_price: Decimal
    entry_time: datetime
    margin_used: Money
    stop_loss: Decimal | None = None
    take_profit: Decimal | None = None
    strategy_id: str = "default"


@dataclass(slots=True)
class BacktestConfig:
    account_currency: Currency = field(default_factory=lambda: Currency("USD"))
    initial_balance: Decimal = Decimal("100000")
    commission_per_million: Decimal = Decimal("35")
    slippage_pips: Decimal = Decimal("0.1")
    swap_points_per_day: Decimal = Decimal("0")
    margin_call_level: Decimal = Decimal("100")
    stop_out_level: Decimal = Decimal("50")
    warmup_candles: int = 0


@dataclass(slots=True)
class BacktestResult:
    run_id: str
    started_at: datetime
    finished_at: datetime
    balance: Money
    equity_curve: list[tuple[datetime, Decimal]]
    drawdown_curve: list[tuple[datetime, Decimal]]
    trades: list[Trade]
    rejected_orders: list[str]
    metrics: dict[str, Decimal]


class BacktestEngine:
    def __init__(
        self,
        instruments: dict[Symbol, Instrument],
        candles: Iterable[Candle],
        strategy: BacktestStrategy,
        config: BacktestConfig | None = None,
    ) -> None:
        self.instruments = instruments
        self.candles = sorted(candles, key=lambda candle: candle.timestamp)
        self.strategy = strategy
        self.config = config or BacktestConfig()
        self.balance = Money(self.config.initial_balance, self.config.account_currency)
        self.positions: dict[Symbol, BacktestPosition] = {}
        self.trades: list[Trade] = []
        self.rejected_orders: list[str] = []
        self.equity_curve: list[tuple[datetime, Decimal]] = []
        self.drawdown_curve: list[tuple[datetime, Decimal]] = []

    def run(self) -> BacktestResult:
        if not self.candles:
            raise ValueError("Backtest requires at least one candle")
        started_at = self.candles[0].timestamp
        history_by_symbol: dict[Symbol, list[Candle]] = {}

        for index, candle in enumerate(self.candles):
            history = history_by_symbol.setdefault(candle.symbol, [])
            self._evaluate_protective_orders(candle)
            if index >= max(self.config.warmup_candles, self.strategy.warmup_candles):
                for signal in self.strategy.on_candle(candle, tuple(history)):
                    self._execute_signal(signal, candle)
            history.append(candle)
            equity = self._mark_to_market(candle)
            self.equity_curve.append((candle.timestamp, equity.amount))
            self.drawdown_curve.append((candle.timestamp, self._current_drawdown(equity.amount)))
            self._apply_margin_protection(candle, equity)

        for position in list(self.positions.values()):
            self._close_position(position, self.candles[-1], reason="end_of_backtest")

        finished_at = self.candles[-1].timestamp
        metrics = self._metrics()
        return BacktestResult(
            run_id=str(uuid4()),
            started_at=started_at,
            finished_at=finished_at,
            balance=self.balance,
            equity_curve=self.equity_curve,
            drawdown_curve=self.drawdown_curve,
            trades=self.trades,
            rejected_orders=self.rejected_orders,
            metrics=metrics,
        )

    def _execute_signal(self, signal: StrategySignal, candle: Candle) -> None:
        if signal.symbol in self.positions:
            self._close_position(self.positions[signal.symbol], candle, reason="signal_flip")
        instrument = self.instruments[signal.symbol]
        quote = self._quote_from_candle(candle)
        calculator = self._calculator(quote)
        entry_price = calculator.bid_ask_execution_price(quote, signal.side, is_entry=True)
        margin = calculator.margin_required(instrument, signal.quantity, entry_price)
        if margin.amount > self._margin_available().amount:
            self.rejected_orders.append(
                f"margin_rejected:{signal.symbol.value}:{candle.timestamp.isoformat()}"
            )
            return
        self.positions[signal.symbol] = BacktestPosition(
            symbol=signal.symbol,
            side=signal.side,
            quantity=signal.quantity,
            entry_price=entry_price,
            entry_time=candle.timestamp,
            margin_used=margin,
            stop_loss=signal.stop_loss,
            take_profit=signal.take_profit,
            strategy_id=signal.strategy_id,
        )

    def _evaluate_protective_orders(self, candle: Candle) -> None:
        position = self.positions.get(candle.symbol)
        if position is None:
            return
        if position.side == OrderSide.BUY:
            if position.stop_loss is not None and candle.bid_low <= position.stop_loss:
                self._close_position(
                    position, candle, forced_price=max(candle.bid_open, position.stop_loss)
                )
            elif position.take_profit is not None and candle.bid_high >= position.take_profit:
                self._close_position(
                    position, candle, forced_price=min(candle.bid_open, position.take_profit)
                )
        else:
            if position.stop_loss is not None and candle.ask_high >= position.stop_loss:
                self._close_position(
                    position, candle, forced_price=min(candle.ask_open, position.stop_loss)
                )
            elif position.take_profit is not None and candle.ask_low <= position.take_profit:
                self._close_position(
                    position, candle, forced_price=max(candle.ask_open, position.take_profit)
                )

    def _close_position(
        self,
        position: BacktestPosition,
        candle: Candle,
        reason: str = "protective_order",
        forced_price: Decimal | None = None,
    ) -> None:
        del reason
        instrument = self.instruments[position.symbol]
        quote = self._quote_from_candle(candle)
        calculator = self._calculator(quote)
        exit_price = forced_price or calculator.bid_ask_execution_price(
            quote, position.side, is_entry=False
        )
        gross_pnl = calculator.price_pnl(
            position.symbol, position.side, position.entry_price, exit_price, position.quantity
        )
        commission = calculator.commission_cost(
            instrument, position.quantity, self.config.commission_per_million * Decimal("2")
        )
        slippage = calculator.slippage_cost(
            instrument, self.config.slippage_pips * Decimal("2"), position.quantity
        )
        spread = calculator.spread_cost(instrument, quote, position.quantity)
        swap = calculator.swap_cost(
            instrument, position.quantity, self.config.swap_points_per_day, 0
        )
        realized = Money(
            gross_pnl.amount - commission.amount - slippage.amount - swap.amount,
            self.config.account_currency,
        )
        self.balance = Money(self.balance.amount + realized.amount, self.config.account_currency)
        self.trades.append(
            Trade(
                order_id=uuid4(),
                symbol=position.symbol,
                side=position.side,
                quantity=position.quantity,
                price=Price.of(exit_price),
                realized_pnl=realized,
                commission=commission,
                spread_cost=spread,
                slippage_cost=slippage,
                swap=swap,
                timestamp=candle.timestamp,
                strategy_id=position.strategy_id,
            )
        )
        self.positions.pop(position.symbol, None)

    def _mark_to_market(self, candle: Candle) -> Money:
        equity = self.balance.amount
        for position in self.positions.values():
            if position.symbol != candle.symbol:
                continue
            quote = self._quote_from_candle(candle)
            calculator = self._calculator(quote)
            exit_price = calculator.bid_ask_execution_price(quote, position.side, is_entry=False)
            equity += calculator.price_pnl(
                position.symbol, position.side, position.entry_price, exit_price, position.quantity
            ).amount
        return Money(equity, self.config.account_currency)

    def _apply_margin_protection(self, candle: Candle, equity: Money) -> None:
        used = sum(
            (position.margin_used.amount for position in self.positions.values()), Decimal("0")
        )
        if used == 0:
            return
        margin_level = (equity.amount / used) * Decimal("100")
        if margin_level <= self.config.stop_out_level:
            for position in list(self.positions.values()):
                self._close_position(position, candle, reason="stop_out")

    def _margin_available(self) -> Money:
        used = sum(
            (position.margin_used.amount for position in self.positions.values()), Decimal("0")
        )
        return Money(self.balance.amount - used, self.config.account_currency)

    def _current_drawdown(self, equity: Decimal) -> Decimal:
        peak = max((value for _, value in self.equity_curve), default=equity)
        if peak <= 0:
            return Decimal("0")
        return (equity - peak) / peak

    def _calculator(self, quote: Quote) -> ForexCalculator:
        return ForexCalculator(
            self.config.account_currency,
            ExchangeRateBook(self.config.account_currency, {quote.symbol.value: quote}),
        )

    @staticmethod
    def _quote_from_candle(candle: Candle) -> Quote:
        return Quote(
            candle.symbol, Price.of(candle.bid_close), Price.of(candle.ask_close), candle.timestamp
        )

    def _metrics(self) -> dict[str, Decimal]:
        pnl = [trade.realized_pnl.amount for trade in self.trades]
        wins = [value for value in pnl if value > 0]
        losses = [value for value in pnl if value < 0]
        gross_profit = sum(wins, Decimal("0"))
        gross_loss = abs(sum(losses, Decimal("0")))
        total_return = (
            self.balance.amount - self.config.initial_balance
        ) / self.config.initial_balance
        return {
            "total_return": total_return,
            "number_of_trades": Decimal(len(self.trades)),
            "win_rate": Decimal(len(wins)) / Decimal(len(pnl)) if pnl else Decimal("0"),
            "profit_factor": gross_profit / gross_loss if gross_loss else Decimal("0"),
            "max_drawdown": min((value for _, value in self.drawdown_curve), default=Decimal("0")),
            "spread_cost": sum((trade.spread_cost.amount for trade in self.trades), Decimal("0")),
            "slippage_cost": sum(
                (trade.slippage_cost.amount for trade in self.trades), Decimal("0")
            ),
            "commission_cost": sum(
                (trade.commission.amount for trade in self.trades), Decimal("0")
            ),
            "swap_cost": sum((trade.swap.amount for trade in self.trades), Decimal("0")),
        }
