from fastapi.testclient import TestClient

from forexbot.interfaces.api.main import app


def test_correlation_id_middleware_sets_response_header() -> None:
    client = TestClient(app)

    response = client.get("/health", headers={"x-correlation-id": "cid-test"})

    assert response.headers["x-correlation-id"] == "cid-test"


def test_live_start_reports_specific_guard() -> None:
    client = TestClient(app)
    login = client.post(
        "/auth/login", json={"email": "admin@pixtrade.local", "password": "Pixtrade2026!"}
    )

    response = client.post(
        "/live/start",
        json={"confirm_live": True},
        headers={"Authorization": f"Bearer {login.json()['access_token']}"},
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "live_mode_disabled"
