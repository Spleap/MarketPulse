from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="", extra="ignore")

    app_name: str = "llm-service"
    app_env: str = "local"
    app_host: str = "0.0.0.0"
    app_port: int = 8001
    app_log_level: str = "INFO"
    app_cors_origins: str = "*"
    openai_api_key: str | None = None
    openrouter_api_key: str | None = None

    llm_provider: str = "dmx"
    dmx_base_url: str = "https://www.dmxapi.cn/v1"
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    llm_model: str = "mimo-v2-flash-free"
    llm_reasoning_effort: str = "none"

    search_enabled: bool = True
    search_max_results: int = 6
    search_fetch_top_pages: int = 3
    search_timeout_s: float = 12.0
    search_user_agent: str = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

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

