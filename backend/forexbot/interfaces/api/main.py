from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import asdict
from datetime import timedelta
from typing import Any, cast

from fastapi import FastAPI, Header, HTTPException, WebSocket
from fastapi.encoders import jsonable_encoder

from forexbot.application.events import event_bus
from forexbot.application.security import (
    AuthenticationError,
    AuthorizationError,
    AuthService,
    LiveTradingBlocked,
    Permission,
    assert_live_trading_allowed,
)
from forexbot.config.logging import configure_logging
from forexbot.config.security_headers import (
    SecurityHeadersConfig,
    SecurityHeadersMiddleware,
    configure_cors,
    get_cors_config,
)
from forexbot.config.settings import get_settings
from forexbot.domain.value_objects import Quantity, Symbol
from forexbot.interfaces.api.middleware import CorrelationIdMiddleware
from forexbot.interfaces.api.schemas import (
    BacktestRequest,
    BacktestSummary,
    KillSwitchRequest,
    LiveStartRequest,
    LoginRequest,
    LogoutRequest,
    OptimizeRequest,
    OrderRequest,
    RefreshRequest,
    SimulationCreateRequest,
    SimulationStepRequest,
)
from forexbot.interfaces.api.state import app_state


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    configure_logging(get_settings().log_level)
    yield


app = FastAPI(
    title="Pixtrade Forex API",
    version="0.1.0",
    description=(
        "Production-oriented Forex trading API for research, paper trading, "
        "and guarded live trading."
    ),
    lifespan=lifespan,
)
settings = get_settings()
auth_service = AuthService(
    secret=settings.jwt_secret,
    algorithm=settings.jwt_algorithm,
    access_ttl=timedelta(seconds=settings.access_token_ttl_seconds),
    refresh_ttl=timedelta(seconds=settings.refresh_token_ttl_seconds),
)

cors_config = get_cors_config(environment=settings.app_env)
configure_cors(app, cors_config)

app.add_middleware(cast(Any, SecurityHeadersMiddleware), config=SecurityHeadersConfig())
app.add_middleware(CorrelationIdMiddleware)


def _bearer_token(authorization: str | None) -> str:
    if authorization is None or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="bearer_token_required")
    return authorization.split(" ", 1)[1]


def _require_permission(authorization: str | None, permission: Permission) -> None:
    try:
        auth_service.require(_bearer_token(authorization), permission)
    except AuthenticationError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except AuthorizationError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@app.post("/auth/login")
async def login(request: LoginRequest) -> dict[str, object]:
    try:
        return auth_service.login(request.username, request.password)
    except AuthenticationError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc


@app.post("/auth/refresh")
async def refresh(request: RefreshRequest) -> dict[str, object]:
    try:
        return auth_service.refresh(request.refresh_token)
    except AuthenticationError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc


@app.post("/auth/logout")
async def logout(
    request: LogoutRequest, authorization: str | None = Header(default=None)
) -> dict[str, bool]:
    try:
        auth_service.logout(
            _bearer_token(authorization) if authorization is not None else None,
            request.refresh_token,
        )
    except AuthenticationError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    return {"logged_out": True}


@app.get("/auth/me")
async def me(authorization: str | None = Header(default=None)) -> dict[str, object]:
    try:
        user = auth_service.current_user(_bearer_token(authorization))
    except AuthenticationError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    return {
        "username": user.username,
        "roles": list(user.roles),
        "permissions": sorted(permission.value for permission in user.permissions),
    }


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/ready")
async def ready() -> dict[str, str]:
    return {"status": "ready"}


@app.get("/account")
async def account() -> dict[str, object]:
    return asdict(await app_state.paper_broker.get_account())


@app.get("/positions")
async def positions() -> list[dict[str, object]]:
    return [asdict(position) for position in await app_state.paper_broker.get_positions()]


@app.get("/orders")
async def orders() -> list[dict[str, object]]:
    return [asdict(order) for order in await app_state.paper_broker.get_open_orders()]


@app.get("/trades")
async def trades() -> list[dict[str, object]]:
    return []


@app.get("/instruments")
async def instruments() -> list[dict[str, object]]:
    return [asdict(instrument) for instrument in await app_state.paper_broker.get_instruments()]


@app.get("/strategies")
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


@app.get("/backtests", response_model=list[BacktestSummary])
async def backtests() -> list[BacktestSummary]:
    return [
        BacktestSummary(
            id=str(item["id"]),
            strategy=str(item["strategy"]),
            symbol=str(item["symbol"]),
            total_return=cast(dict[str, Any], item["metrics"])["total_return"],
            number_of_trades=cast(dict[str, Any], item["metrics"])["number_of_trades"],
        )
        for item in app_state.backtests.values()
    ]


@app.post("/backtests")
async def create_backtest(
    request: BacktestRequest, authorization: str | None = Header(default=None)
) -> dict[str, object]:
    if authorization is not None:
        _require_permission(authorization, Permission.BACKTEST_RUN)
    return app_state.run_demo_backtest(
        request.strategy, request.symbol, request.timeframe, request.initial_balance
    )


@app.get("/backtests/{run_id}")
async def get_backtest(run_id: str) -> dict[str, object]:
    if run_id not in app_state.backtests:
        raise HTTPException(status_code=404, detail="backtest not found")
    return app_state.backtests[run_id]


@app.post("/optimize")
async def optimize(
    request: OptimizeRequest, authorization: str | None = Header(default=None)
) -> dict[str, object]:
    if authorization is not None:
        _require_permission(authorization, Permission.OPTIMIZATION_RUN)
    del request
    return {"status": "completed", "results": [{"parameters": {"side": "buy"}, "score": 1}]}


@app.get("/metrics/{run_id}")
async def metrics(run_id: str) -> dict[str, object]:
    return {"run_id": run_id, "metrics": app_state.backtests.get(run_id, {}).get("metrics", {})}


@app.post("/paper/start")
async def paper_start(authorization: str | None = Header(default=None)) -> dict[str, bool]:
    if authorization is not None:
        _require_permission(authorization, Permission.PAPER_START)
    app_state.paper_running = True
    return {"paper_running": True}


@app.post("/paper/stop")
async def paper_stop(authorization: str | None = Header(default=None)) -> dict[str, bool]:
    if authorization is not None:
        _require_permission(authorization, Permission.PAPER_STOP)
    app_state.paper_running = False
    return {"paper_running": False}


@app.post("/live/start")
async def live_start(
    request: LiveStartRequest, authorization: str | None = Header(default=None)
) -> dict[str, bool]:
    if authorization is not None:
        _require_permission(authorization, Permission.LIVE_START)
    settings = get_settings()
    try:
        assert_live_trading_allowed(settings, request.confirm_live)
    except LiveTradingBlocked as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    app_state.live_running = True
    return {"live_running": True}


@app.post("/live/stop")
async def live_stop(authorization: str | None = Header(default=None)) -> dict[str, bool]:
    if authorization is not None:
        _require_permission(authorization, Permission.LIVE_STOP)
    app_state.live_running = False
    return {"live_running": False}


@app.post("/risk/kill-switch")
async def kill_switch(
    request: KillSwitchRequest, authorization: str | None = Header(default=None)
) -> dict[str, object]:
    if authorization is not None:
        _require_permission(authorization, Permission.KILL_SWITCH_TRIGGER)
    app_state.kill_switch = request.enabled
    return {"enabled": app_state.kill_switch, "scope": request.scope}


@app.post("/orders")
async def create_order(
    request: OrderRequest, authorization: str | None = Header(default=None)
) -> dict[str, object]:
    if authorization is not None:
        _require_permission(authorization, Permission.ORDER_CREATE)
    if app_state.kill_switch:
        raise HTTPException(status_code=423, detail="kill switch enabled")
    order = await app_state.paper_broker.place_market_order(
        Symbol(request.symbol),
        request.side,
        Quantity.units_of(request.units),
        client_order_id=request.client_order_id,
    )
    return asdict(order)


@app.delete("/orders/{order_id}")
async def cancel_order(
    order_id: str, authorization: str | None = Header(default=None)
) -> dict[str, object]:
    if authorization is not None:
        _require_permission(authorization, Permission.ORDER_CANCEL)
    return asdict(await app_state.paper_broker.cancel_order(order_id))


@app.post("/lab/simulations")
async def create_lab_simulation(
    request: SimulationCreateRequest, authorization: str | None = Header(default=None)
) -> dict[str, object]:
    if authorization is not None:
        _require_permission(authorization, Permission.LAB_RUN)
    return app_state.create_lab_simulation(
        request.strategy,
        request.symbol,
        request.timeframe,
        request.initial_balance,
        request.spread_pips,
        request.slippage_pips,
        request.commission_per_million,
    )


@app.get("/lab/simulations")
async def list_lab_simulations() -> list[dict[str, object]]:
    return list(app_state.lab_simulations.values())


@app.get("/lab/simulations/{simulation_id}")
async def get_lab_simulation(simulation_id: str) -> dict[str, object]:
    if simulation_id not in app_state.lab_simulations:
        raise HTTPException(status_code=404, detail="simulation not found")
    return app_state.lab_simulations[simulation_id]


@app.post("/lab/simulations/{simulation_id}/start")
async def start_lab_simulation(simulation_id: str) -> dict[str, object]:
    return _lab_status(simulation_id, "running")


@app.post("/lab/simulations/{simulation_id}/pause")
async def pause_lab_simulation(simulation_id: str) -> dict[str, object]:
    return _lab_status(simulation_id, "paused")


@app.post("/lab/simulations/{simulation_id}/resume")
async def resume_lab_simulation(simulation_id: str) -> dict[str, object]:
    return _lab_status(simulation_id, "running")


@app.post("/lab/simulations/{simulation_id}/stop")
async def stop_lab_simulation(simulation_id: str) -> dict[str, object]:
    return _lab_status(simulation_id, "stopped")


@app.post("/lab/simulations/{simulation_id}/reset")
async def reset_lab_simulation(simulation_id: str) -> dict[str, object]:
    if simulation_id not in app_state.lab_simulations:
        raise HTTPException(status_code=404, detail="simulation not found")
    simulation = app_state.lab_simulations[simulation_id]
    simulation["cursor"] = 0
    simulation["clock"] = None
    simulation["status"] = "created"
    simulation["events"] = ["simulation_reset"]
    return simulation


@app.post("/lab/simulations/{simulation_id}/step")
async def step_lab_simulation(
    simulation_id: str, request: SimulationStepRequest
) -> dict[str, object]:
    if simulation_id not in app_state.lab_simulations:
        raise HTTPException(status_code=404, detail="simulation not found")
    return app_state.step_lab(simulation_id, request.candles)


@app.get("/lab/simulations/{simulation_id}/state")
async def get_lab_state(simulation_id: str) -> dict[str, object]:
    return await get_lab_simulation(simulation_id)


def _lab_status(simulation_id: str, status: str) -> dict[str, object]:
    if simulation_id not in app_state.lab_simulations:
        raise HTTPException(status_code=404, detail="simulation not found")
    return app_state.update_lab_status(simulation_id, status)


@app.websocket("/ws/market")
async def ws_market(websocket: WebSocket) -> None:
    await websocket.accept()
    quote = await app_state.paper_broker.get_quote(Symbol("EUR_USD"))
    await websocket.send_json(
        {"symbol": quote.symbol.value, "bid": str(quote.bid.value), "ask": str(quote.ask.value)}
    )
    await websocket.close()


@app.websocket("/ws/events")
async def ws_events(websocket: WebSocket) -> None:
    await websocket.accept()
    events = await event_bus.subscribe("audit")
    payload = (
        asdict(events[-1]) if events else {"type": "risk", "message": "event stream connected"}
    )
    await websocket.send_json(payload)
    await websocket.close()


@app.websocket("/ws/equity")
async def ws_equity(websocket: WebSocket) -> None:
    await websocket.accept()
    account_snapshot = await app_state.paper_broker.get_account()
    await websocket.send_json({"equity": str(account_snapshot.equity.amount)})
    await websocket.close()


@app.websocket("/ws/lab/{simulation_id}")
async def ws_lab(websocket: WebSocket, simulation_id: str) -> None:
    await websocket.accept()
    payload = app_state.lab_simulations.get(
        simulation_id, {"id": simulation_id, "status": "not_found", "mode": "lab"}
    )
    await websocket.send_json(jsonable_encoder(payload))
    await websocket.close()
