from __future__ import annotations

from collections.abc import Sequence
from decimal import Decimal

from forexbot.domain.entities import Candle


def ema(values: Sequence[Decimal], period: int) -> Decimal:
    if not values:
        return Decimal("0")
    alpha = Decimal("2") / Decimal(period + 1)
    result = values[0]
    for value in values[1:]:
        result = value * alpha + result * (Decimal("1") - alpha)
    return result


def atr(candles: Sequence[Candle], period: int) -> Decimal:
    if len(candles) < 2:
        return Decimal("0")
    ranges = []
    previous_close = candles[0].mid_close
    for candle in candles[1:]:
        high = (candle.bid_high + candle.ask_high) / Decimal("2")
        low = (candle.bid_low + candle.ask_low) / Decimal("2")
        ranges.append(max(high - low, abs(high - previous_close), abs(low - previous_close)))
        previous_close = candle.mid_close
    selected = ranges[-period:]
    return sum(selected, Decimal("0")) / Decimal(len(selected)) if selected else Decimal("0")


def highest(candles: Sequence[Candle], period: int) -> Decimal:
    return max(candle.bid_high for candle in candles[-period:])


def lowest(candles: Sequence[Candle], period: int) -> Decimal:
    return min(candle.bid_low for candle in candles[-period:])


def standard_deviation(values: Sequence[Decimal]) -> Decimal:
    if not values:
        return Decimal("0")
    mean = sum(values, Decimal("0")) / Decimal(len(values))
    variance = sum(((value - mean) ** 2 for value in values), Decimal("0")) / Decimal(len(values))
    return Decimal(str(float(variance) ** 0.5))
