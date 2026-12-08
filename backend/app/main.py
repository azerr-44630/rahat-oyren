from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import config as config_module
from app import db as db_module
from app.routers import ai, assignments, audit_logs, auth, classes, documents, meetings, organizations, submissions, users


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
        try:
            yield
        finally:
            active_engine = getattr(application.state, "db_engine", None)
            if active_engine is not None and hasattr(active_engine, "dispose"):
                active_engine.dispose()

    application = FastAPI(title="rahat-oyren-api", version="0.1.0", lifespan=lifespan)
    application.state.settings = resolved_settings
    application.state.db_engine = db_engine
    application.state.session_factory = session_factory

    origins = _extract_cors_origins(resolved_settings)
    if origins:
        application.add_middleware(
            CORSMiddleware,
            allow_origins=origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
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
    application.include_router(users.router)
    application.include_router(organizations.router)
    application.include_router(audit_logs.router)
    application.include_router(meetings.router)
    application.include_router(documents.router)
    application.include_router(classes.router)
    application.include_router(assignments.router)
    application.include_router(submissions.router)
    return application


app = create_app()
