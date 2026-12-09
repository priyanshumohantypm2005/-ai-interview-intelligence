import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.config import Settings
from app.db.base import Base
from app.db.session import get_session_factory
from app.main import create_app
from app.services.health_service import HealthService


@pytest.mark.asyncio
async def test_readiness_probe_with_healthy_database():
    """Verify that readiness probe reports database as healthy when connected."""
    test_engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = get_session_factory(test_engine)

    async with session_factory() as session:
        settings = Settings(DATABASE_URL="sqlite+aiosqlite:///:memory:")
        readiness = await HealthService.get_readiness_status(settings, session=session)

        assert readiness.status == "ok"
        assert readiness.checks["database"] == "healthy"
        assert readiness.checks["api_server"] == "healthy"
        assert readiness.checks["configuration"] == "loaded"

    await test_engine.dispose()


@pytest.mark.asyncio
async def test_readiness_probe_with_unavailable_database():
    """Verify that readiness probe gracefully reports degraded state without crashing or leaking secrets."""
    settings = Settings(
        DATABASE_URL="postgresql+asyncpg://invalid_user:invalid_pass@127.0.0.1:9999/non_existent_db",
        DATABASE_POOL_TIMEOUT=1,
    )
    # The call should not raise an uncaught exception
    readiness = await HealthService.get_readiness_status(settings)

    assert readiness.status == "degraded"
    assert readiness.checks["database"] == "unhealthy"
    assert readiness.checks["api_server"] == "healthy"
    assert readiness.checks["configuration"] == "loaded"


@pytest.mark.asyncio
async def test_api_v1_health_ready_endpoint():
    """Verify GET /api/v1/health/ready endpoint returns valid ReadinessResponse structure."""
    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/health/ready")

    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "checks" in data
    assert "database" in data["checks"]
    assert "api_server" in data["checks"]
    assert "configuration" in data["checks"]
    assert "timestamp" in data
