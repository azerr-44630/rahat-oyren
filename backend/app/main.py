from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.config import Settings, configure_logging
from app.db import create_db_engine, create_session_factory


class HealthResponse(BaseModel):
    """Health check response schema."""

    status: str
    service: str


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the FastAPI application instance."""
    resolved_settings = settings or Settings.from_env()
    logger = configure_logging(resolved_settings.log_level)

    db_engine = (
        create_db_engine(resolved_settings.database_url)
        if resolved_settings.database_url
        else None
    )
    session_factory = (
        create_session_factory(db_engine) if db_engine is not None else None
    )

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        yield
        engine = getattr(application.state, "db_engine", None)
        if engine is not None:
            engine.dispose()
            logger.info("Disposed database engine.")

    application = FastAPI(
        title="Rahat Öyrən API",
        description="Teacher-led education support API.",
        version="0.1.0",
        lifespan=lifespan,
    )
    application.state.settings = resolved_settings
    application.state.db_engine = db_engine
    application.state.session_factory = session_factory

    if resolved_settings.cors_origins:
        application.add_middleware(
            CORSMiddleware,
            allow_origins=list(resolved_settings.cors_origins),
            allow_credentials=False,
            allow_methods=["GET", "OPTIONS"],
            allow_headers=["*"],
        )

    @application.get("/")
    def root():
        return {
            "service": "rahat-oyren-api",
            "version": "0.1.0",
        }

    @application.get("/api/v1/health", response_model=HealthResponse)
    def health():
        return HealthResponse(
            status="ok",
            service="rahat-oyren-api",
        )

    logger.info(
        "Initialized Rahat Öyrən API (env=%s, log_level=%s)",
        resolved_settings.app_env,
        resolved_settings.log_level,
    )
    return application


app = create_app()
