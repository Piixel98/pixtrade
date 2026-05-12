from datetime import UTC, datetime, timedelta
from decimal import Decimal

from forexbot.application.backtest import BacktestConfig, BacktestEngine
from forexbot.domain.calculations import standard_instrument
from forexbot.domain.entities import Candle, Quote
from forexbot.domain.enums import Timeframe
from forexbot.domain.value_objects import Currency, Price, Symbol
from forexbot.infrastructure.brokers.paper import PaperBroker
from forexbot.strategies.templates import (
    STRATEGY_REGISTRY,
    BaselineComparatorStrategy,
    EMAATRTrendStrategy,
)


class AppState:
    def __init__(self) -> None:
        self.paper_running = False
        self.live_running = False
        self.kill_switch = False
        self.backtests: dict[str, dict[str, object]] = {}
        self.paper_broker = PaperBroker()
        self._seed_paper()

    def _seed_paper(self) -> None:
        self.paper_broker.seed_quote(
            Quote(
                Symbol("EUR_USD"),
                Price.of("1.1000"),
                Price.of("1.1002"),
                datetime.now(UTC),
            )
        )

    def run_demo_backtest(
        self, strategy_name: str, symbol: str, timeframe: str, initial_balance: Decimal
    ) -> dict[str, object]:
        parsed_symbol = Symbol(symbol)
        instrument = standard_instrument(symbol)
        strategy_cls = STRATEGY_REGISTRY.get(strategy_name, BaselineComparatorStrategy)
        strategy = (
            strategy_cls()
            if strategy_cls is not EMAATRTrendStrategy
            else EMAATRTrendStrategy(fast_period=2, slow_period=3, atr_period=2)
        )
        candles = demo_candles(parsed_symbol, Timeframe(timeframe))
        result = BacktestEngine(
            {parsed_symbol: instrument},
            candles,
            strategy,
            BacktestConfig(account_currency=Currency("USD"), initial_balance=initial_balance),
        ).run()
        payload: dict[str, object] = {
            "id": result.run_id,
            "strategy": strategy_name,
            "symbol": symbol,
            "metrics": result.metrics,
            "trades": result.trades,
            "equity_curve": result.equity_curve,
            "drawdown_curve": result.drawdown_curve,
        }
        self.backtests[result.run_id] = payload
        return payload


app_state = AppState()


def demo_candles(symbol: Symbol, timeframe: Timeframe, count: int = 64) -> list[Candle]:
    candles = []
    base = Decimal("1.1000")
    for index in range(count):
        close = base + Decimal(index) / Decimal("10000")
        timestamp = datetime(2024, 1, 2, 0, tzinfo=UTC) + timedelta(minutes=index)
        candles.append(
            Candle(
                symbol=symbol,
                timeframe=timeframe,
                timestamp=timestamp,
                bid_open=close,
                bid_high=close + Decimal("0.0003"),
                bid_low=close - Decimal("0.0002"),
                bid_close=close,
                ask_open=close + Decimal("0.0002"),
                ask_high=close + Decimal("0.0005"),
                ask_low=close,
                ask_close=close + Decimal("0.0002"),
                volume=Decimal("100"),
            )
        )
    return candles
