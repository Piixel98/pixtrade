from fastapi.testclient import TestClient

from forexbot.application.security import ROLE_PERMISSIONS, Permission, seed_users
from forexbot.interfaces.api.main import app


def login(client: TestClient, email: str, password: str) -> dict[str, object]:
    response = client.post("/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200
    return dict(response.json())


def bearer(token: object) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_login_success_and_me() -> None:
    client = TestClient(app)
    session = login(client, "admin@pixtrade.local", "Pixtrade2026!")

    response = client.get("/auth/me", headers=bearer(session["access_token"]))

    assert response.status_code == 200
    assert response.json()["email"] == "admin@pixtrade.local"
    assert "Admin" in response.json()["roles"]


def test_login_failure_and_account_lockout() -> None:
    client = TestClient(app)

    for _ in range(5):
        response = client.post(
            "/auth/login", json={"email": "viewer@pixtrade.local", "password": "wrong"}
        )
        assert response.status_code == 401

    response = client.post(
        "/auth/login", json={"email": "viewer@pixtrade.local", "password": "Viewer2026!"}
    )

    assert response.status_code == 401


def test_refresh_token_rotation_and_reuse_detection() -> None:
    client = TestClient(app)
    session = login(client, "trader@pixtrade.local", "Trader2026!")

    refreshed = client.post("/auth/refresh", json={"refresh_token": session["refresh_token"]})
    reused = client.post("/auth/refresh", json={"refresh_token": session["refresh_token"]})

    assert refreshed.status_code == 200
    assert refreshed.json()["refresh_token"] != session["refresh_token"]
    assert reused.status_code == 401
    assert reused.json()["detail"] == "refresh_reuse_detected"


def test_logout_revokes_access_token() -> None:
    client = TestClient(app)
    session = login(client, "quant@pixtrade.local", "Quant2026!")

    logout = client.post(
        "/auth/logout",
        json={"refresh_token": session["refresh_token"]},
        headers=bearer(session["access_token"]),
    )
    me = client.get("/auth/me", headers=bearer(session["access_token"]))

    assert logout.status_code == 200
    assert me.status_code == 401


def test_rbac_permission_allow_and_deny() -> None:
    client = TestClient(app)
    admin = login(client, "admin@pixtrade.local", "Pixtrade2026!")
    viewer = login(client, "risk@pixtrade.local", "Risk2026!")

    allowed = client.post(
        "/backtests",
        json={"strategy": "baseline_buy_hold"},
        headers=bearer(admin["access_token"]),
    )
    denied = client.post(
        "/backtests",
        json={"strategy": "baseline_buy_hold"},
        headers=bearer(viewer["access_token"]),
    )

    assert allowed.status_code == 200
    assert denied.status_code == 403


def test_protected_route_requires_token() -> None:
    client = TestClient(app)

    response = client.post("/backtests", json={"strategy": "baseline_buy_hold"})

    assert response.status_code == 401


def test_seeded_users_have_expected_roles() -> None:
    expected = {
        "admin@pixtrade.local": "Admin",
        "trader@pixtrade.local": "Trader",
        "quant@pixtrade.local": "Quant/Researcher",
        "risk@pixtrade.local": "Risk Manager",
        "viewer@pixtrade.local": "Viewer",
    }

    assert {user.email: user.role for user in seed_users()} == expected
    assert Permission.DASHBOARD_VIEW in ROLE_PERMISSIONS["Viewer"]
