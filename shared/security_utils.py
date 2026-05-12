from dataclasses import field, dataclass
from typing import Optional, List, Callable
from fastapi import Request

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from shared.models import Environment, SecurityFrameOptions
from starlette.middleware.cors import CORSMiddleware


@dataclass
class CORSConfig:
    """CORS configuration"""
    allow_origins: List[str] = field(default_factory=lambda: ["http://localhost", "https://localhost"])
    allow_credentials: bool = True
    allow_methods: List[str] = field(default_factory=lambda: ["*"])
    allow_headers: List[str] = field(default_factory=lambda: ["*"])
    expose_headers: List[str] = field(default_factory=list)
    max_age: int = 600  # 10 minutes


@dataclass
class SecurityHeadersConfig:
    """Security headers configuration"""
    enable_xss_protection: bool = True
    enable_frame_options: bool = True
    enable_content_type_options: bool = True
    enable_csp: bool = True
    enable_hsts: bool = False
    enable_permissions_policy: bool = True

    frame_options: str = SecurityFrameOptions.DENY
    referrer_policy: str = "strict-origin-when-cross-origin"

    csp_directives: Optional[str] = None
    hsts_max_age: int = 31536000  # 1 year
    hsts_include_subdomains: bool = True


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Middleware to add security headers to all responses"""

    def __init__(self, app, config: Optional[SecurityHeadersConfig] = None):
        super().__init__(app)
        self.config = config or SecurityHeadersConfig()

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)

        # XSS Protection
        if self.config.enable_xss_protection:
            response.headers["X-XSS-Protection"] = "1; mode=block"

        # Frame Options
        if self.config.enable_frame_options:
            response.headers["X-Frame-Options"] = self.config.frame_options

        # Content Type Options
        if self.config.enable_content_type_options:
            response.headers["X-Content-Type-Options"] = "nosniff"

        # Referrer Policy
        response.headers["Referrer-Policy"] = self.config.referrer_policy

        # Content Security Policy
        if self.config.enable_csp:
            csp = self.config.csp_directives or self._default_csp()
            if request.url.path.startswith("/docs") or request.url.path.startswith("/redoc"):
                csp = self._docs_csp()
            response.headers["Content-Security-Policy"] = csp

        # HSTS (only for production with HTTPS)
        if self.config.enable_hsts:
            hsts = f"max-age={self.config.hsts_max_age}"
            if self.config.hsts_include_subdomains:
                hsts += "; includeSubDomains"
            response.headers["Strict-Transport-Security"] = hsts

        # Permissions Policy
        if self.config.enable_permissions_policy:
            response.headers["Permissions-Policy"] = self._default_permissions_policy()

        return response

    def _default_csp(self) -> str:
        """Default Content Security Policy"""
        return (
            "default-src 'self'; "
            "script-src 'self'; "
            "style-src 'self'; "
            "img-src 'self' data: https:; "
            "font-src 'self' data:; "
            "connect-src 'self'; "
            "frame-ancestors 'none';"
        )

    def _docs_csp(self) -> str:
        """CSP for docs endpoints that load Swagger/ReDoc assets from CDN."""
        return (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
            "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
            "img-src 'self' data: https:; "
            "font-src 'self' data: https:; "
            "connect-src 'self' https: wss:; "
            "frame-ancestors 'none';"
        )

    def _default_permissions_policy(self) -> str:
        """Default Permissions Policy"""
        return (
            "geolocation=(), "
            "microphone=(), "
            "camera=(), "
            "payment=(), "
            "usb=(), "
            "magnetometer=(), "
            "gyroscope=(), "
            "accelerometer=()"
        )


def get_cors_config(environment: str = Environment.LOCAL) -> CORSConfig:
    """
    Get CORS configuration based on environment

    Args:
        environment: Application environment (Environments)

    Returns:
        CORSConfig: CORS configuration object
    """
    if environment == Environment.PRODUCTION:
        return CORSConfig(
            allow_origins=[
                "https://yourdomain.com",
                "https://www.yourdomain.com",
                "https://app.yourdomain.com"
            ],
            allow_credentials=True,
            allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
            allow_headers=[
                "Accept",
                "Accept-Language",
                "Content-Type",
                "Authorization",
                "X-Requested-With"
            ],
            expose_headers=["Content-Range", "X-Content-Range"],
            max_age=3600  # 1 hour
        )
    elif environment == Environment.STAGING:
        return CORSConfig(
            allow_origins=[
                "https://staging.yourdomain.com",
                "http://localhost:3000",
                "http://localhost:8080"
            ],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
            max_age=600  # 10 minutes
        )
    else:  # development
        return CORSConfig(
            allow_origins=[
                "https://localhost:3000",
                "http://localhost:3000"
            ],
            allow_credentials=True,
            allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
            allow_headers=[
                "Accept",
                "Accept-Language",
                "Content-Type",
                "Authorization",
                "X-Requested-With"
            ],
            expose_headers=["Content-Range", "X-Content-Range"],
            max_age=600  # 10 minutes
        )


def configure_cors(app, cors_config: Optional[CORSConfig] = None):
    """
    Configure CORS middleware for FastAPI application

    Args:
        app: FastAPI application instance
        cors_config: CORS configuration object
    """
    config = cors_config or CORSConfig()

    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.allow_origins,
        allow_credentials=config.allow_credentials,
        allow_methods=config.allow_methods,
        allow_headers=config.allow_headers,
        expose_headers=config.expose_headers,
        max_age=config.max_age
    )
