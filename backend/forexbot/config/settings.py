from functools import lru_cache
from typing import Literal

from pydantic import AliasChoices, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: Literal["local", "test", "staging", "production"] = "local"
    log_level: str = "INFO"
    database_url: str = "postgresql+psycopg://pixtrade:pixtrade@localhost:5432/pixtrade"
    redis_url: str | None = "redis://localhost:6379/0"
    account_currency: str = "USD"
    initial_balance: float = 100_000
    live_mode: bool = False
    read_only: bool = False
    oanda_api_url: str = "https://api-fxpractice.oanda.com/v3"
    oanda_account_id: str | None = None
    oanda_api_token: SecretStr | None = None
    ibkr_host: str = "127.0.0.1"
    ibkr_port: int = 7497
    ibkr_client_id: int = 77
    mt5_login: str | None = None
    mt5_server: str | None = None
    mt5_password: SecretStr | None = None
    request_timeout_seconds: float = Field(default=15.0, gt=0)
    jwt_secret: str = Field(
        default="change-me-local-development-secret",
        validation_alias=AliasChoices("JWT_SECRET", "jwt_secret"),
    )
    jwt_algorithm: Literal["HS256"] = Field(
        default="HS256", validation_alias=AliasChoices("JWT_ALGORITHM", "jwt_algorithm")
    )
    access_token_ttl_seconds: int = Field(
        default=900,
        validation_alias=AliasChoices("ACCESS_TOKEN_TTL", "ACCESS_TOKEN_TTL_SECONDS"),
    )
    refresh_token_ttl_seconds: int = Field(
        default=1_209_600,
        validation_alias=AliasChoices("REFRESH_TOKEN_TTL", "REFRESH_TOKEN_TTL_SECONDS"),
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
