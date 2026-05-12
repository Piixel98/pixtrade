from decimal import Decimal

from fastapi.testclient import TestClient

from forexbot.interfaces.api.main import app


def test_api_can_run_backtest_and_read_metrics() -> None:
    client = TestClient(app)

    created = client.post("/backtests", json={"strategy": "baseline_buy_hold"}).json()
    run_id = created["id"]

    assert client.get("/backtests").json()[0]["id"] == run_id
    assert Decimal(client.get(f"/metrics/{run_id}").json()["metrics"]["number_of_trades"]) >= 1


def test_live_start_requires_confirmation() -> None:
    client = TestClient(app)

    response = client.post("/live/start", json={"broker": "oanda", "confirm_live": False})

    assert response.status_code == 403


def test_kill_switch_blocks_order_creation() -> None:
    client = TestClient(app)
    client.post("/risk/kill-switch", json={"enabled": True})

    response = client.post("/orders", json={"symbol": "EUR_USD", "side": "buy", "units": 1000})

    assert response.status_code == 423
    client.post("/risk/kill-switch", json={"enabled": False})


def test_market_websocket_streams_quote() -> None:
    client = TestClient(app)

    with client.websocket_connect("/ws/market") as websocket:
        message = websocket.receive_json()

    assert message["symbol"] == "EUR_USD"
