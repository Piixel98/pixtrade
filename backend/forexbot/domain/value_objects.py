from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal


def to_decimal(value: Decimal | float | int | str) -> Decimal:
    return value if isinstance(value, Decimal) else Decimal(str(value))


def utc_now() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True, slots=True)
class Currency:
    code: str

    def __post_init__(self) -> None:
        normalized = self.code.upper()
        if len(normalized) != 3 or not normalized.isalpha():
            raise ValueError("Currency must be an ISO 4217 code")
        object.__setattr__(self, "code", normalized)


@dataclass(frozen=True, slots=True)
class Money:
    amount: Decimal
    currency: Currency

    @classmethod
    def of(cls, amount: Decimal | float | int | str, currency: str | Currency) -> Money:
        return cls(
            to_decimal(amount), currency if isinstance(currency, Currency) else Currency(currency)
        )

    def quantized(self, places: str = "0.01") -> Money:
        return Money(self.amount.quantize(Decimal(places), rounding=ROUND_HALF_UP), self.currency)

    def __add__(self, other: Money) -> Money:
        self._assert_same_currency(other)
        return Money(self.amount + other.amount, self.currency)

    def __sub__(self, other: Money) -> Money:
        self._assert_same_currency(other)
        return Money(self.amount - other.amount, self.currency)

    def _assert_same_currency(self, other: Money) -> None:
        if self.currency != other.currency:
            raise ValueError("Money arithmetic requires matching currencies")


@dataclass(frozen=True, slots=True)
class Symbol:
    value: str

    def __post_init__(self) -> None:
        normalized = self.value.upper().replace("/", "_")
        parts = normalized.split("_")
        if len(parts) != 2 or any(len(part) != 3 for part in parts):
            raise ValueError("Forex symbols must look like EUR_USD")
        object.__setattr__(self, "value", normalized)

    @property
    def base_currency(self) -> Currency:
        return Currency(self.value.split("_")[0])

    @property
    def quote_currency(self) -> Currency:
        return Currency(self.value.split("_")[1])


@dataclass(frozen=True, slots=True)
class Price:
    value: Decimal

    @classmethod
    def of(cls, value: Decimal | float | int | str) -> Price:
        decimal_value = to_decimal(value)
        if decimal_value <= 0:
            raise ValueError("Price must be positive")
        return cls(decimal_value)


@dataclass(frozen=True, slots=True)
class Quantity:
    units: Decimal

    @classmethod
    def units_of(cls, units: Decimal | float | int | str) -> Quantity:
        decimal_units = to_decimal(units)
        if decimal_units <= 0:
            raise ValueError("Quantity must be positive")
        return cls(decimal_units)


@dataclass(frozen=True, slots=True)
class TimeRange:
    start: datetime
    end: datetime

    def __post_init__(self) -> None:
        if self.start.tzinfo is None or self.end.tzinfo is None:
            raise ValueError("TimeRange boundaries must be timezone aware")
        if self.end <= self.start:
            raise ValueError("TimeRange end must be after start")
