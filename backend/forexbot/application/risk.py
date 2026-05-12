from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Protocol

from forexbot.domain.calculations import ForexCalculator
from forexbot.domain.entities import Account, Instrument, Position, Quote
from forexbot.domain.enums import OrderSide
from forexbot.domain.value_objects import Currency, Money, Quantity, Symbol


@dataclass(frozen=True, slots=True)
class RiskDecision:
    accepted: bool
    reason: str = "accepted"


@dataclass(frozen=True, slots=True)
class RiskContext:
    account: Account
    instrument: Instrument
    quote: Quote
    side: OrderSide
    quantity: Quantity
    timestamp: datetime
    positions: Sequence[Position] = field(default_factory=tuple)
    daily_pnl: Money | None = None
    weekly_pnl: Money | None = None
    current_drawdown: Decimal = Decimal("0")
    correlations: dict[tuple[str, str], Decimal] = field(default_factory=dict)
    read_only: bool = False
    global_kill_switch: bool = False


class RiskPolicy(Protocol):
    def evaluate(self, context: RiskContext) -> RiskDecision: ...


class RiskManager:
    def __init__(self, policies: Sequence[RiskPolicy]) -> None:
        self.policies = policies

    def evaluate(self, context: RiskContext) -> RiskDecision:
        for policy in self.policies:
            decision = policy.evaluate(context)
            if not decision.accepted:
                return decision
        return RiskDecision(True)


class FixedLotRiskPolicy:
    def __init__(self, lots: Decimal) -> None:
        self.lots = lots

    def size(self, instrument: Instrument) -> Quantity:
        return Quantity.units_of(instrument.lot_size * self.lots)


class FixedFractionalRiskPolicy:
    def __init__(self, risk_fraction: Decimal, stop_loss_pips: Decimal) -> None:
        self.risk_fraction = risk_fraction
        self.stop_loss_pips = stop_loss_pips

    def size(
        self, account: Account, instrument: Instrument, calculator: ForexCalculator
    ) -> Quantity:
        risk_amount = account.equity.amount * self.risk_fraction
        pip_value_per_unit = calculator.pip_value(instrument, Quantity.units_of(1)).amount
        units = risk_amount / (self.stop_loss_pips * pip_value_per_unit)
        return Quantity.units_of(units)


class ATRPositionSizingPolicy:
    def __init__(
        self, risk_fraction: Decimal, atr_pips: Decimal, atr_multiple: Decimal = Decimal("1")
    ) -> None:
        self.risk_fraction = risk_fraction
        self.atr_pips = atr_pips
        self.atr_multiple = atr_multiple

    def size(
        self, account: Account, instrument: Instrument, calculator: ForexCalculator
    ) -> Quantity:
        stop_pips = max(self.atr_pips * self.atr_multiple, Decimal("0.1"))
        return FixedFractionalRiskPolicy(self.risk_fraction, stop_pips).size(
            account, instrument, calculator
        )


class VolatilityTargetingPolicy:
    def __init__(self, target_volatility: Decimal, realized_volatility: Decimal) -> None:
        self.target_volatility = target_volatility
        self.realized_volatility = realized_volatility

    def scale(self) -> Decimal:
        if self.realized_volatility <= 0:
            return Decimal("0")
        return min(Decimal("3"), self.target_volatility / self.realized_volatility)


class MaxDailyLossPolicy:
    def __init__(self, max_loss: Money) -> None:
        self.max_loss = max_loss

    def evaluate(self, context: RiskContext) -> RiskDecision:
        pnl = context.daily_pnl or Money(Decimal("0"), context.account.currency)
        if pnl.amount <= -self.max_loss.amount:
            return RiskDecision(False, "max_daily_loss")
        return RiskDecision(True)


class MaxWeeklyLossPolicy:
    def __init__(self, max_loss: Money) -> None:
        self.max_loss = max_loss

    def evaluate(self, context: RiskContext) -> RiskDecision:
        pnl = context.weekly_pnl or Money(Decimal("0"), context.account.currency)
        if pnl.amount <= -self.max_loss.amount:
            return RiskDecision(False, "max_weekly_loss")
        return RiskDecision(True)


class MaxDrawdownPolicy:
    def __init__(self, max_drawdown: Decimal) -> None:
        self.max_drawdown = max_drawdown

    def evaluate(self, context: RiskContext) -> RiskDecision:
        if abs(context.current_drawdown) >= self.max_drawdown:
            return RiskDecision(False, "max_drawdown")
        return RiskDecision(True)


class MaxSpreadPolicy:
    def __init__(self, max_spread_pips: Decimal) -> None:
        self.max_spread_pips = max_spread_pips

    def evaluate(self, context: RiskContext) -> RiskDecision:
        spread_pips = context.quote.spread / context.instrument.pip_size
        if spread_pips > self.max_spread_pips:
            return RiskDecision(False, "max_spread")
        return RiskDecision(True)


class MaxCurrencyExposurePolicy:
    def __init__(self, currency: Currency, max_units: Decimal) -> None:
        self.currency = currency
        self.max_units = max_units

    def evaluate(self, context: RiskContext) -> RiskDecision:
        exposure = currency_exposure(context.positions)
        new_exposure = exposure.get(self.currency.code, Decimal("0"))
        sign = Decimal("1") if context.side == OrderSide.BUY else Decimal("-1")
        if context.instrument.base_currency == self.currency:
            new_exposure += sign * context.quantity.units
        if abs(new_exposure) > self.max_units:
            return RiskDecision(False, "max_currency_exposure")
        return RiskDecision(True)


class CorrelationExposurePolicy:
    def __init__(self, max_correlation: Decimal) -> None:
        self.max_correlation = max_correlation

    def evaluate(self, context: RiskContext) -> RiskDecision:
        open_symbols = {position.symbol.value for position in context.positions}
        for open_symbol in open_symbols:
            left, right = sorted((open_symbol, context.instrument.symbol.value))
            pair = (left, right)
            if abs(context.correlations.get(pair, Decimal("0"))) > self.max_correlation:
                return RiskDecision(False, "correlation_exposure")
        return RiskDecision(True)


class SessionFilterPolicy:
    def __init__(self, allowed_sessions: set[str]) -> None:
        self.allowed_sessions = allowed_sessions

    def evaluate(self, context: RiskContext) -> RiskDecision:
        if forex_session(context.timestamp) not in self.allowed_sessions:
            return RiskDecision(False, "session_filter")
        return RiskDecision(True)


class NewsFilterPolicy:
    def __init__(self, has_high_impact_news: Callable[[datetime, Symbol], bool]) -> None:
        self.has_high_impact_news = has_high_impact_news

    def evaluate(self, context: RiskContext) -> RiskDecision:
        if self.has_high_impact_news(context.timestamp, context.instrument.symbol):
            return RiskDecision(False, "news_filter")
        return RiskDecision(True)


class MarginProtectionPolicy:
    def __init__(
        self, calculator: ForexCalculator, min_margin_level: Decimal = Decimal("150")
    ) -> None:
        self.calculator = calculator
        self.min_margin_level = min_margin_level

    def evaluate(self, context: RiskContext) -> RiskDecision:
        required = self.calculator.margin_required(
            context.instrument, context.quantity, context.quote.mid.value
        )
        projected_margin = context.account.margin_used.amount + required.amount
        if projected_margin <= 0:
            return RiskDecision(True)
        projected_level = (context.account.equity.amount / projected_margin) * Decimal("100")
        if required.amount > context.account.margin_available.amount:
            return RiskDecision(False, "insufficient_margin")
        if projected_level < self.min_margin_level:
            return RiskDecision(False, "margin_level")
        return RiskDecision(True)


class KillSwitchPolicy:
    def evaluate(self, context: RiskContext) -> RiskDecision:
        if context.read_only:
            return RiskDecision(False, "read_only")
        if context.global_kill_switch:
            return RiskDecision(False, "global_kill_switch")
        return RiskDecision(True)


def currency_exposure(positions: Sequence[Position]) -> dict[str, Decimal]:
    exposure: dict[str, Decimal] = {}
    for position in positions:
        sign = Decimal("1") if position.side.value == "long" else Decimal("-1")
        exposure[position.symbol.base_currency.code] = (
            exposure.get(position.symbol.base_currency.code, Decimal("0"))
            + sign * position.quantity.units
        )
        exposure[position.symbol.quote_currency.code] = (
            exposure.get(position.symbol.quote_currency.code, Decimal("0"))
            - sign * position.quantity.units * position.average_price.value
        )
    return exposure


def forex_session(timestamp: datetime) -> str:
    hour = timestamp.hour
    if 0 <= hour < 7:
        return "asia"
    if 7 <= hour < 13:
        return "london"
    if 13 <= hour < 21:
        return "new_york"
    return "rollover"
