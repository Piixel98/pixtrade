from fastapi import APIRouter, Header, HTTPException

from forexbot.application.security import Permission
from forexbot.interfaces.api.dependencies import require_permission
from forexbot.interfaces.api.schemas import SimulationCreateRequest, SimulationStepRequest
from forexbot.interfaces.api.state import app_state

router = APIRouter(prefix="/lab", tags=["lab"])


@router.post("/simulations")
async def create_lab_simulation(
    request: SimulationCreateRequest, authorization: str | None = Header(default=None)
) -> dict[str, object]:
    if authorization is not None:
        require_permission(authorization, Permission.LAB_RUN)
    return app_state.create_lab_simulation(
        request.strategy,
        request.symbol,
        request.timeframe,
        request.initial_balance,
        request.spread_pips,
        request.slippage_pips,
        request.commission_per_million,
    )


@router.get("/simulations")
async def list_lab_simulations() -> list[dict[str, object]]:
    return list(app_state.lab_simulations.values())


@router.get("/simulations/{simulation_id}")
async def get_lab_simulation(simulation_id: str) -> dict[str, object]:
    if simulation_id not in app_state.lab_simulations:
        raise HTTPException(status_code=404, detail="simulation not found")
    return app_state.lab_simulations[simulation_id]


@router.post("/simulations/{simulation_id}/start")
async def start_lab_simulation(simulation_id: str) -> dict[str, object]:
    return _lab_status(simulation_id, "running")


@router.post("/simulations/{simulation_id}/pause")
async def pause_lab_simulation(simulation_id: str) -> dict[str, object]:
    return _lab_status(simulation_id, "paused")


@router.post("/simulations/{simulation_id}/resume")
async def resume_lab_simulation(simulation_id: str) -> dict[str, object]:
    return _lab_status(simulation_id, "running")


@router.post("/simulations/{simulation_id}/stop")
async def stop_lab_simulation(simulation_id: str) -> dict[str, object]:
    return _lab_status(simulation_id, "stopped")


@router.post("/simulations/{simulation_id}/reset")
async def reset_lab_simulation(simulation_id: str) -> dict[str, object]:
    if simulation_id not in app_state.lab_simulations:
        raise HTTPException(status_code=404, detail="simulation not found")
    simulation = app_state.lab_simulations[simulation_id]
    simulation["cursor"] = 0
    simulation["clock"] = None
    simulation["status"] = "created"
    simulation["events"] = ["simulation_reset"]
    return simulation


@router.post("/simulations/{simulation_id}/step")
async def step_lab_simulation(
    simulation_id: str, request: SimulationStepRequest
) -> dict[str, object]:
    if simulation_id not in app_state.lab_simulations:
        raise HTTPException(status_code=404, detail="simulation not found")
    return app_state.step_lab(simulation_id, request.candles)


@router.get("/simulations/{simulation_id}/state")
async def get_lab_state(simulation_id: str) -> dict[str, object]:
    return await get_lab_simulation(simulation_id)


def _lab_status(simulation_id: str, status: str) -> dict[str, object]:
    if simulation_id not in app_state.lab_simulations:
        raise HTTPException(status_code=404, detail="simulation not found")
    return app_state.update_lab_status(simulation_id, status)
