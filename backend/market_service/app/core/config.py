from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="", extra="ignore")

    app_name: str = "market-service"
    app_env: str = "local"
    app_host: str = "0.0.0.0"
    app_port: int = 8002
    app_log_level: str = "INFO"
    app_cors_origins: str = "*"

    market_data_provider: str = "auto"
    ccxt_exchange: str = "binance"
    ccxt_enable_rate_limit: bool = True
    ccxt_default_quote: str = "USDT"
    binance_base_urls: str = "https://api.binance.com,https://api1.binance.com,https://api2.binance.com,https://api3.binance.com,https://data-api.binance.vision"

    @property
    def binance_base_url_list(self) -> list[str]:
        raw = (self.binance_base_urls or "").strip()
        return [u.strip() for u in raw.split(",") if u.strip()]

    @property
    def cors_origins(self) -> list[str]:
        raw = (self.app_cors_origins or "").strip()
        if not raw:
            return []
        if raw == "*":
            return ["*"]
        return [origin.strip() for origin in raw.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()

