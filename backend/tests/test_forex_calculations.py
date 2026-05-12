from datetime import UTC, datetime
from decimal import Decimal

from forexbot.domain.calculations import ExchangeRateBook, ForexCalculator, standard_instrument
from forexbot.domain.entities import Quote
from forexbot.domain.enums import OrderSide
from forexbot.domain.value_objects import Currency, Money, Price, Quantity, Symbol


def quote(symbol: str, bid: str, ask: str) -> Quote:
    return Quote(Symbol(symbol), Price.of(bid), Price.of(ask), datetime.now(UTC))


def calculator(account_currency: str = "USD") -> ForexCalculator:
    rates = ExchangeRateBook(
        Currency(account_currency),
        {
            "EUR_USD": quote("EUR_USD", "1.1000", "1.1002"),
            "USD_JPY": quote("USD_JPY", "150.00", "150.02"),
            "EUR_JPY": quote("EUR_JPY", "165.00", "165.04"),
            "GBP_USD": quote("GBP_USD", "1.2700", "1.2702"),
        },
    )
    return ForexCalculator(Currency(account_currency), rates)


def test_pip_value_for_major_pair() -> None:
    calc = calculator("USD")
    instrument = standard_instrument("EUR_USD")

    assert calc.pip_value(instrument, Quantity.units_of(100_000)).amount == Decimal("10.0000")


def test_pip_value_for_jpy_pair_in_usd_account() -> None:
    calc = calculator("USD")
    instrument = standard_instrument("USD_JPY")

    assert calc.pip_value(instrument, Quantity.units_of(100_000)).amount.quantize(
        Decimal("0.01")
    ) == Decimal("6.67")


def test_non_usd_account_currency_conversion() -> None:
    rates = ExchangeRateBook(
        Currency("EUR"),
        {
            "EUR_USD": quote("EUR_USD", "1.1000", "1.1000"),
            "GBP_USD": quote("GBP_USD", "1.2700", "1.2700"),
        },
    )

    converted = rates.convert(Money.of("110", "USD"))

    assert converted.amount == Decimal("1E+2")
    assert converted.currency == Currency("EUR")


def test_pnl_long_and_short_use_price_direction() -> None:
    calc = calculator("USD")

    long_pnl = calc.price_pnl(
        Symbol("EUR_USD"), OrderSide.BUY, "1.1000", "1.1020", Quantity.units_of(100_000)
    )
    short_pnl = calc.price_pnl(
        Symbol("EUR_USD"), OrderSide.SELL, "1.1020", "1.1000", Quantity.units_of(100_000)
    )

    assert long_pnl.amount == Decimal("200.0000")
    assert short_pnl.amount == Decimal("200.0000")


def test_bid_ask_execution_rules() -> None:
    calc = calculator("USD")
    q = quote("EUR_USD", "1.1000", "1.1002")

    assert calc.bid_ask_execution_price(q, OrderSide.BUY, is_entry=True) == Decimal("1.1002")
    assert calc.bid_ask_execution_price(q, OrderSide.BUY, is_entry=False) == Decimal("1.1000")
    assert calc.bid_ask_execution_price(q, OrderSide.SELL, is_entry=True) == Decimal("1.1000")
    assert calc.bid_ask_execution_price(q, OrderSide.SELL, is_entry=False) == Decimal("1.1002")


def test_margin_and_costs() -> None:
    calc = calculator("USD")
    instrument = standard_instrument("EUR_USD", "0.02")
    q = quote("EUR_USD", "1.1000", "1.1003")
    qty = Quantity.units_of(100_000)

    assert calc.margin_required(instrument, qty, "1.1000").amount == Decimal("2200.000000")
    assert calc.spread_cost(instrument, q, qty).amount == Decimal("30.0000")
    assert calc.slippage_cost(instrument, "0.5", qty).amount == Decimal("5.00000")
    assert calc.commission_cost(instrument, qty, "35").amount == Decimal("3.5")
    assert calc.swap_cost(instrument, qty, "-0.8", 2).amount == Decimal("-16.00000")
