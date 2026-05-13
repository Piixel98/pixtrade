from fastapi import APIRouter, Header, HTTPException

from forexbot.application.events import event_bus
from forexbot.application.security import AuthenticationError
from forexbot.interfaces.api.dependencies import auth_service, bearer_token, get_current_user
from forexbot.interfaces.api.schemas import (
    AuthUserResponse,
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    TokenResponse,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
async def login(request: LoginRequest) -> dict[str, object]:
    try:
        response = auth_service.login(request.principal, request.password)
        await event_bus.publish(
            "audit",
            {"source": "auth", "message": f"login_success:{request.principal}"},
        )
        return response
    except AuthenticationError as exc:
        await event_bus.publish(
            "audit",
            {"source": "auth", "message": f"login_failure:{request.principal}:{exc}"},
        )
        raise HTTPException(status_code=401, detail="invalid_credentials") from exc


@router.post("/refresh", response_model=TokenResponse)
async def refresh(request: RefreshRequest) -> dict[str, object]:
    try:
        response = auth_service.refresh(request.refresh_token)
        await event_bus.publish("audit", {"source": "auth", "message": "refresh_success"})
        return response
    except AuthenticationError as exc:
        if str(exc) == "refresh_reuse_detected":
            await event_bus.publish(
                "audit", {"source": "auth", "message": "refresh_reuse_detected"}
            )
        raise HTTPException(status_code=401, detail=str(exc)) from exc


@router.post("/logout")
async def logout(
    request: LogoutRequest, authorization: str | None = Header(default=None)
) -> dict[str, bool]:
    try:
        auth_service.logout(
            bearer_token(authorization) if authorization is not None else None,
            request.refresh_token,
        )
        await event_bus.publish("audit", {"source": "auth", "message": "logout"})
    except AuthenticationError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    return {"logged_out": True}


@router.get("/me", response_model=AuthUserResponse)
async def me(authorization: str | None = Header(default=None)) -> dict[str, object]:
    user = get_current_user(authorization)
    return {
        "email": user.email,
        "roles": list(user.roles),
        "permissions": sorted(permission.value for permission in user.permissions),
    }
