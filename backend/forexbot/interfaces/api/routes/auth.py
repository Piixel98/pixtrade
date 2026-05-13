from fastapi import APIRouter, Header, HTTPException

from forexbot.application.security import AuthenticationError
from forexbot.interfaces.api.dependencies import auth_service, bearer_token
from forexbot.interfaces.api.schemas import LoginRequest, LogoutRequest, RefreshRequest

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login")
async def login(request: LoginRequest) -> dict[str, object]:
    try:
        return auth_service.login(request.username, request.password)
    except AuthenticationError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc


@router.post("/refresh")
async def refresh(request: RefreshRequest) -> dict[str, object]:
    try:
        return auth_service.refresh(request.refresh_token)
    except AuthenticationError as exc:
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
    except AuthenticationError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    return {"logged_out": True}


@router.get("/me")
async def me(authorization: str | None = Header(default=None)) -> dict[str, object]:
    try:
        user = auth_service.current_user(bearer_token(authorization))
    except AuthenticationError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    return {
        "username": user.username,
        "roles": list(user.roles),
        "permissions": sorted(permission.value for permission in user.permissions),
    }
