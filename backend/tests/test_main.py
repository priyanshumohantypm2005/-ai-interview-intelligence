import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.mark.asyncio
async def test_root_endpoint():
    """Verify that GET / returns service metadata and Phase 3 status."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/")

    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "AI Interview Intelligence & Coaching Platform"
    assert data["version"] == "0.1.0"
    assert data["status"] == "operational"
    assert "Phase 3" in data["phase"]


@pytest.mark.asyncio
async def test_legacy_health_endpoint():
    """Verify that GET /health backward compatibility endpoint returns status ok."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/health")

    assert response.status_code == 200
    data = response.json()
    assert data == {"status": "ok"}
