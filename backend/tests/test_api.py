from decimal import Decimal

from fastapi.testclient import TestClient

from forexbot.interfaces.api.main import app


def auth_headers(client: TestClient, email: str = "admin@pixtrade.local") -> dict[str, str]:
    response = client.post("/auth/login", json={"email": email, "password": "Pixtrade2026!"})
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_api_can_run_backtest_and_read_metrics() -> None:
    client = TestClient(app)

    created = client.post(
        "/backtests",
        json={"strategy": "baseline_buy_hold"},
        headers=auth_headers(client),
    ).json()
    run_id = created["id"]

    assert client.get("/backtests").json()[0]["id"] == run_id
    assert Decimal(client.get(f"/metrics/{run_id}").json()["metrics"]["number_of_trades"]) >= 1


def test_live_start_requires_confirmation() -> None:
    client = TestClient(app)

    response = client.post(
        "/live/start",
        json={"broker": "oanda", "confirm_live": False},
        headers=auth_headers(client),
    )

    assert response.status_code == 403


def test_kill_switch_blocks_order_creation() -> None:
    client = TestClient(app)
    admin_headers = auth_headers(client)
    trader_login = client.post(
        "/auth/login", json={"email": "trader@pixtrade.local", "password": "Trader2026!"}
    )
    trader_headers = {"Authorization": f"Bearer {trader_login.json()['access_token']}"}
    client.post("/risk/kill-switch", json={"enabled": True}, headers=admin_headers)

    response = client.post(
        "/orders",
        json={"symbol": "EUR_USD", "side": "buy", "units": 1000},
        headers=trader_headers,
    )

    assert response.status_code == 423
    client.post("/risk/kill-switch", json={"enabled": False}, headers=admin_headers)


def test_market_websocket_streams_quote() -> None:
    client = TestClient(app)

    with client.websocket_connect("/ws/market") as websocket:
        message = websocket.receive_json()

    assert message["symbol"] == "EUR_USD"
