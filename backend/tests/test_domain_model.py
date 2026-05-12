from datetime import UTC, datetime
from decimal import Decimal

import pytest

from forexbot.domain.entities import Instrument, Order, Quote
from forexbot.domain.enums import OrderSide, OrderStatus, OrderType
from forexbot.domain.order_state import InvalidOrderTransition, transition_order
from forexbot.domain.value_objects import Currency, Price, Quantity, Symbol


def test_symbol_parses_forex_pair() -> None:
    symbol = Symbol("eur/usd")

    assert symbol.value == "EUR_USD"
    assert symbol.base_currency == Currency("EUR")
    assert symbol.quote_currency == Currency("USD")


def test_instrument_lot_sizes() -> None:
    instrument = Instrument(Symbol("USD_JPY"), Decimal("0.01"), Decimal("0.0333"))

    assert instrument.mini_lot_units == Decimal("10000")
    assert instrument.micro_lot_units == Decimal("1000")


def test_quote_mid_and_spread() -> None:
    quote = Quote(
        Symbol("GBP_USD"),
        Price.of("1.27000"),
        Price.of("1.27015"),
        datetime.now(UTC),
    )

    assert quote.mid.value == Decimal("1.270075")
    assert quote.spread == Decimal("0.00015")


def test_order_state_machine_rejects_invalid_transition() -> None:
    order = Order(Symbol("EUR_USD"), OrderSide.BUY, OrderType.MARKET, Quantity.units_of(1000))
    transition_order(order, OrderStatus.SUBMITTED)

    with pytest.raises(InvalidOrderTransition):
        transition_order(order, OrderStatus.FILLED)
