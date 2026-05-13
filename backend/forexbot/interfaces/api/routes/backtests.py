from typing import Any, cast

from fastapi import APIRouter, Header, HTTPException

from forexbot.application.security import Permission
from forexbot.interfaces.api.dependencies import require_permission
from forexbot.interfaces.api.schemas import BacktestRequest, BacktestSummary, OptimizeRequest
from forexbot.interfaces.api.state import app_state

router = APIRouter(tags=["research"])


@router.get("/backtests", response_model=list[BacktestSummary])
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


@router.post("/backtests")
async def create_backtest(
    request: BacktestRequest, authorization: str | None = Header(default=None)
) -> dict[str, object]:
    if authorization is not None:
        require_permission(authorization, Permission.BACKTEST_RUN)
    return app_state.run_demo_backtest(
        request.strategy, request.symbol, request.timeframe, request.initial_balance
    )


@router.get("/backtests/{run_id}")
async def get_backtest(run_id: str) -> dict[str, object]:
    if run_id not in app_state.backtests:
        raise HTTPException(status_code=404, detail="backtest not found")
    return app_state.backtests[run_id]


@router.post("/optimize")
async def optimize(
    request: OptimizeRequest, authorization: str | None = Header(default=None)
) -> dict[str, object]:
    if authorization is not None:
        require_permission(authorization, Permission.OPTIMIZATION_RUN)
    del request
    return {"status": "completed", "results": [{"parameters": {"side": "buy"}, "score": 1}]}


@router.get("/metrics/{run_id}")
async def metrics(run_id: str) -> dict[str, object]:
    return {"run_id": run_id, "metrics": app_state.backtests.get(run_id, {}).get("metrics", {})}
