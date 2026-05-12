from dataclasses import replace
from datetime import UTC, datetime
from decimal import Decimal

from forexbot.application.risk import (
    KillSwitchPolicy,
    MarginProtectionPolicy,
    MaxDailyLossPolicy,
    MaxSpreadPolicy,
    RiskContext,
    RiskManager,
    SessionFilterPolicy,
)
from forexbot.domain.calculations import ExchangeRateBook, ForexCalculator, standard_instrument
from forexbot.domain.entities import Account, Quote
from forexbot.domain.enums import OrderSide
from forexbot.domain.value_objects import Currency, Money, Price, Quantity, Symbol


def context(spread: str = "0.0002", balance: str = "100000") -> RiskContext:
    bid = Decimal("1.1000")
    ask = bid + Decimal(spread)
    account = Account(
        id="paper",
        currency=Currency("USD"),
        balance=Money.of(balance, "USD"),
        equity=Money.of(balance, "USD"),
        margin_used=Money.of("0", "USD"),
        margin_available=Money.of(balance, "USD"),
        open_trade_count=0,
        leverage=Decimal("30"),
    )
    return RiskContext(
        account=account,
        instrument=standard_instrument("EUR_USD"),
        quote=Quote(Symbol("EUR_USD"), Price.of(bid), Price.of(ask), datetime.now(UTC)),
        side=OrderSide.BUY,
        quantity=Quantity.units_of(100_000),
        timestamp=datetime(2024, 1, 2, 9, 0, tzinfo=UTC),
    )


def test_risk_manager_stops_on_first_rejection() -> None:
    manager = RiskManager([MaxSpreadPolicy(Decimal("1")), KillSwitchPolicy()])

    decision = manager.evaluate(context(spread="0.0003"))

    assert not decision.accepted
    assert decision.reason == "max_spread"


def test_daily_loss_policy() -> None:
    ctx = replace(context(), daily_pnl=Money.of("-5000", "USD"))

    decision = MaxDailyLossPolicy(Money.of("2500", "USD")).evaluate(ctx)

    assert not decision.accepted


def test_session_filter() -> None:
    policy = SessionFilterPolicy({"new_york"})

    assert not policy.evaluate(context()).accepted


def test_margin_policy_rejects_low_equity() -> None:
    ctx = context(balance="1000")
    calc = ForexCalculator(
        Currency("USD"),
        ExchangeRateBook(Currency("USD"), {"EUR_USD": ctx.quote}),
    )

    decision = MarginProtectionPolicy(calc).evaluate(ctx)

    assert not decision.accepted
    assert decision.reason in {"insufficient_margin", "margin_level"}


def test_kill_switch_blocks_orders() -> None:
    ctx = replace(context(), global_kill_switch=True)

    assert not KillSwitchPolicy().evaluate(ctx).accepted
