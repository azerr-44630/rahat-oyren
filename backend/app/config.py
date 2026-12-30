from dataclasses import dataclass, field
import logging
import math
import os
from urllib.parse import urlsplit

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


def _parse_bool(raw_value: str, *, name: str) -> bool:
    cleaned = raw_value.strip().lower()
    if cleaned in {"1", "true", "yes", "on"}:
        return True
    if cleaned in {"0", "false", "no", "off"}:
        return False
    raise ValueError(f"{name} boolean dəyər olmalıdır")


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
    rahat_ai_secondary_api_key: str | None = field(default=None, repr=False)
    rahat_ai_secondary_base_url: str | None = None
    rahat_ai_secondary_model: str | None = None
    openai_timeout_seconds: int = 30
    rahat_ai_total_timeout_seconds: int = 22
    rahat_ai_provider_timeout_seconds: int = 10
    rahat_ai_circuit_failure_threshold: int = 3
    rahat_ai_circuit_reset_seconds: int = 20
    ai_daily_request_limit: int = 25
    rse_enabled: bool = False
    rse_service_url: str | None = None
    rse_service_token: str | None = field(default=None, repr=False)
    rse_timeout_seconds: int = 10
    rahat_ai_local_enabled: bool = False
    rahat_ai_teacher_review_enabled: bool = False
    rahat_ai_verified_corpus_path: str | None = None
    rahat_ai_tokenizer_path: str | None = None
    rahat_ai_model_dir: str | None = None
    rahat_ai_local_exact_match_lr: float | None = field(default=None, repr=False)
    rahat_ai_local_supported_threshold: float = 0.95
    rahat_ai_local_refuted_threshold: float = 0.05
    rahat_ai_local_prior: float = 0.5
    rahat_ai_local_max_new_tokens: int = 96
    rahat_ai_local_top_k: int = 3
    rahat_ai_local_device: str = "cpu"

    def __post_init__(self) -> None:
        if self.access_token_expire_minutes <= 0:
            raise ValueError("ACCESS_TOKEN_EXPIRE_MINUTES müsbət olmalıdır")
        if self.openai_timeout_seconds <= 0:
            raise ValueError("OPENAI_TIMEOUT_SECONDS müsbət olmalıdır")
        if self.rahat_ai_total_timeout_seconds <= 0:
            raise ValueError("RAHAT_AI_TOTAL_TIMEOUT_SECONDS müsbət olmalıdır")
        if not 0 < self.rahat_ai_provider_timeout_seconds <= self.rahat_ai_total_timeout_seconds:
            raise ValueError("RAHAT_AI_PROVIDER_TIMEOUT_SECONDS ümumi vaxt büdcəsindən böyük ola bilməz")
        if self.rahat_ai_circuit_failure_threshold <= 0:
            raise ValueError("RAHAT_AI_CIRCUIT_FAILURE_THRESHOLD müsbət olmalıdır")
        if self.rahat_ai_circuit_reset_seconds <= 0:
            raise ValueError("RAHAT_AI_CIRCUIT_RESET_SECONDS müsbət olmalıdır")
        if self.ai_daily_request_limit <= 0:
            raise ValueError("RAHAT_AI_DAILY_REQUEST_LIMIT müsbət olmalıdır")
        if not self.openai_model.strip():
            raise ValueError("OPENAI_MODEL boş ola bilməz")
        if self.rahat_ai_secondary_api_key is not None and not self.rahat_ai_secondary_api_key.strip():
            raise ValueError("RAHAT_AI_SECONDARY_API_KEY boş ola bilməz")
        if self.rahat_ai_secondary_model is not None and not self.rahat_ai_secondary_model.strip():
            raise ValueError("RAHAT_AI_SECONDARY_MODEL boş ola bilməz")
        if self.rahat_ai_secondary_base_url:
            parsed_secondary_url = urlsplit(self.rahat_ai_secondary_base_url)
            if (
                parsed_secondary_url.scheme not in {"http", "https"}
                or not parsed_secondary_url.hostname
                or parsed_secondary_url.username
                or parsed_secondary_url.password
                or parsed_secondary_url.query
                or parsed_secondary_url.fragment
            ):
                raise ValueError("RAHAT_AI_SECONDARY_BASE_URL etibarlı HTTP(S) URL olmalıdır")
            if self.app_env.strip().lower() in {"production", "prod"} and parsed_secondary_url.scheme != "https":
                raise RuntimeError("Production mühitində secondary AI provider HTTPS istifadə etməlidir")
        if any((self.rahat_ai_secondary_api_key, self.rahat_ai_secondary_base_url, self.rahat_ai_secondary_model)):
            if not all((self.rahat_ai_secondary_api_key, self.rahat_ai_secondary_base_url, self.rahat_ai_secondary_model)):
                raise RuntimeError("Secondary AI provider üçün API key, base URL və model birlikdə təyin edilməlidir")
        if self.rse_timeout_seconds <= 0:
            raise ValueError("RSE_TIMEOUT_SECONDS müsbət olmalıdır")
        if (
            isinstance(self.rahat_ai_local_max_new_tokens, bool)
            or not isinstance(self.rahat_ai_local_max_new_tokens, int)
            or self.rahat_ai_local_max_new_tokens <= 0
        ):
            raise ValueError("RAHAT_AI_LOCAL_MAX_NEW_TOKENS müsbət tam ədəd olmalıdır")
        if (
            isinstance(self.rahat_ai_local_top_k, bool)
            or not isinstance(self.rahat_ai_local_top_k, int)
            or not 1 <= self.rahat_ai_local_top_k <= 20
        ):
            raise ValueError("RAHAT_AI_LOCAL_TOP_K 1–20 aralığında olmalıdır")
        for name, value in (
            ("RAHAT_AI_LOCAL_SUPPORTED_THRESHOLD", self.rahat_ai_local_supported_threshold),
            ("RAHAT_AI_LOCAL_REFUTED_THRESHOLD", self.rahat_ai_local_refuted_threshold),
            ("RAHAT_AI_LOCAL_PRIOR", self.rahat_ai_local_prior),
        ):
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                raise ValueError(f"{name} sonlu rəqəm olmalıdır")
        if not (
            0 < self.rahat_ai_local_refuted_threshold
            < self.rahat_ai_local_supported_threshold
            < 1
        ):
            raise ValueError("RAHAT_AI_LOCAL hədləri 0 < refuted < supported < 1 şərtini ödəməlidir")
        if not 0 < self.rahat_ai_local_prior < 1:
            raise ValueError("RAHAT_AI_LOCAL_PRIOR 0 ilə 1 arasında olmalıdır")
        if self.rahat_ai_local_exact_match_lr is not None:
            if (
                isinstance(self.rahat_ai_local_exact_match_lr, bool)
                or not isinstance(self.rahat_ai_local_exact_match_lr, (int, float))
                or not math.isfinite(self.rahat_ai_local_exact_match_lr)
                or self.rahat_ai_local_exact_match_lr <= 1
            ):
                raise ValueError("RAHAT_AI_LOCAL_EXACT_MATCH_LR kalibrə edilmiş, 1-dən böyük sonlu rəqəm olmalıdır")
        if not isinstance(self.rahat_ai_teacher_review_enabled, bool):
            raise ValueError("RAHAT_AI_TEACHER_REVIEW_ENABLED boolean olmalıdır")
        if not isinstance(self.rahat_ai_local_enabled, bool):
            raise ValueError("RAHAT_AI_LOCAL_ENABLED boolean olmalıdır")
        if self.rahat_ai_local_device not in {"cpu", "cuda", "auto"}:
            raise ValueError("RAHAT_AI_LOCAL_DEVICE cpu, cuda və ya auto olmalıdır")
        for name, value in (
            ("RAHAT_AI_VERIFIED_CORPUS_PATH", self.rahat_ai_verified_corpus_path),
            ("RAHAT_AI_TOKENIZER_PATH", self.rahat_ai_tokenizer_path),
            ("RAHAT_AI_MODEL_DIR", self.rahat_ai_model_dir),
        ):
            if value is not None and not value.strip():
                raise ValueError(f"{name} boş ola bilməz")
        if self.rahat_ai_local_enabled:
            if not (self.openai_api_key or self.rahat_ai_secondary_api_key):
                raise RuntimeError("RAHAT_AI_LOCAL_ENABLED üçün moderasiya/fallback AI provider API açarı tələb olunur")
            if not all((
                self.rahat_ai_verified_corpus_path,
                self.rahat_ai_tokenizer_path,
                self.rahat_ai_model_dir,
            )):
                raise RuntimeError("Local Rahat AI üçün verified corpus, tokenizer və model yolları tələb olunur")
            if self.rahat_ai_local_exact_match_lr is None:
                raise RuntimeError("Local Rahat AI üçün held-out müəllim auditi ilə kalibrə edilmiş likelihood ratio tələb olunur")

        if self.rse_enabled:
            if not self.rse_service_url:
                raise RuntimeError("RSE_ENABLED aktivdirsə RSE_SERVICE_URL tələb olunur")
            if not self.rse_service_token or not self.rse_service_token.strip():
                raise RuntimeError("RSE_ENABLED aktivdirsə RSE_SERVICE_TOKEN tələb olunur")
            parsed_rse_url = urlsplit(self.rse_service_url)
            if (
                parsed_rse_url.scheme not in {"http", "https"}
                or not parsed_rse_url.hostname
                or parsed_rse_url.username
                or parsed_rse_url.password
                or parsed_rse_url.query
                or parsed_rse_url.fragment
            ):
                raise ValueError("RSE_SERVICE_URL etibarlı HTTP(S) servis URL-i olmalıdır")
            if self.app_env.strip().lower() in {"production", "prod"}:
                if parsed_rse_url.scheme != "https":
                    raise RuntimeError("Production mühitində RSE_SERVICE_URL HTTPS olmalıdır")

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
        rahat_ai_secondary_api_key = _normalize_optional_str(os.getenv("RAHAT_AI_SECONDARY_API_KEY"))
        rahat_ai_secondary_base_url = _normalize_optional_str(os.getenv("RAHAT_AI_SECONDARY_BASE_URL"))
        rahat_ai_secondary_model = _normalize_optional_str(os.getenv("RAHAT_AI_SECONDARY_MODEL"))
        try:
            openai_timeout_seconds = int(os.getenv("OPENAI_TIMEOUT_SECONDS", "30"))
            rahat_ai_total_timeout_seconds = int(os.getenv("RAHAT_AI_TOTAL_TIMEOUT_SECONDS", "22"))
            rahat_ai_provider_timeout_seconds = int(os.getenv("RAHAT_AI_PROVIDER_TIMEOUT_SECONDS", "10"))
            rahat_ai_circuit_failure_threshold = int(os.getenv("RAHAT_AI_CIRCUIT_FAILURE_THRESHOLD", "3"))
            rahat_ai_circuit_reset_seconds = int(os.getenv("RAHAT_AI_CIRCUIT_RESET_SECONDS", "20"))
            ai_daily_request_limit = int(os.getenv("RAHAT_AI_DAILY_REQUEST_LIMIT", "25"))
            rse_timeout_seconds = int(os.getenv("RSE_TIMEOUT_SECONDS", "10"))
        except ValueError as exc:
            raise ValueError("AI və RSE konfiqurasiya hədləri tam ədəd olmalıdır") from exc

        rse_enabled = _parse_bool(os.getenv("RSE_ENABLED", "false"), name="RSE_ENABLED")
        rse_service_url = _normalize_optional_str(os.getenv("RSE_SERVICE_URL"))
        rse_service_token = _normalize_optional_str(os.getenv("RSE_SERVICE_TOKEN"))

        rahat_ai_teacher_review_enabled = _parse_bool(
            os.getenv("RAHAT_AI_TEACHER_REVIEW_ENABLED", "false"),
            name="RAHAT_AI_TEACHER_REVIEW_ENABLED",
        )
        rahat_ai_local_enabled = _parse_bool(
            os.getenv("RAHAT_AI_LOCAL_ENABLED", "false"),
            name="RAHAT_AI_LOCAL_ENABLED",
        )
        rahat_ai_verified_corpus_path = _normalize_optional_str(
            os.getenv("RAHAT_AI_VERIFIED_CORPUS_PATH")
        )
        rahat_ai_tokenizer_path = _normalize_optional_str(
            os.getenv("RAHAT_AI_TOKENIZER_PATH")
        )
        rahat_ai_model_dir = _normalize_optional_str(os.getenv("RAHAT_AI_MODEL_DIR"))
        raw_likelihood_ratio = _normalize_optional_str(
            os.getenv("RAHAT_AI_LOCAL_EXACT_MATCH_LR")
        )
        try:
            rahat_ai_local_exact_match_lr = (
                float(raw_likelihood_ratio) if raw_likelihood_ratio is not None else None
            )
            rahat_ai_local_supported_threshold = float(
                os.getenv("RAHAT_AI_LOCAL_SUPPORTED_THRESHOLD", "0.95")
            )
            rahat_ai_local_refuted_threshold = float(
                os.getenv("RAHAT_AI_LOCAL_REFUTED_THRESHOLD", "0.05")
            )
            rahat_ai_local_prior = float(os.getenv("RAHAT_AI_LOCAL_PRIOR", "0.5"))
            rahat_ai_local_max_new_tokens = int(
                os.getenv("RAHAT_AI_LOCAL_MAX_NEW_TOKENS", "96")
            )
            rahat_ai_local_top_k = int(os.getenv("RAHAT_AI_LOCAL_TOP_K", "3"))
        except ValueError as exc:
            raise ValueError("RAHAT_AI_LOCAL konfiqurasiya rəqəmləri düzgün formatda olmalıdır") from exc
        rahat_ai_local_device = (
            os.getenv("RAHAT_AI_LOCAL_DEVICE", "cpu").strip().lower()
        )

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
            rahat_ai_secondary_api_key=rahat_ai_secondary_api_key,
            rahat_ai_secondary_base_url=rahat_ai_secondary_base_url,
            rahat_ai_secondary_model=rahat_ai_secondary_model,
            openai_timeout_seconds=openai_timeout_seconds,
            rahat_ai_total_timeout_seconds=rahat_ai_total_timeout_seconds,
            rahat_ai_provider_timeout_seconds=rahat_ai_provider_timeout_seconds,
            rahat_ai_circuit_failure_threshold=rahat_ai_circuit_failure_threshold,
            rahat_ai_circuit_reset_seconds=rahat_ai_circuit_reset_seconds,
            ai_daily_request_limit=ai_daily_request_limit,
            rse_enabled=rse_enabled,
            rse_service_url=rse_service_url,
            rse_service_token=rse_service_token,
            rse_timeout_seconds=rse_timeout_seconds,
            rahat_ai_local_enabled=rahat_ai_local_enabled,
            rahat_ai_teacher_review_enabled=rahat_ai_teacher_review_enabled,
            rahat_ai_verified_corpus_path=rahat_ai_verified_corpus_path,
            rahat_ai_tokenizer_path=rahat_ai_tokenizer_path,
            rahat_ai_model_dir=rahat_ai_model_dir,
            rahat_ai_local_exact_match_lr=rahat_ai_local_exact_match_lr,
            rahat_ai_local_supported_threshold=rahat_ai_local_supported_threshold,
            rahat_ai_local_refuted_threshold=rahat_ai_local_refuted_threshold,
            rahat_ai_local_prior=rahat_ai_local_prior,
            rahat_ai_local_max_new_tokens=rahat_ai_local_max_new_tokens,
            rahat_ai_local_top_k=rahat_ai_local_top_k,
            rahat_ai_local_device=rahat_ai_local_device,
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
