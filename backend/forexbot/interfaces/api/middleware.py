from collections.abc import Awaitable, Callable
from uuid import uuid4

import structlog
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from forexbot.application.events import event_bus

logger = structlog.get_logger(__name__)


class CorrelationIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        correlation_id = request.headers.get("x-correlation-id", str(uuid4()))
        structlog.contextvars.bind_contextvars(correlation_id=correlation_id)
        response = await call_next(request)
        response.headers["x-correlation-id"] = correlation_id
        await event_bus.publish(
            "audit",
            {
                "source": "api",
                "message": f"{request.method} {request.url.path} {response.status_code}",
                "correlation_id": correlation_id,
            },
        )
        logger.info("request_completed", method=request.method, path=request.url.path)
        structlog.contextvars.clear_contextvars()
        return response
