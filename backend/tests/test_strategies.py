from datetime import UTC, datetime, timedelta
from decimal import Decimal

from forexbot.domain.entities import Candle
from forexbot.domain.enums import OrderSide, Timeframe
from forexbot.domain.value_objects import Symbol
from forexbot.strategies.templates import (
    BaselineComparatorStrategy,
    DonchianChannelBreakoutStrategy,
)


def candle(index: int, close: Decimal) -> Candle:
    return Candle(
        symbol=Symbol("EUR_USD"),
        timeframe=Timeframe.H1,
        timestamp=datetime(2024, 1, 2, 7, tzinfo=UTC) + timedelta(hours=index),
        bid_open=close,
        bid_high=close,
        bid_low=close,
        bid_close=close,
        ask_open=close + Decimal("0.0002"),
        ask_high=close + Decimal("0.0002"),
        ask_low=close + Decimal("0.0002"),
        ask_close=close + Decimal("0.0002"),
        volume=Decimal("1"),
    )


def test_donchian_breakout_emits_buy_signal() -> None:
    history = [candle(i, Decimal("1.1000") + Decimal(i) / Decimal("10000")) for i in range(20)]
    strategy = DonchianChannelBreakoutStrategy(lookback=20)

    signals = strategy.on_candle(candle(21, Decimal("1.1030")), history)

    assert signals[0].side == OrderSide.BUY


def test_baseline_only_emits_once() -> None:
    strategy = BaselineComparatorStrategy()

    first = strategy.on_candle(candle(1, Decimal("1.1000")), [])
    second = strategy.on_candle(candle(2, Decimal("1.1001")), [])

    assert first
    assert second == []
