from dataclasses import asdict

from fastapi import APIRouter, WebSocket
from fastapi.encoders import jsonable_encoder

from forexbot.application.events import event_bus
from forexbot.domain.value_objects import Symbol
from forexbot.interfaces.api.state import app_state

router = APIRouter(tags=["websockets"])


@router.websocket("/ws/market")
async def ws_market(websocket: WebSocket) -> None:
    await websocket.accept()
    quote = await app_state.paper_broker.get_quote(Symbol("EUR_USD"))
    await websocket.send_json(
        {"symbol": quote.symbol.value, "bid": str(quote.bid.value), "ask": str(quote.ask.value)}
    )
    await websocket.close()


@router.websocket("/ws/events")
async def ws_events(websocket: WebSocket) -> None:
    await websocket.accept()
    events = await event_bus.subscribe("audit")
    payload = (
        asdict(events[-1]) if events else {"type": "risk", "message": "event stream connected"}
    )
    await websocket.send_json(payload)
    await websocket.close()


@router.websocket("/ws/equity")
async def ws_equity(websocket: WebSocket) -> None:
    await websocket.accept()
    account_snapshot = await app_state.paper_broker.get_account()
    await websocket.send_json({"equity": str(account_snapshot.equity.amount)})
    await websocket.close()


@router.websocket("/ws/lab/{simulation_id}")
async def ws_lab(websocket: WebSocket, simulation_id: str) -> None:
    await websocket.accept()
    payload = app_state.lab_simulations.get(
        simulation_id, {"id": simulation_id, "status": "not_found", "mode": "lab"}
    )
    await websocket.send_json(jsonable_encoder(payload))
    await websocket.close()
