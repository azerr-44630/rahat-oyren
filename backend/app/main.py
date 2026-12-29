import asyncio
import logging
import os
from contextlib import asynccontextmanager
from typing import Any
from urllib.parse import urlsplit

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import config as config_module
from app import db as db_module
from app.routers import ai, assignments, audit_logs, auth, classes, documents, meetings, organizations, question_bank, safeguarding, submissions, users
from app.services.rahat_ai.chat_retention import purge_expired_ai_records_with_factory
from app.services.rahat_ai.recall_retention import purge_expired_recall_reviews_with_factory
from app.services.safeguarding_retention import purge_expired_safeguarding_referrals_with_factory
from app.services.safeguarding_retention import requeue_unstaffed_safeguarding_referrals_with_factory
from app.services.safeguarding_retention import escalate_unacknowledged_safeguarding_referrals
from app.services.safeguarding_retention import requeue_unstaffed_safeguarding_referrals
from app.services.safeguarding_notifications import process_pending_safeguarding_notifications


def _validate_safeguarding_email_configuration() -> None:
    provider = os.getenv("EMAIL_PROVIDER", "smtp").strip().lower()
    sender = (os.getenv("EMAIL_FROM_ADDRESS") or "").strip()
    if provider == "smtp":
        sender = sender or (os.getenv("SMTP_FROM_EMAIL") or "").strip()
        ready = bool((os.getenv("SMTP_HOST") or "").strip() and sender)
    elif provider == "resend":
        sender = sender or (os.getenv("RESEND_FROM_EMAIL") or "").strip()
        ready = bool((os.getenv("RESEND_API_KEY") or "").strip() and sender)
    else:
        raise RuntimeError(
            "Safeguarding referrals require EMAIL_PROVIDER=smtp or EMAIL_PROVIDER=resend"
        )
    if not ready:
        raise RuntimeError(
            "Safeguarding referrals require a configured email provider and sender address"
        )


logger = logging.getLogger("rahat_oyren.api")
CHAT_SESSION_CLEANUP_INTERVAL_SECONDS = 60 * 60
SAFEGUARDING_NOTIFICATION_INTERVAL_SECONDS = 60


def _process_safeguarding_notification_batch(session_factory, acknowledgement_sla_minutes: int) -> dict[str, int]:
    with session_factory() as db:
        requeued = requeue_unstaffed_safeguarding_referrals(db)
        escalated = escalate_unacknowledged_safeguarding_referrals(
            db, acknowledgement_sla_minutes
        )
        delivery = process_pending_safeguarding_notifications(db)
        db.commit()
        return {**delivery, "requeued": requeued, "escalated": escalated}


async def _run_safeguarding_notification_worker(session_factory, settings) -> None:
    """Deliver generic staff alerts and enforce the configured acknowledgement SLA."""
    while True:
        await asyncio.sleep(SAFEGUARDING_NOTIFICATION_INTERVAL_SECONDS)
        try:
            result = await asyncio.to_thread(
                _process_safeguarding_notification_batch,
                session_factory,
                settings.safeguarding_ack_sla_minutes,
            )
            if any(result.values()):
                logger.info("Safeguarding notification batch: %s", result)
        except Exception:
            logger.exception("Safeguarding notification worker failed")


async def _run_chat_session_retention_worker(session_factory) -> None:
    """Periodically purge expired transcripts; request paths also purge opportunistically."""
    while True:
        await asyncio.sleep(CHAT_SESSION_CLEANUP_INTERVAL_SECONDS)
        try:
            deleted_count = await asyncio.to_thread(
                purge_expired_ai_records_with_factory,
                session_factory,
            )
            deleted_recall_count = await asyncio.to_thread(
                purge_expired_recall_reviews_with_factory,
                session_factory,
            )
            deleted_safeguarding_count = await asyncio.to_thread(
                purge_expired_safeguarding_referrals_with_factory,
                session_factory,
            )
            requeued_safeguarding_count = await asyncio.to_thread(
                requeue_unstaffed_safeguarding_referrals_with_factory,
                session_factory,
            )
            if deleted_count:
                logger.info("Purged %s expired Rahat AI records", deleted_count)
            if deleted_recall_count:
                logger.info("Purged %s expired active-recall records", deleted_recall_count)
            if deleted_safeguarding_count:
                logger.info("Purged %s expired safeguarding referrals", deleted_safeguarding_count)
            if requeued_safeguarding_count:
                logger.warning("Requeued %s safeguarding referrals with unavailable assignees", requeued_safeguarding_count)
        except Exception:
            logger.exception("Learner-data retention sweep failed")


def _resolve_settings(settings: Any | None = None) -> Any:
    if settings is not None:
        return settings
    settings_cls = getattr(config_module, "Settings")
    if hasattr(settings_cls, "from_env") and callable(settings_cls.from_env):
        return settings_cls.from_env()
    return settings_cls()


def _extract_cors_origins(resolved_settings: Any) -> list[str]:
    raw_origins = getattr(resolved_settings, "cors_origins", None)
    if raw_origins is None:
        return []
    if isinstance(raw_origins, str):
        return [item.strip() for item in raw_origins.split(",") if item.strip()]
    return [str(item).strip() for item in raw_origins if str(item).strip()]


def _validate_cors_origins(settings: Any, origins: list[str]) -> list[str]:
    environment = str(
        getattr(settings, "app_env", getattr(settings, "environment", "development"))
    ).strip().lower()
    if environment in {"production", "prod"}:
        if not origins:
            raise RuntimeError("Production mühitində CORS_ORIGINS açıq şəkildə təyin edilməlidir")
        for origin in origins:
            parsed = urlsplit(origin)
            if (
                parsed.scheme != "https"
                or not parsed.netloc
                or parsed.path
                or parsed.query
                or parsed.fragment
                or origin != f"https://{parsed.netloc}"
            ):
                raise RuntimeError(
                    "Production CORS_ORIGINS yalnız dəqiq HTTPS origin-lərindən ibarət olmalıdır"
                )
    return origins


def create_app(settings: Any | None = None) -> FastAPI:
    resolved_settings = _resolve_settings(settings)

    log_level = getattr(resolved_settings, "log_level", None)
    if log_level and hasattr(config_module, "configure_logging"):
        config_module.configure_logging(log_level)

    db_engine = None
    session_factory = None
    db_url = getattr(resolved_settings, "database_url", None)
    if db_url and hasattr(db_module, "create_db_engine"):
        db_engine = db_module.create_db_engine(db_url)
        if hasattr(db_module, "create_session_factory"):
            session_factory = db_module.create_session_factory(db_engine)

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        retention_task = None
        safeguarding_notification_task = None
        if getattr(resolved_settings, "rahat_ai_safeguarding_referrals_enabled", False):
            _validate_safeguarding_email_configuration()
        active_session_factory = getattr(application.state, "session_factory", None)
        if active_session_factory is not None:
            retention_task = asyncio.create_task(
                _run_chat_session_retention_worker(active_session_factory)
            )
            if getattr(resolved_settings, "rahat_ai_safeguarding_referrals_enabled", False):
                safeguarding_notification_task = asyncio.create_task(
                    _run_safeguarding_notification_worker(
                        active_session_factory, resolved_settings
                    )
                )
        try:
            yield
        finally:
            for task in (retention_task, safeguarding_notification_task):
                if task is not None:
                    task.cancel()
                    try:
                        await task
                    except asyncio.CancelledError:
                        pass
            active_engine = getattr(application.state, "db_engine", None)
            if active_engine is not None and hasattr(active_engine, "dispose"):
                active_engine.dispose()

    application = FastAPI(title="rahat-oyren-api", version="0.1.0", lifespan=lifespan)
    application.state.settings = resolved_settings
    application.state.db_engine = db_engine
    application.state.session_factory = session_factory

    origins = _validate_cors_origins(
        resolved_settings,
        _extract_cors_origins(resolved_settings),
    )

    @application.middleware("http")
    async def add_security_headers(request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Permissions-Policy",
            "camera=(), microphone=(), geolocation=()",
        )
        if request.url.path.startswith("/api/v1/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    if origins:
        application.add_middleware(
            CORSMiddleware,
            allow_origins=origins,
            allow_credentials=False,
            allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
            allow_headers=["Accept", "Authorization", "Content-Type"],
        )

    @application.get("/")
    def root() -> dict[str, str]:
        return {"service": "rahat-oyren-api", "version": "0.1.0"}

    @application.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "service": "rahat-oyren-api"}

    @application.get("/api/v1/health")
    def api_health() -> dict[str, str]:
        return {"status": "ok", "service": "rahat-oyren-api"}

    application.include_router(auth.router)
    application.include_router(ai.router)
    application.include_router(safeguarding.router)
    application.include_router(users.router)
    application.include_router(organizations.router)
    application.include_router(audit_logs.router)
    application.include_router(meetings.router)
    application.include_router(documents.router)
    application.include_router(classes.router)
    application.include_router(assignments.router)
    application.include_router(submissions.router)
    application.include_router(question_bank.router)
    return application


app = create_app()
