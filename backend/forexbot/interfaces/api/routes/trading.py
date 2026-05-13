from dataclasses import asdict

from fastapi import APIRouter, Header, HTTPException

from forexbot.application.security import (
    LiveTradingBlocked,
    Permission,
    assert_live_trading_allowed,
)
from forexbot.config.settings import get_settings
from forexbot.domain.value_objects import Quantity, Symbol
from forexbot.interfaces.api.dependencies import require_permission
from forexbot.interfaces.api.schemas import KillSwitchRequest, LiveStartRequest, OrderRequest
from forexbot.interfaces.api.state import app_state

router = APIRouter(tags=["trading"])


@router.get("/account")
async def account() -> dict[str, object]:
    return asdict(await app_state.paper_broker.get_account())


@router.get("/positions")
async def positions() -> list[dict[str, object]]:
    return [asdict(position) for position in await app_state.paper_broker.get_positions()]


@router.get("/orders")
async def orders() -> list[dict[str, object]]:
    return [asdict(order) for order in await app_state.paper_broker.get_open_orders()]


@router.get("/trades")
async def trades() -> list[dict[str, object]]:
    return []


@router.get("/instruments")
async def instruments() -> list[dict[str, object]]:
    return [asdict(instrument) for instrument in await app_state.paper_broker.get_instruments()]


@router.get("/strategies")
async def strategies() -> list[dict[str, object]]:
    return [
        {"id": "ema_atr_trend", "status": "stopped", "mode": "template"},
        {"id": "donchian_breakout", "status": "stopped", "mode": "template"},
        {"id": "bollinger_mean_reversion", "status": "stopped", "mode": "template"},
        {"id": "london_breakout", "status": "stopped", "mode": "template"},
        {"id": "volatility_breakout", "status": "stopped", "mode": "template"},
        {"id": "carry_aware_trend", "status": "stopped", "mode": "template"},
        {"id": "ensemble", "status": "stopped", "mode": "template"},
        {"id": "baseline_buy_hold", "status": "stopped", "mode": "comparator"},
    ]


@router.post("/paper/start")
async def paper_start(authorization: str | None = Header(default=None)) -> dict[str, bool]:
    if authorization is not None:
        require_permission(authorization, Permission.PAPER_START)
    app_state.paper_running = True
    return {"paper_running": True}


@router.post("/paper/stop")
async def paper_stop(authorization: str | None = Header(default=None)) -> dict[str, bool]:
    if authorization is not None:
        require_permission(authorization, Permission.PAPER_STOP)
    app_state.paper_running = False
    return {"paper_running": False}


@router.post("/live/start")
async def live_start(
    request: LiveStartRequest, authorization: str | None = Header(default=None)
) -> dict[str, bool]:
    if authorization is not None:
        require_permission(authorization, Permission.LIVE_START)
    settings = get_settings()
    try:
        assert_live_trading_allowed(settings, request.confirm_live)
    except LiveTradingBlocked as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    app_state.live_running = True
    return {"live_running": True}


@router.post("/live/stop")
async def live_stop(authorization: str | None = Header(default=None)) -> dict[str, bool]:
    if authorization is not None:
        require_permission(authorization, Permission.LIVE_STOP)
    app_state.live_running = False
    return {"live_running": False}


@router.post("/risk/kill-switch")
async def kill_switch(
    request: KillSwitchRequest, authorization: str | None = Header(default=None)
) -> dict[str, object]:
    if authorization is not None:
        require_permission(authorization, Permission.KILL_SWITCH_TRIGGER)
    app_state.kill_switch = request.enabled
    return {"enabled": app_state.kill_switch, "scope": request.scope}


@router.post("/orders")
async def create_order(
    request: OrderRequest, authorization: str | None = Header(default=None)
) -> dict[str, object]:
    if authorization is not None:
        require_permission(authorization, Permission.ORDER_CREATE)
    if app_state.kill_switch:
        raise HTTPException(status_code=423, detail="kill switch enabled")
    order = await app_state.paper_broker.place_market_order(
        Symbol(request.symbol),
        request.side,
        Quantity.units_of(request.units),
        client_order_id=request.client_order_id,
    )
    return asdict(order)


@router.delete("/orders/{order_id}")
async def cancel_order(
    order_id: str, authorization: str | None = Header(default=None)
) -> dict[str, object]:
    if authorization is not None:
        require_permission(authorization, Permission.ORDER_CANCEL)
    return asdict(await app_state.paper_broker.cancel_order(order_id))
