from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field

from forexbot.application.events import event_bus
from forexbot.application.security import AuthenticationError, AuthUser, Permission
from forexbot.application.user_settings import (
    SettingsValidationError,
    profile_to_dict,
    settings_to_dict,
)
from forexbot.interfaces.api.dependencies import (
    auth_service,
    bearer_token,
    get_current_user,
    require_permission,
    user_settings_service,
)

router = APIRouter(prefix="/users/me", tags=["users"])


class UserProfileResponse(BaseModel):
    user_id: str
    email: str
    roles: list[str]
    created_at: str
    first_name: str
    last_name: str
    display_name: str
    phone_number: str
    timezone: str
    locale: str
    job_title: str
    company: str
    avatar_initials: str
    avatar_color: str
    last_password_change_at: str | None


class UserProfileUpdateRequest(BaseModel):
    first_name: str | None = Field(default=None, max_length=128)
    last_name: str | None = Field(default=None, max_length=128)
    display_name: str | None = Field(default=None, max_length=128)
    phone_number: str | None = Field(default=None, max_length=32)
    timezone: str | None = Field(default=None, max_length=64)
    locale: str | None = Field(default=None, max_length=16)
    job_title: str | None = Field(default=None, max_length=128)
    company: str | None = Field(default=None, max_length=128)
    avatar_initials: str | None = Field(default=None, max_length=4)
    avatar_color: str | None = Field(default=None, pattern=r"^#[0-9a-fA-F]{6}$")


class UserSettingsResponse(BaseModel):
    preferences: dict[str, Any]
    trading_defaults: dict[str, Any]
    notifications: dict[str, Any]
    display: dict[str, Any]


class SettingsUpdateRequest(BaseModel):
    preferences: dict[str, Any] = Field(default_factory=dict)
    trading_defaults: dict[str, Any] = Field(default_factory=dict)
    notifications: dict[str, Any] = Field(default_factory=dict)
    display: dict[str, Any] = Field(default_factory=dict)


class SettingsSectionUpdateRequest(BaseModel):
    values: dict[str, Any] = Field(default_factory=dict)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=256)
    new_password: str = Field(min_length=12, max_length=256)


class SessionResponse(BaseModel):
    id: str
    device: str
    ip: str
    location: str
    created_at: str
    last_seen_at: str
    current: bool


class SessionListResponse(BaseModel):
    sessions: list[SessionResponse]


class RevokeOtherSessionsResponse(BaseModel):
    revoked: int


@router.get(
    "/profile",
    response_model=UserProfileResponse,
    dependencies=[Depends(require_permission(Permission.PROFILE_VIEW))],
)
async def get_profile(user: Annotated[AuthUser, Depends(get_current_user)]) -> dict[str, Any]:
    return _profile_response(user)


@router.patch(
    "/profile",
    response_model=UserProfileResponse,
    dependencies=[Depends(require_permission(Permission.PROFILE_UPDATE))],
)
async def update_profile(
    request: UserProfileUpdateRequest,
    user: Annotated[AuthUser, Depends(get_current_user)],
) -> dict[str, Any]:
    payload = request.model_dump(exclude_unset=True)
    try:
        user_settings_service.update_profile(user, payload)
    except SettingsValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    await event_bus.publish(
        "audit", {"source": "settings", "message": f"profile_updated:{user.email}"}
    )
    return _profile_response(user)


@router.get(
    "/settings",
    response_model=UserSettingsResponse,
    dependencies=[Depends(require_permission(Permission.SETTINGS_VIEW))],
)
async def get_settings(user: Annotated[AuthUser, Depends(get_current_user)]) -> dict[str, Any]:
    return settings_to_dict(user_settings_service.get_settings(user))


@router.put(
    "/settings",
    response_model=UserSettingsResponse,
    dependencies=[Depends(require_permission(Permission.SETTINGS_UPDATE))],
)
async def replace_settings(
    request: SettingsUpdateRequest,
    user: Annotated[AuthUser, Depends(get_current_user)],
) -> dict[str, Any]:
    return await _update_settings(user, request.model_dump())


@router.patch(
    "/preferences",
    response_model=UserSettingsResponse,
    dependencies=[Depends(require_permission(Permission.SETTINGS_UPDATE))],
)
async def update_preferences(
    request: SettingsSectionUpdateRequest,
    user: Annotated[AuthUser, Depends(get_current_user)],
) -> dict[str, Any]:
    return await _update_settings(user, {"preferences": request.values})


@router.patch(
    "/trading-defaults",
    response_model=UserSettingsResponse,
    dependencies=[Depends(require_permission(Permission.SETTINGS_UPDATE))],
)
async def update_trading_defaults(
    request: SettingsSectionUpdateRequest,
    user: Annotated[AuthUser, Depends(get_current_user)],
) -> dict[str, Any]:
    return await _update_settings(user, {"trading_defaults": request.values})


@router.patch(
    "/notifications",
    response_model=UserSettingsResponse,
    dependencies=[Depends(require_permission(Permission.SETTINGS_UPDATE))],
)
async def update_notifications(
    request: SettingsSectionUpdateRequest,
    user: Annotated[AuthUser, Depends(get_current_user)],
) -> dict[str, Any]:
    return await _update_settings(user, {"notifications": request.values})


@router.patch(
    "/display",
    response_model=UserSettingsResponse,
    dependencies=[Depends(require_permission(Permission.SETTINGS_UPDATE))],
)
async def update_display(
    request: SettingsSectionUpdateRequest,
    user: Annotated[AuthUser, Depends(get_current_user)],
) -> dict[str, Any]:
    return await _update_settings(user, {"display": request.values})


@router.post(
    "/change-password",
    dependencies=[Depends(require_permission(Permission.PROFILE_UPDATE))],
)
async def change_password(
    request: ChangePasswordRequest,
    user: Annotated[AuthUser, Depends(get_current_user)],
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
) -> dict[str, bool]:
    if not _strong_password(request.new_password):
        raise HTTPException(status_code=422, detail="weak_password")
    try:
        session_id = auth_service.current_session_id(bearer_token(authorization))
        auth_service.change_password(
            user.email, request.current_password, request.new_password, session_id
        )
        user_settings_service.mark_password_changed(user)
    except AuthenticationError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    await event_bus.publish(
        "audit", {"source": "settings", "message": f"password_changed:{user.email}"}
    )
    return {"changed": True}


@router.get(
    "/sessions",
    response_model=SessionListResponse,
    dependencies=[Depends(require_permission(Permission.SESSION_MANAGE))],
)
async def list_sessions(
    user: Annotated[AuthUser, Depends(get_current_user)],
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
) -> dict[str, Any]:
    session_id = auth_service.current_session_id(bearer_token(authorization))
    return {"sessions": auth_service.list_sessions(user.email, session_id)}


@router.delete(
    "/sessions/{session_id}",
    dependencies=[Depends(require_permission(Permission.SESSION_MANAGE))],
)
async def revoke_session(
    session_id: str,
    user: Annotated[AuthUser, Depends(get_current_user)],
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
) -> dict[str, bool]:
    try:
        current_session_id = auth_service.current_session_id(bearer_token(authorization))
        auth_service.revoke_session(user.email, session_id, current_session_id)
    except AuthenticationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    await event_bus.publish(
        "audit", {"source": "settings", "message": f"session_revoked:{user.email}"}
    )
    return {"revoked": True}


@router.post(
    "/sessions/revoke-others",
    response_model=RevokeOtherSessionsResponse,
    dependencies=[Depends(require_permission(Permission.SESSION_MANAGE))],
)
async def revoke_other_sessions(
    user: Annotated[AuthUser, Depends(get_current_user)],
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
) -> dict[str, int]:
    session_id = auth_service.current_session_id(bearer_token(authorization))
    revoked = auth_service.revoke_other_sessions(user.email, session_id)
    await event_bus.publish(
        "audit", {"source": "settings", "message": f"other_sessions_revoked:{user.email}"}
    )
    return {"revoked": revoked}


async def _update_settings(user: AuthUser, payload: dict[str, Any]) -> dict[str, Any]:
    try:
        settings = user_settings_service.replace_settings(user, payload)
    except SettingsValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    await event_bus.publish(
        "audit", {"source": "settings", "message": f"settings_updated:{user.email}"}
    )
    return settings_to_dict(settings)


def _profile_response(user: AuthUser) -> dict[str, Any]:
    payload = profile_to_dict(user_settings_service.get_profile(user))
    payload["roles"] = list(payload["roles"])
    return payload


def _strong_password(value: str) -> bool:
    return (
        len(value) >= 12
        and any(char.islower() for char in value)
        and any(char.isupper() for char in value)
        and any(char.isdigit() for char in value)
        and any(not char.isalnum() for char in value)
    )
