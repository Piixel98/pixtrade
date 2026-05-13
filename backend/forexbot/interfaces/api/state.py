from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import cast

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
        self.lab_simulations: dict[str, dict[str, object]] = {}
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

    def create_lab_simulation(
        self,
        strategy_name: str,
        symbol: str,
        timeframe: str,
        initial_balance: Decimal,
        spread_pips: Decimal,
        slippage_pips: Decimal,
        commission_per_million: Decimal,
    ) -> dict[str, object]:
        parsed_symbol = Symbol(symbol)
        simulation_id = f"sim-{len(self.lab_simulations) + 1}"
        state: dict[str, object] = {
            "id": simulation_id,
            "mode": "lab",
            "status": "created",
            "strategy": strategy_name,
            "symbol": parsed_symbol.value,
            "timeframe": timeframe,
            "initial_balance": initial_balance,
            "spread_pips": spread_pips,
            "slippage_pips": slippage_pips,
            "commission_per_million": commission_per_million,
            "cursor": 0,
            "clock": None,
            "orders": [],
            "positions": [],
            "equity": initial_balance,
            "events": ["simulation_created"],
        }
        self.lab_simulations[simulation_id] = state
        return state

    def update_lab_status(self, simulation_id: str, status: str) -> dict[str, object]:
        simulation = self.lab_simulations[simulation_id]
        simulation["status"] = status
        events = cast(list[str], simulation["events"])
        simulation["events"] = [*events, f"status:{status}"]
        return simulation

    def step_lab(self, simulation_id: str, candles: int) -> dict[str, object]:
        simulation = self.lab_simulations[simulation_id]
        cursor = int(cast(int, simulation["cursor"])) + candles
        symbol = Symbol(str(simulation["symbol"]))
        timeframe = Timeframe(str(simulation["timeframe"]))
        candle_set = demo_candles(symbol, timeframe, max(cursor + 1, 64))
        current = candle_set[min(cursor, len(candle_set) - 1)]
        simulation["cursor"] = cursor
        simulation["clock"] = current.timestamp.isoformat()
        simulation["equity"] = Decimal(str(simulation["initial_balance"])) + Decimal(cursor)
        simulation["status"] = "running"
        events = cast(list[str], simulation["events"])
        simulation["events"] = [*events, f"stepped:{candles}"]
        return simulation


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
