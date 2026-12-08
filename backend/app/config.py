from dataclasses import dataclass, field
import logging
import os

DEFAULT_CORS_ORIGINS = "http://localhost:5173,http://127.0.0.1:5173"
VALID_LOG_LEVELS = {"CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG"}


def _normalize_log_level(raw_level: str) -> str:
    cleaned = raw_level.strip().upper()
    if cleaned in VALID_LOG_LEVELS:
        return cleaned
    if cleaned == "WARN":
        return "WARNING"
    return "INFO"


def _normalize_optional_str(raw_value: str | None) -> str | None:
    if raw_value is None:
        return None
    stripped = raw_value.strip()
    return stripped or None


@dataclass(frozen=True)
class Settings:
    """Application settings loaded from environment variables."""

    app_env: str = "development"
    log_level: str = "INFO"
    cors_origins: tuple[str, ...] = (
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    )
    database_url: str | None = None
    jwt_secret_key: str | None = field(default=None, repr=False)
    access_token_expire_minutes: int = 60
    openai_api_key: str | None = field(default=None, repr=False)
    openai_model: str = "gpt-6-luna"
    openai_timeout_seconds: int = 30
    ai_daily_request_limit: int = 25

    def __post_init__(self) -> None:
        if self.access_token_expire_minutes <= 0:
            raise ValueError("ACCESS_TOKEN_EXPIRE_MINUTES müsbət olmalıdır")
        if self.openai_timeout_seconds <= 0:
            raise ValueError("OPENAI_TIMEOUT_SECONDS müsbət olmalıdır")
        if self.ai_daily_request_limit <= 0:
            raise ValueError("RAHAT_AI_DAILY_REQUEST_LIMIT müsbət olmalıdır")
        if not self.openai_model.strip():
            raise ValueError("OPENAI_MODEL boş ola bilməz")

        if self.app_env.strip().lower() in {"production", "prod"}:
            if not self.jwt_secret_key or not self.jwt_secret_key.strip():
                raise RuntimeError(
                    "Production mühitində JWT_SECRET_KEY mütləq təyin edilməlidir"
                )

    @classmethod
    def from_env(cls) -> "Settings":
        """Build settings from process environment variables."""
        app_env = (os.getenv("APP_ENV") or "").strip()
        if not app_env:
            app_env = (os.getenv("ENVIRONMENT") or "").strip()
        if not app_env:
            app_env = "development"

        log_level = _normalize_log_level(os.getenv("LOG_LEVEL", "INFO"))
        raw_origins = os.getenv("CORS_ORIGINS", DEFAULT_CORS_ORIGINS)
        cors_origins = _parse_cors_origins(raw_origins)
        database_url = _normalize_optional_str(os.getenv("DATABASE_URL"))
        openai_api_key = _normalize_optional_str(os.getenv("OPENAI_API_KEY"))
        openai_model = (os.getenv("OPENAI_MODEL") or "gpt-6-luna").strip()
        try:
            openai_timeout_seconds = int(os.getenv("OPENAI_TIMEOUT_SECONDS", "30"))
            ai_daily_request_limit = int(os.getenv("RAHAT_AI_DAILY_REQUEST_LIMIT", "25"))
        except ValueError as exc:
            raise ValueError("AI konfiqurasiya hədləri tam ədəd olmalıdır") from exc

        jwt_secret_key = _normalize_optional_str(os.getenv("JWT_SECRET_KEY"))
        if jwt_secret_key is None:
            jwt_secret_key = _normalize_optional_str(os.getenv("SECRET_KEY"))

        raw_expiry = os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60").strip()
        try:
            access_token_expire_minutes = int(raw_expiry)
        except ValueError as exc:
            raise ValueError(
                "ACCESS_TOKEN_EXPIRE_MINUTES tam ədəd olmalıdır"
            ) from exc

        return cls(
            app_env=app_env,
            log_level=log_level,
            cors_origins=cors_origins,
            database_url=database_url,
            jwt_secret_key=jwt_secret_key,
            access_token_expire_minutes=access_token_expire_minutes,
            openai_api_key=openai_api_key,
            openai_model=openai_model,
            openai_timeout_seconds=openai_timeout_seconds,
            ai_daily_request_limit=ai_daily_request_limit,
        )


def _parse_cors_origins(raw_origins: str) -> tuple[str, ...]:
    origins = [origin.strip() for origin in raw_origins.split(",") if origin.strip()]
    return tuple(origins)


def configure_logging(log_level: str) -> logging.Logger:
    """Configure application logging once and return the app logger."""
    resolved_level = getattr(logging, _normalize_log_level(log_level), logging.INFO)
    root_logger = logging.getLogger()
    if not root_logger.handlers:
        logging.basicConfig(
            level=resolved_level,
            format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
        )
    root_logger.setLevel(resolved_level)

    app_logger = logging.getLogger("rahat_oyren")
    app_logger.setLevel(resolved_level)
    return app_logger
