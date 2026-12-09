from pathlib import Path
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.logging import logger
from app.db.session import create_engine_for_settings
from app.schemas.health import HealthResponse, LivenessResponse, ReadinessResponse


class HealthService:
    """Service handling system health, liveness, and readiness diagnostics."""

    @staticmethod
    def get_health_status(settings: Settings) -> HealthResponse:
        """Return comprehensive service health status and metadata."""
        return HealthResponse(
            status="ok",
            name=settings.APP_NAME,
            version=settings.APP_VERSION,
            phase="Phase 19 - Production Release (Phase 3 Verified)",
            environment=settings.ENVIRONMENT,
        )

    @staticmethod
    def get_liveness_status() -> LivenessResponse:
        """Return process liveness state (verifies HTTP event loop is operational)."""
        return LivenessResponse(status="ok")

    @staticmethod
    async def get_readiness_status(
        settings: Settings, session: AsyncSession | None = None
    ) -> ReadinessResponse:
        """Return subsystem readiness state for accepting traffic, verifying database connectivity."""
        checks: dict[str, str] = {
            "api_server": "healthy",
            "configuration": "loaded",
            "database": "unknown",
            "storage": "healthy",
            "coding_sandbox": f"ready ({getattr(settings, 'SANDBOX_MODE', 'development_subprocess')})",
        }

        # 1. Database Connectivity Probe
        db_healthy = False
        try:
            if session is not None:
                await session.execute(text("SELECT 1"))
                db_healthy = True
            else:
                engine = create_engine_for_settings(settings)
                try:
                    async with engine.connect() as conn:
                        await conn.execute(text("SELECT 1"))
                        db_healthy = True
                finally:
                    await engine.dispose()
        except Exception as exc:
            logger.warning(
                "Database health check failed during readiness probe: %s",
                type(exc).__name__,
            )
            db_healthy = False

        if db_healthy:
            checks["database"] = "healthy"
            overall_status = "ok"
        else:
            checks["database"] = "unhealthy"
            overall_status = "degraded"

        # 2. Storage Subsystem Verification
        if getattr(settings, "STORAGE_BACKEND", "local") == "local":
            upload_dir = Path("data/uploads")
            if not upload_dir.exists():
                try:
                    upload_dir.mkdir(parents=True, exist_ok=True)
                    checks["storage"] = "healthy (local_initialized)"
                except Exception:
                    checks["storage"] = "degraded (local_io_error)"
            else:
                checks["storage"] = "healthy (local)"
        elif getattr(settings, "STORAGE_BACKEND", "local") == "s3":
            if settings.S3_BUCKET_NAME:
                checks["storage"] = f"configured (s3://{settings.S3_BUCKET_NAME})"
            else:
                checks["storage"] = "unhealthy (missing_s3_bucket)"
                overall_status = "degraded"

        return ReadinessResponse(
            status=overall_status,
            environment=settings.ENVIRONMENT,
            checks=checks,
        )
