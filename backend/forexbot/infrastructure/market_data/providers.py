from __future__ import annotations

from collections.abc import Iterable, Sequence
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import pandas as pd

from forexbot.domain.entities import Candle, Quote
from forexbot.domain.enums import PriceType, Timeframe
from forexbot.domain.ports import BrokerPort
from forexbot.domain.value_objects import Price, Symbol
from forexbot.infrastructure.db.repositories import CandleRepository

TIMEFRAME_DELTAS: dict[Timeframe, timedelta] = {
    Timeframe.M1: timedelta(minutes=1),
    Timeframe.M5: timedelta(minutes=5),
    Timeframe.M15: timedelta(minutes=15),
    Timeframe.M30: timedelta(minutes=30),
    Timeframe.H1: timedelta(hours=1),
    Timeframe.H4: timedelta(hours=4),
    Timeframe.D: timedelta(days=1),
}


def normalize_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def is_forex_open(timestamp: datetime) -> bool:
    utc = normalize_utc(timestamp)
    if utc.weekday() == 5:
        return False
    if utc.weekday() == 6 and utc.hour < 21:
        return False
    return not (utc.weekday() == 4 and utc.hour >= 22)


class InMemoryMarketDataProvider:
    def __init__(
        self, candles: Iterable[Candle] | None = None, repository: CandleRepository | None = None
    ) -> None:
        self._candles = sorted(candles or [], key=lambda candle: candle.timestamp)
        self._repository = repository

    @classmethod
    def from_csv(
        cls, path: str | Path, symbol: Symbol, timeframe: Timeframe
    ) -> InMemoryMarketDataProvider:
        data = pd.read_csv(path, parse_dates=["timestamp"])
        return cls(_candles_from_frame(data, symbol, timeframe))

    @classmethod
    def from_parquet(
        cls, path: str | Path, symbol: Symbol, timeframe: Timeframe
    ) -> InMemoryMarketDataProvider:
        data = pd.read_parquet(path)
        return cls(_candles_from_frame(data, symbol, timeframe))

    async def get_candles(
        self,
        symbol: Symbol,
        timeframe: Timeframe,
        start: datetime,
        end: datetime,
        price_type: PriceType = PriceType.MID,
    ) -> Sequence[Candle]:
        del price_type
        start_utc = normalize_utc(start)
        end_utc = normalize_utc(end)
        candles = [
            candle
            for candle in self._candles
            if candle.symbol == symbol
            and candle.timeframe == timeframe
            and start_utc <= normalize_utc(candle.timestamp) <= end_utc
        ]
        return candles

    async def get_quote(self, symbol: Symbol) -> Quote:
        matching = [candle for candle in self._candles if candle.symbol == symbol]
        if not matching:
            raise ValueError(f"No candles available for {symbol.value}")
        last = matching[-1]
        return Quote(symbol, Price.of(last.bid_close), Price.of(last.ask_close), last.timestamp)

    async def persist_candles(self, candles: Iterable[Candle]) -> int:
        candle_list = list(candles)
        self._candles.extend(candle_list)
        self._candles.sort(key=lambda candle: candle.timestamp)
        if self._repository is not None:
            return self._repository.add_many(candle_list)
        return len(candle_list)

    async def validate_gaps(
        self, symbol: Symbol, timeframe: Timeframe, start: datetime, end: datetime
    ) -> list[datetime]:
        expected = []
        cursor = normalize_utc(start)
        end_utc = normalize_utc(end)
        delta = TIMEFRAME_DELTAS[timeframe]
        available = {
            normalize_utc(candle.timestamp)
            for candle in self._candles
            if candle.symbol == symbol and candle.timeframe == timeframe
        }
        while cursor <= end_utc:
            if is_forex_open(cursor) and cursor not in available:
                expected.append(cursor)
            cursor += delta
        return expected


class BrokerMarketDataProvider:
    def __init__(self, broker: BrokerPort, repository: CandleRepository | None = None) -> None:
        self.broker = broker
        self.repository = repository

    async def get_candles(
        self,
        symbol: Symbol,
        timeframe: Timeframe,
        start: datetime,
        end: datetime,
        price_type: PriceType = PriceType.MID,
    ) -> Sequence[Candle]:
        candles = await self.broker.get_candles(symbol, timeframe, start, end, price_type)
        if self.repository is not None:
            self.repository.add_many(candles)
        return candles

    async def get_quote(self, symbol: Symbol) -> Quote:
        return await self.broker.get_quote(symbol)

    async def persist_candles(self, candles: Iterable[Candle]) -> int:
        candle_list = list(candles)
        if self.repository is None:
            return len(candle_list)
        return self.repository.add_many(candle_list)

    async def validate_gaps(
        self, symbol: Symbol, timeframe: Timeframe, start: datetime, end: datetime
    ) -> list[datetime]:
        candles = await self.get_candles(symbol, timeframe, start, end)
        return await InMemoryMarketDataProvider(candles).validate_gaps(
            symbol, timeframe, start, end
        )


def resample_candles(candles: Sequence[Candle], timeframe: Timeframe) -> list[Candle]:
    if not candles:
        return []
    data = pd.DataFrame(
        [
            {
                "timestamp": normalize_utc(candle.timestamp),
                "symbol": candle.symbol.value,
                "bid_open": candle.bid_open,
                "bid_high": candle.bid_high,
                "bid_low": candle.bid_low,
                "bid_close": candle.bid_close,
                "ask_open": candle.ask_open,
                "ask_high": candle.ask_high,
                "ask_low": candle.ask_low,
                "ask_close": candle.ask_close,
                "volume": candle.volume,
            }
            for candle in candles
        ]
    ).set_index("timestamp")
    rule = _pandas_rule(timeframe)
    grouped = data.resample(rule).agg(
        {
            "symbol": "first",
            "bid_open": "first",
            "bid_high": "max",
            "bid_low": "min",
            "bid_close": "last",
            "ask_open": "first",
            "ask_high": "max",
            "ask_low": "min",
            "ask_close": "last",
            "volume": "sum",
        }
    )
    grouped = grouped.dropna(subset=["symbol"])
    return _candles_from_frame(grouped.reset_index(), Symbol(candles[0].symbol.value), timeframe)


def _candles_from_frame(data: pd.DataFrame, symbol: Symbol, timeframe: Timeframe) -> list[Candle]:
    candles: list[Candle] = []
    for row in data.to_dict("records"):
        candles.append(
            Candle(
                symbol=symbol,
                timeframe=timeframe,
                timestamp=normalize_utc(pd.Timestamp(row["timestamp"]).to_pydatetime()),
                bid_open=Decimal(str(row["bid_open"])),
                bid_high=Decimal(str(row["bid_high"])),
                bid_low=Decimal(str(row["bid_low"])),
                bid_close=Decimal(str(row["bid_close"])),
                ask_open=Decimal(str(row["ask_open"])),
                ask_high=Decimal(str(row["ask_high"])),
                ask_low=Decimal(str(row["ask_low"])),
                ask_close=Decimal(str(row["ask_close"])),
                volume=Decimal(str(row.get("volume", "0"))),
            )
        )
    return candles


def _pandas_rule(timeframe: Timeframe) -> str:
    return {
        Timeframe.M1: "1min",
        Timeframe.M5: "5min",
        Timeframe.M15: "15min",
        Timeframe.M30: "30min",
        Timeframe.H1: "1h",
        Timeframe.H4: "4h",
        Timeframe.D: "1D",
    }[timeframe]
