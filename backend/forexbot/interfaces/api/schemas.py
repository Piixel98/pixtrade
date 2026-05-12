from decimal import Decimal

from pydantic import BaseModel, Field


class BacktestRequest(BaseModel):
    strategy: str = "ema_atr_trend"
    symbol: str = "EUR_USD"
    timeframe: str = "M1"
    start: str = "2024-01-02"
    end: str = "2024-01-03"
    initial_balance: Decimal = Decimal("100000")


class BacktestSummary(BaseModel):
    id: str
    strategy: str
    symbol: str
    total_return: Decimal
    number_of_trades: Decimal


class OptimizeRequest(BaseModel):
    strategy: str = "baseline_buy_hold"
    symbol: str = "EUR_USD"
    seed: int = 42


class OrderRequest(BaseModel):
    symbol: str = "EUR_USD"
    side: str = Field(pattern="^(buy|sell)$")
    units: Decimal = Field(gt=0)
    client_order_id: str | None = None


class LiveStartRequest(BaseModel):
    broker: str = "oanda"
    confirm_live: bool = False


class KillSwitchRequest(BaseModel):
    enabled: bool = True
    scope: str = "global"
