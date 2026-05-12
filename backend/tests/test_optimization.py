from datetime import UTC, datetime, timedelta
from decimal import Decimal

from forexbot.application.backtest import BacktestStrategy, StrategySignal
from forexbot.application.optimization import grid_search, monte_carlo_drawdown, random_search
from forexbot.domain.calculations import standard_instrument
from forexbot.domain.entities import Candle
from forexbot.domain.enums import OrderSide, Timeframe
from forexbot.domain.value_objects import Quantity, Symbol


class ParamStrategy(BacktestStrategy):
    name = "param"

    def __init__(self, side: OrderSide) -> None:
        self.side = side
        self.emitted = False

    def on_candle(self, candle: Candle, history):
        del history
        if self.emitted:
            return []
        self.emitted = True
        return [StrategySignal(candle.symbol, self.side, Quantity.units_of(1000))]


def candles() -> list[Candle]:
    result = []
    for index in range(3):
        close = Decimal("1.1000") + Decimal(index) / Decimal("1000")
        result.append(
            Candle(
                symbol=Symbol("EUR_USD"),
                timeframe=Timeframe.M1,
                timestamp=datetime(2024, 1, 2, 12, tzinfo=UTC) + timedelta(minutes=index),
                bid_open=close,
                bid_high=close,
                bid_low=close,
                bid_close=close,
                ask_open=close + Decimal("0.0002"),
                ask_high=close + Decimal("0.0002"),
                ask_low=close + Decimal("0.0002"),
                ask_close=close + Decimal("0.0002"),
            )
        )
    return result


def test_grid_search_ranks_candidates() -> None:
    results = grid_search(
        {"side": [OrderSide.BUY, OrderSide.SELL]},
        lambda params: ParamStrategy(params["side"]),
        {Symbol("EUR_USD"): standard_instrument("EUR_USD")},
        candles(),
    )

    assert results[0].parameters["side"] == OrderSide.BUY


def test_random_search_is_seeded() -> None:
    first = random_search(
        {"side": [OrderSide.BUY, OrderSide.SELL]},
        3,
        7,
        lambda params: ParamStrategy(params["side"]),
        {Symbol("EUR_USD"): standard_instrument("EUR_USD")},
        candles(),
    )
    second = random_search(
        {"side": [OrderSide.BUY, OrderSide.SELL]},
        3,
        7,
        lambda params: ParamStrategy(params["side"]),
        {Symbol("EUR_USD"): standard_instrument("EUR_USD")},
        candles(),
    )

    assert [item.parameters for item in first] == [item.parameters for item in second]


def test_monte_carlo_drawdown_estimate() -> None:
    drawdown = monte_carlo_drawdown([Decimal("0.01"), Decimal("-0.02"), Decimal("0.03")], 50, 1)

    assert drawdown <= 0
