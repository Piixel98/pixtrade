from fastapi.testclient import TestClient

from forexbot.interfaces.api.main import app


def login(
    client: TestClient,
    email: str = "admin@pixtrade.local",
    password: str = "Pixtrade2026!",
) -> dict[str, object]:
    response = client.post("/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200
    return dict(response.json())


def bearer(token: object) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_get_and_update_profile_without_changing_email() -> None:
    client = TestClient(app)
    session = login(client)

    profile = client.get("/users/me/profile", headers=bearer(session["access_token"]))
    updated = client.patch(
        "/users/me/profile",
        json={"display_name": "Ops Admin", "email": "other@pixtrade.local"},
        headers=bearer(session["access_token"]),
    )

    assert profile.status_code == 200
    assert profile.json()["email"] == "admin@pixtrade.local"
    assert updated.status_code == 200
    assert updated.json()["display_name"] == "Ops Admin"
    assert updated.json()["email"] == "admin@pixtrade.local"


def test_get_and_update_user_settings() -> None:
    client = TestClient(app)
    session = login(client, "trader@pixtrade.local", "Trader2026!")

    current = client.get("/users/me/settings", headers=bearer(session["access_token"]))
    updated = client.patch(
        "/users/me/preferences",
        json={"values": {"default_currency": "EUR", "auto_refresh_interval": 30}},
        headers=bearer(session["access_token"]),
    )

    assert current.status_code == 200
    assert updated.status_code == 200
    assert updated.json()["preferences"]["default_currency"] == "EUR"
    assert updated.json()["preferences"]["auto_refresh_interval"] == 30


def test_trading_defaults_validation() -> None:
    client = TestClient(app)
    session = login(client)

    response = client.patch(
        "/users/me/trading-defaults",
        json={"values": {"default_lot_size": 0}},
        headers=bearer(session["access_token"]),
    )

    assert response.status_code == 422


def test_change_password_wrong_current_password() -> None:
    client = TestClient(app)
    session = login(client, "quant@pixtrade.local", "Quant2026!")

    response = client.post(
        "/users/me/change-password",
        json={"current_password": "wrong", "new_password": "NewQuant2026!"},
        headers=bearer(session["access_token"]),
    )

    assert response.status_code == 401


def test_sessions_list_and_revoke_others() -> None:
    client = TestClient(app)
    first = login(client, "risk@pixtrade.local", "Risk2026!")
    second = login(client, "risk@pixtrade.local", "Risk2026!")

    listed = client.get("/users/me/sessions", headers=bearer(second["access_token"]))
    revoked = client.post(
        "/users/me/sessions/revoke-others", headers=bearer(second["access_token"])
    )
    reused = client.post("/auth/refresh", json={"refresh_token": first["refresh_token"]})

    assert listed.status_code == 200
    assert len(listed.json()["sessions"]) >= 2
    assert revoked.status_code == 200
    assert revoked.json()["revoked"] >= 1
    assert reused.status_code == 401


def test_settings_requires_permissions() -> None:
    client = TestClient(app)

    response = client.get("/users/me/settings")

    assert response.status_code == 401
