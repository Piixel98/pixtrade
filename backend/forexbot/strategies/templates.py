from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

from forexbot.application.backtest import BacktestStrategy, StrategySignal
from forexbot.domain.entities import Candle
from forexbot.domain.enums import OrderSide
from forexbot.domain.value_objects import Quantity
from forexbot.strategies.indicators import atr, ema, highest, lowest, standard_deviation


@dataclass(slots=True)
class EMAATRTrendStrategy(BacktestStrategy):
    name: str = "ema_atr_trend"
    fast_period: int = 12
    slow_period: int = 26
    atr_period: int = 14
    atr_stop_multiple: Decimal = Decimal("2")
    units: Decimal = Decimal("10000")

    @property
    def warmup_candles(self) -> int:
        return max(self.slow_period, self.atr_period) + 1

    def on_candle(self, candle: Candle, history: Sequence[Candle]) -> Sequence[StrategySignal]:
        closes = [item.mid_close for item in history]
        if len(closes) < self.warmup_candles:
            return []
        fast = ema(closes, self.fast_period)
        slow = ema(closes, self.slow_period)
        stop_distance = atr(history, self.atr_period) * self.atr_stop_multiple
        side = OrderSide.BUY if fast > slow else OrderSide.SELL
        stop = (
            candle.bid_close - stop_distance
            if side == OrderSide.BUY
            else candle.ask_close + stop_distance
        )
        return [
            StrategySignal(
                candle.symbol,
                side,
                Quantity.units_of(self.units),
                stop_loss=stop,
                strategy_id=self.name,
            )
        ]


@dataclass(slots=True)
class DonchianChannelBreakoutStrategy(BacktestStrategy):
    name: str = "donchian_breakout"
    lookback: int = 20
    units: Decimal = Decimal("10000")

    @property
    def warmup_candles(self) -> int:
        return self.lookback

    def on_candle(self, candle: Candle, history: Sequence[Candle]) -> Sequence[StrategySignal]:
        if len(history) < self.lookback:
            return []
        if candle.bid_close > highest(history, self.lookback):
            return [
                StrategySignal(
                    candle.symbol,
                    OrderSide.BUY,
                    Quantity.units_of(self.units),
                    strategy_id=self.name,
                )
            ]
        if candle.ask_close < lowest(history, self.lookback):
            return [
                StrategySignal(
                    candle.symbol,
                    OrderSide.SELL,
                    Quantity.units_of(self.units),
                    strategy_id=self.name,
                )
            ]
        return []


@dataclass(slots=True)
class BollingerMeanReversionStrategy(BacktestStrategy):
    name: str = "bollinger_mean_reversion"
    period: int = 20
    deviation_multiple: Decimal = Decimal("2")
    units: Decimal = Decimal("10000")

    @property
    def warmup_candles(self) -> int:
        return self.period

    def on_candle(self, candle: Candle, history: Sequence[Candle]) -> Sequence[StrategySignal]:
        closes = [item.mid_close for item in history[-self.period :]]
        if len(closes) < self.period:
            return []
        mean = sum(closes, Decimal("0")) / Decimal(len(closes))
        band = standard_deviation(closes) * self.deviation_multiple
        if candle.mid_close < mean - band:
            return [
                StrategySignal(
                    candle.symbol,
                    OrderSide.BUY,
                    Quantity.units_of(self.units),
                    take_profit=mean,
                    strategy_id=self.name,
                )
            ]
        if candle.mid_close > mean + band:
            return [
                StrategySignal(
                    candle.symbol,
                    OrderSide.SELL,
                    Quantity.units_of(self.units),
                    take_profit=mean,
                    strategy_id=self.name,
                )
            ]
        return []


@dataclass(slots=True)
class LondonBreakoutStrategy(BacktestStrategy):
    name: str = "london_breakout"
    asian_range_lookback: int = 8
    units: Decimal = Decimal("10000")

    @property
    def warmup_candles(self) -> int:
        return self.asian_range_lookback

    def on_candle(self, candle: Candle, history: Sequence[Candle]) -> Sequence[StrategySignal]:
        if candle.timestamp.hour not in {7, 8, 9} or len(history) < self.asian_range_lookback:
            return []
        upper = highest(history, self.asian_range_lookback)
        lower = lowest(history, self.asian_range_lookback)
        if candle.bid_close > upper:
            return [
                StrategySignal(
                    candle.symbol,
                    OrderSide.BUY,
                    Quantity.units_of(self.units),
                    stop_loss=lower,
                    strategy_id=self.name,
                )
            ]
        if candle.ask_close < lower:
            return [
                StrategySignal(
                    candle.symbol,
                    OrderSide.SELL,
                    Quantity.units_of(self.units),
                    stop_loss=upper,
                    strategy_id=self.name,
                )
            ]
        return []


class VolatilityBreakoutStrategy(DonchianChannelBreakoutStrategy):
    name = "volatility_breakout"


@dataclass(slots=True)
class CarryAwareTrendStrategy(EMAATRTrendStrategy):
    name: str = "carry_aware_trend"
    positive_carry_side: OrderSide = OrderSide.BUY

    def on_candle(self, candle: Candle, history: Sequence[Candle]) -> Sequence[StrategySignal]:
        signals = list(super().on_candle(candle, history))
        if signals and signals[0].side != self.positive_carry_side:
            return []
        return signals


@dataclass(slots=True)
class EnsembleStrategy(BacktestStrategy):
    name: str = "ensemble"
    strategies: Sequence[BacktestStrategy] = ()

    @property
    def warmup_candles(self) -> int:
        return max((strategy.warmup_candles for strategy in self.strategies), default=0)

    def on_candle(self, candle: Candle, history: Sequence[Candle]) -> Sequence[StrategySignal]:
        votes: list[StrategySignal] = []
        for strategy in self.strategies:
            votes.extend(strategy.on_candle(candle, history))
        buy_votes = [vote for vote in votes if vote.side == OrderSide.BUY]
        sell_votes = [vote for vote in votes if vote.side == OrderSide.SELL]
        if len(buy_votes) > len(sell_votes):
            return [buy_votes[0]]
        if len(sell_votes) > len(buy_votes):
            return [sell_votes[0]]
        return []


@dataclass(slots=True)
class BaselineComparatorStrategy(BacktestStrategy):
    name: str = "baseline_buy_hold"
    side: OrderSide = OrderSide.BUY
    units: Decimal = Decimal("10000")
    emitted: bool = False

    def on_candle(self, candle: Candle, history: Sequence[Candle]) -> Sequence[StrategySignal]:
        del history
        if self.emitted:
            return []
        self.emitted = True
        return [
            StrategySignal(
                candle.symbol, self.side, Quantity.units_of(self.units), strategy_id=self.name
            )
        ]


STRATEGY_REGISTRY: dict[str, type[BacktestStrategy]] = {
    "ema_atr_trend": EMAATRTrendStrategy,
    "donchian_breakout": DonchianChannelBreakoutStrategy,
    "bollinger_mean_reversion": BollingerMeanReversionStrategy,
    "london_breakout": LondonBreakoutStrategy,
    "volatility_breakout": VolatilityBreakoutStrategy,
    "carry_aware_trend": CarryAwareTrendStrategy,
    "baseline_buy_hold": BaselineComparatorStrategy,
}
