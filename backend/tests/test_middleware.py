import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.mark.asyncio
async def test_request_id_generated_automatically():
    """Verify that every response receives a generated X-Request-ID header."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/health")

    assert response.status_code == 200
    assert "X-Request-ID" in response.headers
    request_id = response.headers["X-Request-ID"]
    assert len(request_id) > 10


@pytest.mark.asyncio
async def test_request_id_preserves_valid_client_header():
    """Verify that a valid incoming X-Request-ID header is preserved and echoed."""
    custom_id = "test-req-id-12345-abcdef"
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/health", headers={"X-Request-ID": custom_id})

    assert response.status_code == 200
    assert response.headers.get("X-Request-ID") == custom_id


@pytest.mark.asyncio
async def test_request_id_sanitizes_invalid_client_header():
    """Verify that an invalid incoming X-Request-ID header is replaced by a generated UUID."""
    unsafe_id = "<script>alert(1)</script>"
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/health", headers={"X-Request-ID": unsafe_id})

    assert response.status_code == 200
    assert response.headers.get("X-Request-ID") != unsafe_id
    assert len(response.headers.get("X-Request-ID", "")) > 10


@pytest.mark.asyncio
async def test_cors_headers_present():
    """Verify that CORS middleware responds appropriately to origin preflights/requests."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get(
            "/api/v1/health",
            headers={"Origin": "http://localhost:5173"},
        )

    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"
    assert "X-Request-ID" in response.headers.get("access-control-expose-headers", "")
