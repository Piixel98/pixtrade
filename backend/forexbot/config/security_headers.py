from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field

from fastapi import FastAPI, Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.cors import CORSMiddleware
from starlette.responses import Response


@dataclass(slots=True)
class CORSConfig:
    allow_origins: list[str] = field(default_factory=lambda: ["http://localhost:3000"])
    allow_credentials: bool = True
    allow_methods: list[str] = field(
        default_factory=lambda: ["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"]
    )
    allow_headers: list[str] = field(
        default_factory=lambda: [
            "Accept",
            "Accept-Language",
            "Content-Type",
            "Authorization",
            "X-Requested-With",
        ]
    )
    expose_headers: list[str] = field(default_factory=lambda: ["X-Correlation-ID"])
    max_age: int = 600


@dataclass(slots=True)
class SecurityHeadersConfig:
    enable_xss_protection: bool = True
    enable_frame_options: bool = True
    enable_content_type_options: bool = True
    enable_csp: bool = True
    enable_hsts: bool = False
    enable_permissions_policy: bool = True
    frame_options: str = "DENY"
    referrer_policy: str = "strict-origin-when-cross-origin"
    csp_directives: str | None = None
    hsts_max_age: int = 31_536_000
    hsts_include_subdomains: bool = True


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: FastAPI, config: SecurityHeadersConfig | None = None):
        super().__init__(app)
        self.config = config or SecurityHeadersConfig()

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        response = await call_next(request)
        if self.config.enable_xss_protection:
            response.headers["X-XSS-Protection"] = "1; mode=block"
        if self.config.enable_frame_options:
            response.headers["X-Frame-Options"] = self.config.frame_options
        if self.config.enable_content_type_options:
            response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = self.config.referrer_policy
        if self.config.enable_csp:
            response.headers["Content-Security-Policy"] = self.config.csp_directives or (
                "default-src 'self'; "
                "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
                "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
                "img-src 'self' data: https:; "
                "font-src 'self' data:; "
                "connect-src 'self' http://localhost:3000 ws://localhost:3000; "
                "frame-ancestors 'none';"
            )
        if self.config.enable_hsts:
            hsts = f"max-age={self.config.hsts_max_age}"
            if self.config.hsts_include_subdomains:
                hsts = f"{hsts}; includeSubDomains"
            response.headers["Strict-Transport-Security"] = hsts
        if self.config.enable_permissions_policy:
            response.headers["Permissions-Policy"] = (
                "geolocation=(), microphone=(), camera=(), payment=(), usb=()"
            )
        return response


def get_cors_config(environment: str) -> CORSConfig:
    if environment == "production":
        return CORSConfig(allow_origins=["https://app.pixtrade.example"], max_age=3600)
    if environment == "staging":
        return CORSConfig(
            allow_origins=["https://staging.pixtrade.example", "http://localhost:3000"],
        )
    return CORSConfig(allow_origins=["http://localhost:3000", "https://localhost:3000"])


def configure_cors(app: FastAPI, cors_config: CORSConfig | None = None) -> None:
    config = cors_config or CORSConfig()
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.allow_origins,
        allow_credentials=config.allow_credentials,
        allow_methods=config.allow_methods,
        allow_headers=config.allow_headers,
        expose_headers=config.expose_headers,
        max_age=config.max_age,
    )
