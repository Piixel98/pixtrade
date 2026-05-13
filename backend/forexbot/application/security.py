from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from typing import Any

from forexbot.config.settings import Settings


class Permission(StrEnum):
    DASHBOARD_VIEW = "dashboard:view"
    MARKET_VIEW = "market:view"
    CHARTS_VIEW = "charts:view"
    WATCHLIST_MANAGE = "watchlist:manage"
    STRATEGY_VIEW = "strategy:view"
    STRATEGY_MANAGE = "strategy:manage"
    BACKTEST_RUN = "backtest:run"
    OPTIMIZATION_RUN = "optimization:run"
    LAB_RUN = "lab:run"
    PAPER_START = "paper:start"
    PAPER_STOP = "paper:stop"
    LIVE_START = "live:start"
    LIVE_STOP = "live:stop"
    ORDER_CREATE = "order:create"
    ORDER_CANCEL = "order:cancel"
    POSITION_CLOSE = "position:close"
    RISK_VIEW = "risk:view"
    RISK_MANAGE = "risk:manage"
    KILL_SWITCH_TRIGGER = "kill_switch:trigger"
    BROKER_VIEW = "broker:view"
    BROKER_MANAGE = "broker:manage"
    USER_VIEW = "user:view"
    USER_MANAGE = "user:manage"
    ROLE_MANAGE = "role:manage"
    AUDIT_VIEW = "audit:view"
    SETTINGS_MANAGE = "settings:manage"


ROLE_PERMISSIONS: dict[str, set[Permission]] = {
    "Admin": set(Permission),
    "Trader": {
        Permission.DASHBOARD_VIEW,
        Permission.MARKET_VIEW,
        Permission.CHARTS_VIEW,
        Permission.WATCHLIST_MANAGE,
        Permission.STRATEGY_VIEW,
        Permission.BACKTEST_RUN,
        Permission.LAB_RUN,
        Permission.PAPER_START,
        Permission.PAPER_STOP,
        Permission.LIVE_START,
        Permission.LIVE_STOP,
        Permission.ORDER_CREATE,
        Permission.ORDER_CANCEL,
        Permission.POSITION_CLOSE,
        Permission.RISK_VIEW,
        Permission.BROKER_VIEW,
    },
    "Quant/Researcher": {
        Permission.DASHBOARD_VIEW,
        Permission.MARKET_VIEW,
        Permission.CHARTS_VIEW,
        Permission.STRATEGY_VIEW,
        Permission.STRATEGY_MANAGE,
        Permission.BACKTEST_RUN,
        Permission.OPTIMIZATION_RUN,
        Permission.LAB_RUN,
        Permission.RISK_VIEW,
    },
    "Risk Manager": {
        Permission.DASHBOARD_VIEW,
        Permission.MARKET_VIEW,
        Permission.RISK_VIEW,
        Permission.RISK_MANAGE,
        Permission.KILL_SWITCH_TRIGGER,
        Permission.AUDIT_VIEW,
    },
    "Viewer": {
        Permission.DASHBOARD_VIEW,
        Permission.MARKET_VIEW,
        Permission.CHARTS_VIEW,
        Permission.STRATEGY_VIEW,
        Permission.RISK_VIEW,
        Permission.BROKER_VIEW,
    },
}


class LiveTradingBlocked(PermissionError):
    """Raised when live trading guard rails reject a request."""


class AuthenticationError(PermissionError):
    """Raised when credentials or tokens are invalid."""


class AuthorizationError(PermissionError):
    """Raised when an authenticated user lacks a required permission."""


@dataclass(frozen=True, slots=True)
class AuthUser:
    username: str
    roles: tuple[str, ...]

    @property
    def permissions(self) -> set[Permission]:
        permissions: set[Permission] = set()
        for role in self.roles:
            permissions.update(ROLE_PERMISSIONS.get(role, set()))
        return permissions


@dataclass(slots=True)
class RefreshSession:
    username: str
    token_hash: str
    expires_at: datetime
    revoked: bool = False


@dataclass(slots=True)
class AuthService:
    secret: str
    algorithm: str = "HS256"
    access_ttl: timedelta = timedelta(minutes=15)
    refresh_ttl: timedelta = timedelta(days=14)
    users: dict[str, tuple[str, tuple[str, ...]]] = field(default_factory=dict)
    refresh_sessions: dict[str, RefreshSession] = field(default_factory=dict)
    failed_attempts: dict[str, int] = field(default_factory=dict)
    revoked_access_jti: set[str] = field(default_factory=set)

    def __post_init__(self) -> None:
        if not self.users:
            self.users["admin"] = (hash_password("admin-change-me"), ("Admin",))

    def login(self, username: str, password: str) -> dict[str, Any]:
        if self.failed_attempts.get(username, 0) >= 5:
            raise AuthenticationError("account_locked")
        stored = self.users.get(username)
        if stored is None or not verify_password(password, stored[0]):
            self.failed_attempts[username] = self.failed_attempts.get(username, 0) + 1
            raise AuthenticationError("invalid_credentials")
        self.failed_attempts.pop(username, None)
        user = AuthUser(username=username, roles=stored[1])
        return self._issue_pair(user)

    def refresh(self, refresh_token: str) -> dict[str, Any]:
        payload = self.decode(refresh_token)
        if payload.get("typ") != "refresh":
            raise AuthenticationError("invalid_token_type")
        session_id = str(payload["sid"])
        session = self.refresh_sessions.get(session_id)
        if session is None or session.expires_at < datetime.now(UTC):
            raise AuthenticationError("refresh_not_found")
        token_hash = _sha256(refresh_token)
        if session.revoked or not hmac.compare_digest(session.token_hash, token_hash):
            if session is not None:
                session.revoked = True
            raise AuthenticationError("refresh_reuse_detected")
        session.revoked = True
        roles = self.users[session.username][1]
        return self._issue_pair(AuthUser(session.username, roles))

    def logout(self, access_token: str | None, refresh_token: str | None) -> None:
        if access_token:
            payload = self.decode(access_token)
            self.revoked_access_jti.add(str(payload["jti"]))
        if refresh_token:
            payload = self.decode(refresh_token)
            session = self.refresh_sessions.get(str(payload.get("sid")))
            if session is not None:
                session.revoked = True

    def require(self, token: str, permission: Permission) -> AuthUser:
        user = self.current_user(token)
        if permission not in user.permissions:
            raise AuthorizationError(permission.value)
        return user

    def current_user(self, token: str) -> AuthUser:
        payload = self.decode(token)
        if payload.get("typ") != "access":
            raise AuthenticationError("invalid_token_type")
        if str(payload["jti"]) in self.revoked_access_jti:
            raise AuthenticationError("token_revoked")
        username = str(payload["sub"])
        stored = self.users.get(username)
        if stored is None:
            raise AuthenticationError("user_not_found")
        return AuthUser(username=username, roles=stored[1])

    def decode(self, token: str) -> dict[str, Any]:
        try:
            header_b64, payload_b64, signature_b64 = token.split(".")
            signed = f"{header_b64}.{payload_b64}".encode()
            expected = _b64(hmac.new(self.secret.encode(), signed, hashlib.sha256).digest())
            if not hmac.compare_digest(expected, signature_b64):
                raise AuthenticationError("bad_signature")
            payload = json.loads(_unb64(payload_b64))
        except (ValueError, json.JSONDecodeError) as exc:
            raise AuthenticationError("malformed_token") from exc
        if datetime.fromtimestamp(int(payload["exp"]), UTC) < datetime.now(UTC):
            raise AuthenticationError("token_expired")
        return dict(payload)

    def _issue_pair(self, user: AuthUser) -> dict[str, Any]:
        access_jti = secrets.token_urlsafe(16)
        session_id = secrets.token_urlsafe(16)
        access = self._encode(user, "access", self.access_ttl, access_jti, session_id)
        refresh = self._encode(
            user, "refresh", self.refresh_ttl, secrets.token_urlsafe(16), session_id
        )
        self.refresh_sessions[session_id] = RefreshSession(
            username=user.username,
            token_hash=_sha256(refresh),
            expires_at=datetime.now(UTC) + self.refresh_ttl,
        )
        return {
            "access_token": access,
            "refresh_token": refresh,
            "token_type": "bearer",
            "expires_in": int(self.access_ttl.total_seconds()),
            "roles": list(user.roles),
            "permissions": sorted(permission.value for permission in user.permissions),
        }

    def _encode(
        self, user: AuthUser, token_type: str, ttl: timedelta, jti: str, session_id: str
    ) -> str:
        now = datetime.now(UTC)
        header = {"alg": self.algorithm, "typ": "JWT"}
        payload = {
            "sub": user.username,
            "roles": list(user.roles),
            "typ": token_type,
            "sid": session_id,
            "jti": jti,
            "iat": int(now.timestamp()),
            "exp": int((now + ttl).timestamp()),
        }
        signed = f"{_b64_json(header)}.{_b64_json(payload)}"
        signature = _b64(hmac.new(self.secret.encode(), signed.encode(), hashlib.sha256).digest())
        return f"{signed}.{signature}"


def assert_live_trading_allowed(settings: Settings, confirm_live: bool) -> None:
    if settings.read_only:
        raise LiveTradingBlocked("read_only")
    if not settings.live_mode:
        raise LiveTradingBlocked("live_mode_disabled")
    if not confirm_live:
        raise LiveTradingBlocked("confirm_live_required")


def hash_password(password: str, salt: str | None = None) -> str:
    selected_salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), selected_salt.encode(), 310_000)
    return f"pbkdf2_sha256${selected_salt}${base64.b64encode(digest).decode()}"


def verify_password(password: str, encoded: str) -> bool:
    _, salt, digest = encoded.split("$", 2)
    return hmac.compare_digest(hash_password(password, salt), encoded)


def _sha256(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def _b64_json(value: dict[str, Any]) -> str:
    return _b64(json.dumps(value, separators=(",", ":"), sort_keys=True).encode())


def _b64(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode()


def _unb64(value: str) -> bytes:
    padding = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(value + padding)
