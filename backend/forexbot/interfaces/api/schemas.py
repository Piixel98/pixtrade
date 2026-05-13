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


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=128)
    password: str = Field(min_length=1, max_length=256)


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=16)


class LogoutRequest(BaseModel):
    refresh_token: str | None = None


class SimulationCreateRequest(BaseModel):
    symbol: str = "EUR_USD"
    timeframe: str = "M1"
    strategy: str = "baseline_buy_hold"
    initial_balance: Decimal = Decimal("100000")
    spread_pips: Decimal = Decimal("1.8")
    slippage_pips: Decimal = Decimal("0.1")
    commission_per_million: Decimal = Decimal("35")


class SimulationStepRequest(BaseModel):
    candles: int = Field(default=1, ge=1, le=500)
