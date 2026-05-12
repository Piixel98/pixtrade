from collections.abc import Sequence
from datetime import UTC, datetime
from decimal import Decimal

from forexbot.application.backtest import (
    BacktestConfig,
    BacktestEngine,
    BacktestStrategy,
    StrategySignal,
)
from forexbot.domain.calculations import standard_instrument
from forexbot.domain.entities import Candle
from forexbot.domain.enums import OrderSide, Timeframe
from forexbot.domain.value_objects import Currency, Quantity, Symbol


def make_candle(
    idx: int, bid: str, ask: str, low: str | None = None, high: str | None = None
) -> Candle:
    bid_dec = Decimal(bid)
    ask_dec = Decimal(ask)
    return Candle(
        symbol=Symbol("EUR_USD"),
        timeframe=Timeframe.M1,
        timestamp=datetime(2024, 1, 2, 12, idx, tzinfo=UTC),
        bid_open=bid_dec,
        bid_high=Decimal(high or bid),
        bid_low=Decimal(low or bid),
        bid_close=bid_dec,
        ask_open=ask_dec,
        ask_high=Decimal(high or ask) + Decimal("0.0002"),
        ask_low=Decimal(low or ask) + Decimal("0.0002"),
        ask_close=ask_dec,
        volume=Decimal("1"),
    )


class OneShotStrategy(BacktestStrategy):
    name = "one_shot"

    def __init__(self, signal: StrategySignal) -> None:
        self.signal = signal
        self.called = False
        self.history_lengths: list[int] = []

    def on_candle(self, candle: Candle, history: Sequence[Candle]) -> Sequence[StrategySignal]:
        del candle
        self.history_lengths.append(len(history))
        if self.called:
            return []
        self.called = True
        return [self.signal]


def test_backtest_executes_long_entry_on_ask_and_exit_on_bid() -> None:
    strategy = OneShotStrategy(
        StrategySignal(Symbol("EUR_USD"), OrderSide.BUY, Quantity.units_of(100_000))
    )
    engine = BacktestEngine(
        {Symbol("EUR_USD"): standard_instrument("EUR_USD")},
        [make_candle(0, "1.1000", "1.1002"), make_candle(1, "1.1010", "1.1012")],
        strategy,
        BacktestConfig(
            account_currency=Currency("USD"),
            commission_per_million=Decimal("0"),
            slippage_pips=Decimal("0"),
        ),
    )

    result = engine.run()

    assert result.trades[0].realized_pnl.amount == Decimal("80.0000")
    assert result.trades[0].spread_cost.amount == Decimal("20.0000")


def test_backtest_rejects_insufficient_margin() -> None:
    strategy = OneShotStrategy(
        StrategySignal(Symbol("EUR_USD"), OrderSide.BUY, Quantity.units_of(10_000_000))
    )
    engine = BacktestEngine(
        {Symbol("EUR_USD"): standard_instrument("EUR_USD", "0.05")},
        [make_candle(0, "1.1000", "1.1002"), make_candle(1, "1.1010", "1.1012")],
        strategy,
        BacktestConfig(initial_balance=Decimal("1000")),
    )

    result = engine.run()

    assert result.trades == []
    assert result.rejected_orders


def test_stop_loss_executes_on_bid_for_long() -> None:
    strategy = OneShotStrategy(
        StrategySignal(
            Symbol("EUR_USD"),
            OrderSide.BUY,
            Quantity.units_of(100_000),
            stop_loss=Decimal("1.0990"),
        )
    )
    engine = BacktestEngine(
        {Symbol("EUR_USD"): standard_instrument("EUR_USD")},
        [
            make_candle(0, "1.1000", "1.1002"),
            make_candle(1, "1.0988", "1.0990", low="1.0988"),
        ],
        strategy,
        BacktestConfig(commission_per_million=Decimal("0"), slippage_pips=Decimal("0")),
    )

    result = engine.run()

    assert result.trades[0].price.value == Decimal("1.0990")
    assert result.trades[0].realized_pnl.amount == Decimal("-120.0000")


def test_strategy_receives_only_past_history() -> None:
    strategy = OneShotStrategy(
        StrategySignal(Symbol("EUR_USD"), OrderSide.SELL, Quantity.units_of(1000))
    )
    engine = BacktestEngine(
        {Symbol("EUR_USD"): standard_instrument("EUR_USD")},
        [make_candle(0, "1.1000", "1.1002"), make_candle(1, "1.1010", "1.1012")],
        strategy,
        BacktestConfig(warmup_candles=1),
    )

    engine.run()

    assert strategy.history_lengths == [1]
