from datetime import UTC, datetime
from decimal import Decimal

import pandas as pd
import pytest

from forexbot.domain.entities import Candle
from forexbot.domain.enums import Timeframe
from forexbot.domain.value_objects import Symbol
from forexbot.infrastructure.market_data.providers import (
    InMemoryMarketDataProvider,
    is_forex_open,
    resample_candles,
)


def candle(minute: int, close: str = "1.1000") -> Candle:
    close_decimal = Decimal(close)
    return Candle(
        symbol=Symbol("EUR_USD"),
        timeframe=Timeframe.M1,
        timestamp=datetime(2024, 1, 2, 12, minute, tzinfo=UTC),
        bid_open=Decimal("1.0990"),
        bid_high=close_decimal,
        bid_low=Decimal("1.0980"),
        bid_close=close_decimal,
        ask_open=Decimal("1.0992"),
        ask_high=close_decimal + Decimal("0.0002"),
        ask_low=Decimal("1.0982"),
        ask_close=close_decimal + Decimal("0.0002"),
        volume=Decimal("10"),
    )


@pytest.mark.asyncio
async def test_csv_import_and_gap_validation(tmp_path) -> None:
    path = tmp_path / "candles.csv"
    pd.DataFrame(
        [
            {
                "timestamp": "2024-01-02T12:00:00Z",
                "bid_open": "1.1000",
                "bid_high": "1.1005",
                "bid_low": "1.0995",
                "bid_close": "1.1001",
                "ask_open": "1.1002",
                "ask_high": "1.1007",
                "ask_low": "1.0997",
                "ask_close": "1.1003",
                "volume": 100,
            }
        ]
    ).to_csv(path, index=False)

    provider = InMemoryMarketDataProvider.from_csv(path, Symbol("EUR_USD"), Timeframe.M1)
    candles = await provider.get_candles(
        Symbol("EUR_USD"),
        Timeframe.M1,
        datetime(2024, 1, 2, 12, 0, tzinfo=UTC),
        datetime(2024, 1, 2, 12, 2, tzinfo=UTC),
    )
    gaps = await provider.validate_gaps(
        Symbol("EUR_USD"),
        Timeframe.M1,
        datetime(2024, 1, 2, 12, 0, tzinfo=UTC),
        datetime(2024, 1, 2, 12, 2, tzinfo=UTC),
    )

    assert len(candles) == 1
    assert gaps == [
        datetime(2024, 1, 2, 12, 1, tzinfo=UTC),
        datetime(2024, 1, 2, 12, 2, tzinfo=UTC),
    ]


def test_resample_candles_to_m5() -> None:
    candles = [candle(i, f"1.100{i}") for i in range(5)]

    resampled = resample_candles(candles, Timeframe.M5)

    assert len(resampled) == 1
    assert resampled[0].timeframe == Timeframe.M5
    assert resampled[0].volume == Decimal("50")
    assert resampled[0].bid_close == Decimal("1.1004")


def test_forex_calendar_excludes_weekend_close() -> None:
    assert is_forex_open(datetime(2024, 1, 5, 21, 59, tzinfo=UTC))
    assert not is_forex_open(datetime(2024, 1, 5, 22, 0, tzinfo=UTC))
    assert not is_forex_open(datetime(2024, 1, 6, 12, 0, tzinfo=UTC))
    assert not is_forex_open(datetime(2024, 1, 7, 20, 59, tzinfo=UTC))
    assert is_forex_open(datetime(2024, 1, 7, 21, 0, tzinfo=UTC))
