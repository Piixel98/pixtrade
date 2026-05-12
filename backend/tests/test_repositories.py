from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from forexbot.domain.calculations import standard_instrument
from forexbot.domain.entities import Candle
from forexbot.domain.enums import Timeframe
from forexbot.domain.value_objects import Symbol
from forexbot.infrastructure.db.models import Base
from forexbot.infrastructure.db.repositories import UnitOfWork


def test_repository_persists_instrument_and_candles() -> None:
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        uow = UnitOfWork(session)
        instrument = standard_instrument("EUR_USD")
        uow.instruments.upsert(instrument)
        count = uow.candles.add_many(
            [
                Candle(
                    symbol=Symbol("EUR_USD"),
                    timeframe=Timeframe.M15,
                    timestamp=datetime(2024, 1, 2, 12, 0, tzinfo=UTC),
                    bid_open=Decimal("1.1000"),
                    bid_high=Decimal("1.1010"),
                    bid_low=Decimal("1.0990"),
                    bid_close=Decimal("1.1005"),
                    ask_open=Decimal("1.1002"),
                    ask_high=Decimal("1.1012"),
                    ask_low=Decimal("1.0992"),
                    ask_close=Decimal("1.1007"),
                    volume=Decimal("100"),
                )
            ]
        )
        uow.commit()

        loaded = uow.instruments.get(Symbol("EUR_USD"))
        candles = uow.candles.get_range(
            Symbol("EUR_USD"),
            Timeframe.M15,
            datetime(2024, 1, 1, tzinfo=UTC),
            datetime(2024, 1, 3, tzinfo=UTC),
        )

    assert count == 1
    assert loaded is not None
    assert loaded.pip_size == Decimal("0.000100")
    assert len(candles) == 1
    assert candles[0].mid_close == Decimal("1.10060000")
