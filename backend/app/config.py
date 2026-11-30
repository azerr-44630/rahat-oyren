from dataclasses import dataclass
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
    cors_origins: tuple[str, ...] = ("http://localhost:5173", "http://127.0.0.1:5173")
    database_url: str | None = None

    @classmethod
    def from_env(cls) -> "Settings":
        """Build settings from process environment variables."""
        app_env = os.getenv("APP_ENV", "development").strip() or "development"
        log_level = _normalize_log_level(os.getenv("LOG_LEVEL", "INFO"))
        raw_origins = os.getenv("CORS_ORIGINS", DEFAULT_CORS_ORIGINS)
        cors_origins = _parse_cors_origins(raw_origins)
        database_url = _normalize_optional_str(os.getenv("DATABASE_URL"))
        return cls(
            app_env=app_env,
            log_level=log_level,
            cors_origins=cors_origins,
            database_url=database_url,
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
