from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "EnergyIQ AI"
    app_version: str = "1.0.0"
    environment: str = "development"
    log_level: str = "INFO"

    # Comma-separated list of allowed browser origins.
    frontend_url: str = "http://localhost:3000"

    # Data and model locations (defaults resolve relative to the repo).
    energyiq_data_dir: str | None = None
    energyiq_model_dir: str | None = None

    # Supabase
    supabase_url: str | None = None
    supabase_anon_key: str | None = None
    supabase_service_role_key: str | None = None
    supabase_jwt_secret: str | None = None

    # AI advisor
    ai_provider: str = "gemini"
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-2.5-flash"
    qwen_api_key: str | None = None
    qwen_model: str = "qwen-plus"
    qwen_base_url: str = "https://dashscope-intl.aliyuncs.com/compatible-mode/v1"
    ai_timeout_seconds: float = 30.0

    # Abuse protection
    rate_limit_per_minute: int = 120
    advisor_rate_limit_per_minute: int = 20
    # Number of reverse proxies (e.g. Nginx) in front of the app; 0 = direct.
    trusted_proxy_count: int = 0
    max_request_bytes: int = 256_000

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.frontend_url.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
