from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from shared.models import Environment


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: Environment = "local"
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


@lru_cache
def get_settings() -> Settings:
    return Settings()
