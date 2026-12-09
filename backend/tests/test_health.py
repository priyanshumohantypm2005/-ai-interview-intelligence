import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.mark.asyncio
async def test_api_v1_health_overview():
    """Verify that GET /api/v1/health returns full service health metadata."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["name"] == "AI Interview Intelligence & Coaching Platform"
    assert data["version"] == "0.1.0"
    assert "Phase 3" in data["phase"]
    assert data["environment"] == "development"
    assert "timestamp" in data


@pytest.mark.asyncio
async def test_api_v1_health_liveness():
    """Verify that GET /api/v1/health/live returns process liveness status."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/health/live")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "timestamp" in data


@pytest.mark.asyncio
async def test_api_v1_health_readiness():
    """Verify that GET /api/v1/health/ready returns active subsystem readiness including database."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/health/ready")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] in ("ok", "degraded")
    assert data["environment"] == "development"
    assert data["checks"]["api_server"] == "healthy"
    assert data["checks"]["configuration"] == "loaded"
    assert "database" in data["checks"]
    assert "timestamp" in data
