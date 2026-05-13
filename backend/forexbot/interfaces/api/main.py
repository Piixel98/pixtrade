from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any, cast

from fastapi import FastAPI

from forexbot.config.logging import configure_logging
from forexbot.config.security_headers import (
    SecurityHeadersConfig,
    SecurityHeadersMiddleware,
    configure_cors,
    get_cors_config,
)
from forexbot.config.settings import get_settings
from forexbot.interfaces.api.middleware import CorrelationIdMiddleware
from forexbot.interfaces.api.routes import auth, backtests, health, lab, trading, users, websockets


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    configure_logging(get_settings().log_level)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Pixtrade Forex API",
        version="0.1.0",
        description=(
            "Production-oriented Forex trading API for research, paper trading, "
            "and guarded live trading."
        ),
        lifespan=lifespan,
    )

    configure_cors(app, get_cors_config(environment=settings.app_env))
    app.add_middleware(cast(Any, SecurityHeadersMiddleware), config=SecurityHeadersConfig())
    app.add_middleware(CorrelationIdMiddleware)

    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(trading.router)
    app.include_router(backtests.router)
    app.include_router(lab.router)
    app.include_router(users.router)
    app.include_router(websockets.router)
    return app


app = create_app()
