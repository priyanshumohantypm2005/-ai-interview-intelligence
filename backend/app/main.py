from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import Settings, get_settings
from app.core.errors import register_exception_handlers
from app.core.logging import logger, setup_logging
from app.core.middleware import RequestIDMiddleware

TAGS_METADATA = [
    {
        "name": "Health",
        "description": "System diagnostics, liveness, and readiness probes.",
    },
    {
        "name": "Authentication",
        "description": "User registration, authentication credentials, and session management.",
    },
]


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle management for startup and graceful shutdown."""
    settings = get_settings()
    setup_logging(log_level=settings.LOG_LEVEL, log_format=settings.LOG_FORMAT)
    logger.info(
        "Starting %s v%s in [%s] mode...",
        settings.APP_NAME,
        settings.APP_VERSION,
        settings.ENVIRONMENT,
    )
    yield
    logger.info("Shutting down %s...", settings.APP_NAME)


def create_app(settings: Settings | None = None) -> FastAPI:
    """Application factory configuring middleware, exception handlers, and routing."""
    app_settings = settings or get_settings()

    app = FastAPI(
        title=app_settings.APP_NAME,
        description="Production-grade API for AI Interview Intelligence & Coaching Platform",
        version=app_settings.APP_VERSION,
        openapi_tags=TAGS_METADATA,
        lifespan=lifespan,
    )

    # --- Register Middleware (Execution Order: RequestID -> CORS) ---
    app.add_middleware(RequestIDMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=app_settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID"],
    )

    # --- Register Centralized Exception Handlers ---
    register_exception_handlers(app)

    # --- Register API Routers ---
    app.include_router(api_router)

    # --- Backward Compatibility Endpoints (Phase 1 Compatibility) ---
    @app.get(
        "/",
        tags=["Compatibility"],
        summary="Root Service Information",
        description="Phase 1 backward-compatible service information endpoint.",
    )
    async def root():
        return {
            "name": app_settings.APP_NAME,
            "version": app_settings.APP_VERSION,
            "phase": "Phase 4 - Authentication & User Management Foundation (Phase 3 Verified)",
            "status": "operational",
        }

    @app.get(
        "/health",
        tags=["Compatibility"],
        summary="Compatibility Health Check",
        description="Phase 1 backward-compatible health check endpoint.",
    )
    async def legacy_health():
        return {"status": "ok"}

    return app


app = create_app()
