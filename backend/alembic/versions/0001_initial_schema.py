"""initial schema

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-05-12 12:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0001_initial_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "instruments",
        sa.Column("symbol", sa.String(length=7), primary_key=True),
        sa.Column("base_currency", sa.String(length=3), nullable=False),
        sa.Column("quote_currency", sa.String(length=3), nullable=False),
        sa.Column("pip_size", sa.Numeric(12, 6), nullable=False),
        sa.Column("margin_rate", sa.Numeric(12, 8), nullable=False),
        sa.Column("min_trade_units", sa.Numeric(20, 2), nullable=False),
        sa.Column("lot_size", sa.Numeric(20, 2), nullable=False),
    )
    op.create_table(
        "candles",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "symbol", sa.String(length=7), sa.ForeignKey("instruments.symbol"), nullable=False
        ),
        sa.Column("timeframe", sa.String(length=8), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("bid_open", sa.Numeric(20, 8), nullable=False),
        sa.Column("bid_high", sa.Numeric(20, 8), nullable=False),
        sa.Column("bid_low", sa.Numeric(20, 8), nullable=False),
        sa.Column("bid_close", sa.Numeric(20, 8), nullable=False),
        sa.Column("ask_open", sa.Numeric(20, 8), nullable=False),
        sa.Column("ask_high", sa.Numeric(20, 8), nullable=False),
        sa.Column("ask_low", sa.Numeric(20, 8), nullable=False),
        sa.Column("ask_close", sa.Numeric(20, 8), nullable=False),
        sa.Column("volume", sa.Numeric(24, 4), nullable=False),
        sa.UniqueConstraint("symbol", "timeframe", "timestamp", name="uq_candles_symbol_tf_ts"),
    )
    op.create_index("ix_candles_lookup", "candles", ["symbol", "timeframe", "timestamp"])
    op.create_table(
        "quotes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "symbol", sa.String(length=7), sa.ForeignKey("instruments.symbol"), nullable=False
        ),
        sa.Column("bid", sa.Numeric(20, 8), nullable=False),
        sa.Column("ask", sa.Numeric(20, 8), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_quotes_symbol_timestamp", "quotes", ["symbol", "timestamp"])
    op.create_table(
        "accounts",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("broker", sa.String(length=32), nullable=False),
        sa.Column("mode", sa.String(length=16), nullable=False),
    )
    op.create_table(
        "account_snapshots",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("account_id", sa.String(length=64), sa.ForeignKey("accounts.id"), nullable=False),
        sa.Column("balance", sa.Numeric(20, 4), nullable=False),
        sa.Column("equity", sa.Numeric(20, 4), nullable=False),
        sa.Column("margin_used", sa.Numeric(20, 4), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "orders",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("client_order_id", sa.String(length=128), unique=True),
        sa.Column("strategy_id", sa.String(length=64)),
        sa.Column(
            "symbol", sa.String(length=7), sa.ForeignKey("instruments.symbol"), nullable=False
        ),
        sa.Column("side", sa.String(length=8), nullable=False),
        sa.Column("order_type", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("quantity", sa.Numeric(24, 4), nullable=False),
        sa.Column("limit_price", sa.Numeric(20, 8)),
        sa.Column("stop_price", sa.Numeric(20, 8)),
        sa.Column("filled_price", sa.Numeric(20, 8)),
        sa.Column("filled_units", sa.Numeric(24, 4), nullable=False),
        sa.Column("reject_reason", sa.String(length=512)),
        sa.Column("created_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_orders_status_symbol", "orders", ["status", "symbol"])
    op.create_table(
        "trades",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("order_id", sa.String(length=36), sa.ForeignKey("orders.id"), nullable=False),
        sa.Column(
            "symbol", sa.String(length=7), sa.ForeignKey("instruments.symbol"), nullable=False
        ),
        sa.Column("side", sa.String(length=8), nullable=False),
        sa.Column("quantity", sa.Numeric(24, 4), nullable=False),
        sa.Column("price", sa.Numeric(20, 8), nullable=False),
        sa.Column("realized_pnl", sa.Numeric(20, 4), nullable=False),
        sa.Column("commission", sa.Numeric(20, 4), nullable=False),
        sa.Column("spread_cost", sa.Numeric(20, 4), nullable=False),
        sa.Column("slippage_cost", sa.Numeric(20, 4), nullable=False),
        sa.Column("swap", sa.Numeric(20, 4), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("strategy_id", sa.String(length=64)),
    )
    op.create_index("ix_trades_symbol_timestamp", "trades", ["symbol", "timestamp"])
    op.create_table(
        "positions",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "symbol", sa.String(length=7), sa.ForeignKey("instruments.symbol"), nullable=False
        ),
        sa.Column("side", sa.String(length=8), nullable=False),
        sa.Column("quantity", sa.Numeric(24, 4), nullable=False),
        sa.Column("average_price", sa.Numeric(20, 8), nullable=False),
        sa.Column("unrealized_pnl", sa.Numeric(20, 4), nullable=False),
        sa.Column("margin_used", sa.Numeric(20, 4), nullable=False),
        sa.Column("stop_loss", sa.Numeric(20, 8)),
        sa.Column("take_profit", sa.Numeric(20, 8)),
        sa.Column("strategy_id", sa.String(length=64)),
    )
    op.create_table(
        "strategy_configs",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("mode", sa.String(length=16), nullable=False),
        sa.Column("parameters", sa.JSON(), nullable=False),
        sa.Column("risk_policy", sa.JSON(), nullable=False),
    )
    op.create_table(
        "backtest_runs",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("strategy_name", sa.String(length=128), nullable=False),
        sa.Column("symbols", sa.JSON(), nullable=False),
        sa.Column("timeframe", sa.String(length=8), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("parameters", sa.JSON(), nullable=False),
    )
    op.create_table(
        "optimization_runs",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("strategy_name", sa.String(length=128), nullable=False),
        sa.Column("search_type", sa.String(length=32), nullable=False),
        sa.Column("seed", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("results", sa.JSON(), nullable=False),
    )
    op.create_table(
        "metrics",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "run_id", sa.String(length=36), sa.ForeignKey("backtest_runs.id"), nullable=False
        ),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("value", sa.Numeric(24, 8), nullable=False),
    )
    op.create_table(
        "events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("kind", sa.String(length=32), nullable=False),
        sa.Column("source", sa.String(length=64), nullable=False),
        sa.Column("correlation_id", sa.String(length=64)),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_events_kind_timestamp", "events", ["kind", "timestamp"])


def downgrade() -> None:
    for table in [
        "events",
        "metrics",
        "optimization_runs",
        "backtest_runs",
        "strategy_configs",
        "positions",
        "trades",
        "orders",
        "account_snapshots",
        "accounts",
        "quotes",
        "candles",
        "instruments",
    ]:
        op.drop_table(table)
