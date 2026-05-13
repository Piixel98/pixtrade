from __future__ import annotations

from datetime import timedelta

from fastapi import HTTPException

from forexbot.application.security import (
    AuthenticationError,
    AuthorizationError,
    AuthService,
    Permission,
)
from forexbot.config.settings import get_settings

settings = get_settings()
auth_service = AuthService(
    secret=settings.jwt_secret,
    algorithm=settings.jwt_algorithm,
    access_ttl=timedelta(seconds=settings.access_token_ttl_seconds),
    refresh_ttl=timedelta(seconds=settings.refresh_token_ttl_seconds),
)


def bearer_token(authorization: str | None) -> str:
    if authorization is None or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="bearer_token_required")
    return authorization.split(" ", 1)[1]


def require_permission(authorization: str | None, permission: Permission) -> None:
    try:
        auth_service.require(bearer_token(authorization), permission)
    except AuthenticationError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except AuthorizationError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
