from datetime import UTC, datetime
from decimal import Decimal

import pytest

from forexbot.domain.entities import Quote
from forexbot.domain.enums import OrderStatus
from forexbot.domain.value_objects import Currency, Price, Quantity, Symbol
from forexbot.infrastructure.brokers.paper import DuplicateClientOrderError, PaperBroker


def seed_broker() -> PaperBroker:
    broker = PaperBroker(Currency("USD"), Decimal("100000"))
    broker.seed_quote(
        Quote(
            Symbol("EUR_USD"),
            Price.of("1.1000"),
            Price.of("1.1002"),
            datetime(2024, 1, 2, 12, 0, tzinfo=UTC),
        )
    )
    return broker


@pytest.mark.asyncio
async def test_paper_broker_places_and_closes_market_order() -> None:
    broker = seed_broker()

    order = await broker.place_market_order(Symbol("EUR_USD"), "buy", Quantity.units_of(100_000))
    broker.seed_quote(
        Quote(
            Symbol("EUR_USD"),
            Price.of("1.1010"),
            Price.of("1.1012"),
            datetime(2024, 1, 2, 12, 1, tzinfo=UTC),
        )
    )
    positions = await broker.get_positions()
    trade = await broker.close_position(str(positions[0].id))
    account = await broker.get_account()

    assert order.status == OrderStatus.FILLED
    assert trade.realized_pnl.amount == Decimal("80.0000")
    assert account.balance.amount == Decimal("100080.0000")


@pytest.mark.asyncio
async def test_paper_broker_blocks_duplicate_client_order() -> None:
    broker = seed_broker()
    await broker.place_market_order(
        Symbol("EUR_USD"), "buy", Quantity.units_of(1_000), client_order_id="same"
    )

    with pytest.raises(DuplicateClientOrderError):
        await broker.place_market_order(
            Symbol("EUR_USD"), "buy", Quantity.units_of(1_000), client_order_id="same"
        )
