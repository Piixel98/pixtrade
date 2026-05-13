from __future__ import annotations

from collections.abc import Callable
from datetime import timedelta
from typing import Annotated

from fastapi import Header, HTTPException

from forexbot.application.security import (
    AuthenticationError,
    AuthorizationError,
    AuthService,
    AuthUser,
    Permission,
)
from forexbot.application.user_settings import UserSettingsService
from forexbot.config.settings import get_settings

settings = get_settings()
auth_service = AuthService(
    secret=settings.jwt_secret,
    algorithm=settings.jwt_algorithm,
    access_ttl=timedelta(seconds=settings.access_token_ttl_seconds),
    refresh_ttl=timedelta(seconds=settings.refresh_token_ttl_seconds),
)
user_settings_service = UserSettingsService()


def bearer_token(authorization: str | None) -> str:
    if authorization is None or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="bearer_token_required")
    return authorization.split(" ", 1)[1]


def get_current_user(
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
) -> AuthUser:
    try:
        return auth_service.current_user(bearer_token(authorization))
    except AuthenticationError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc


def require_permission(permission: Permission) -> Callable[[str | None], AuthUser]:
    def guard(
        authorization: Annotated[str | None, Header(alias="Authorization")] = None,
    ) -> AuthUser:
        try:
            return auth_service.require(bearer_token(authorization), permission)
        except AuthenticationError as exc:
            raise HTTPException(status_code=401, detail=str(exc)) from exc
        except AuthorizationError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc

    return guard


def assert_permission(authorization: str | None, permission: Permission) -> None:
    try:
        auth_service.require(bearer_token(authorization), permission)
    except AuthenticationError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except AuthorizationError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
