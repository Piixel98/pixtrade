from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from forexbot.domain.entities import Instrument, Quote
from forexbot.domain.enums import OrderSide
from forexbot.domain.value_objects import Currency, Money, Quantity, Symbol, to_decimal


@dataclass(frozen=True, slots=True)
class ExchangeRateBook:
    account_currency: Currency
    quotes: dict[str, Quote]

    def convert(self, money: Money, target_currency: Currency | None = None) -> Money:
        target = target_currency or self.account_currency
        if money.currency == target:
            return money

        direct = f"{money.currency.code}_{target.code}"
        inverse = f"{target.code}_{money.currency.code}"
        if direct in self.quotes:
            return Money(money.amount * self.quotes[direct].mid.value, target)
        if inverse in self.quotes:
            return Money(money.amount / self.quotes[inverse].mid.value, target)
        if money.currency.code != "USD" and target.code != "USD":
            usd = self.convert(money, Currency("USD"))
            return self.convert(usd, target)
        raise ValueError(f"Missing FX conversion route {money.currency.code}->{target.code}")


@dataclass(frozen=True, slots=True)
class ForexCalculator:
    account_currency: Currency
    rates: ExchangeRateBook

    def pip_value(self, instrument: Instrument, quantity: Quantity) -> Money:
        quote_value = Money(instrument.pip_size * quantity.units, instrument.quote_currency)
        return self.rates.convert(quote_value, self.account_currency)

    def price_pnl(
        self,
        symbol: Symbol,
        side: OrderSide,
        entry_price: Decimal | float | str,
        exit_price: Decimal | float | str,
        quantity: Quantity,
    ) -> Money:
        entry = to_decimal(entry_price)
        exit_ = to_decimal(exit_price)
        delta = exit_ - entry if side == OrderSide.BUY else entry - exit_
        return self.rates.convert(Money(delta * quantity.units, symbol.quote_currency))

    def bid_ask_execution_price(self, quote: Quote, side: OrderSide, is_entry: bool) -> Decimal:
        if side == OrderSide.BUY:
            return quote.ask.value if is_entry else quote.bid.value
        return quote.bid.value if is_entry else quote.ask.value

    def margin_required(
        self, instrument: Instrument, quantity: Quantity, price: Decimal | float | str
    ) -> Money:
        notional_quote = Money(
            to_decimal(price) * quantity.units * instrument.margin_rate, instrument.quote_currency
        )
        return self.rates.convert(notional_quote)

    def spread_cost(self, instrument: Instrument, quote: Quote, quantity: Quantity) -> Money:
        return self.rates.convert(Money(quote.spread * quantity.units, instrument.quote_currency))

    def slippage_cost(
        self, instrument: Instrument, slippage_pips: Decimal | float | str, quantity: Quantity
    ) -> Money:
        return self.rates.convert(
            Money(
                to_decimal(slippage_pips) * instrument.pip_size * quantity.units,
                instrument.quote_currency,
            )
        )

    def commission_cost(
        self,
        instrument: Instrument,
        quantity: Quantity,
        commission_per_million: Decimal | float | str,
    ) -> Money:
        units_in_millions = quantity.units / Decimal("1000000")
        return self.rates.convert(
            Money(units_in_millions * to_decimal(commission_per_million), instrument.quote_currency)
        )

    def swap_cost(
        self,
        instrument: Instrument,
        quantity: Quantity,
        swap_points: Decimal | float | str,
        days: Decimal | float | int | str = 1,
    ) -> Money:
        quote_amount = (
            to_decimal(swap_points) * instrument.pip_size * quantity.units * to_decimal(days)
        )
        return self.rates.convert(Money(quote_amount, instrument.quote_currency))


def standard_instrument(symbol: str, margin_rate: Decimal | str = "0.033333") -> Instrument:
    parsed = Symbol(symbol)
    pip_size = Decimal("0.01") if parsed.quote_currency.code == "JPY" else Decimal("0.0001")
    return Instrument(parsed, pip_size=pip_size, margin_rate=to_decimal(margin_rate))
