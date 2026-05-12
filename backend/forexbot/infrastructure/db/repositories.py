from collections.abc import Iterable, Sequence
from datetime import datetime

from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from forexbot.domain.entities import Candle, Instrument
from forexbot.domain.enums import Timeframe
from forexbot.domain.value_objects import Symbol
from forexbot.infrastructure.db.models import CandleModel, InstrumentModel


class InstrumentRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def upsert(self, instrument: Instrument) -> None:
        model = InstrumentModel(
            symbol=instrument.symbol.value,
            base_currency=instrument.base_currency.code,
            quote_currency=instrument.quote_currency.code,
            pip_size=instrument.pip_size,
            margin_rate=instrument.margin_rate,
            min_trade_units=instrument.min_trade_units,
            lot_size=instrument.lot_size,
        )
        self.session.merge(model)

    def get(self, symbol: Symbol) -> Instrument | None:
        model = self.session.get(InstrumentModel, symbol.value)
        if model is None:
            return None
        return Instrument(
            symbol=Symbol(model.symbol),
            pip_size=model.pip_size,
            margin_rate=model.margin_rate,
            min_trade_units=model.min_trade_units,
            lot_size=model.lot_size,
        )

    def list(self) -> Sequence[Instrument]:
        instruments: list[Instrument] = []
        for row in self.session.scalars(select(InstrumentModel)):
            instrument = self.get(Symbol(row.symbol))
            if instrument is not None:
                instruments.append(instrument)
        return instruments


class CandleRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add_many(self, candles: Iterable[Candle]) -> int:
        count = 0
        for candle in candles:
            self.session.merge(
                CandleModel(
                    symbol=candle.symbol.value,
                    timeframe=candle.timeframe.value,
                    timestamp=candle.timestamp,
                    bid_open=candle.bid_open,
                    bid_high=candle.bid_high,
                    bid_low=candle.bid_low,
                    bid_close=candle.bid_close,
                    ask_open=candle.ask_open,
                    ask_high=candle.ask_high,
                    ask_low=candle.ask_low,
                    ask_close=candle.ask_close,
                    volume=candle.volume,
                )
            )
            count += 1
        return count

    def get_range(
        self, symbol: Symbol, timeframe: Timeframe, start: datetime, end: datetime
    ) -> Sequence[Candle]:
        stmt: Select[tuple[CandleModel]] = (
            select(CandleModel)
            .where(CandleModel.symbol == symbol.value)
            .where(CandleModel.timeframe == timeframe.value)
            .where(CandleModel.timestamp >= start)
            .where(CandleModel.timestamp <= end)
            .order_by(CandleModel.timestamp.asc())
        )
        return [self._to_domain(row) for row in self.session.scalars(stmt)]

    @staticmethod
    def _to_domain(model: CandleModel) -> Candle:
        return Candle(
            symbol=Symbol(model.symbol),
            timeframe=Timeframe(model.timeframe),
            timestamp=model.timestamp,
            bid_open=model.bid_open,
            bid_high=model.bid_high,
            bid_low=model.bid_low,
            bid_close=model.bid_close,
            ask_open=model.ask_open,
            ask_high=model.ask_high,
            ask_low=model.ask_low,
            ask_close=model.ask_close,
            volume=model.volume,
        )


class UnitOfWork:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.instruments = InstrumentRepository(session)
        self.candles = CandleRepository(session)

    def commit(self) -> None:
        self.session.commit()

    def rollback(self) -> None:
        self.session.rollback()
