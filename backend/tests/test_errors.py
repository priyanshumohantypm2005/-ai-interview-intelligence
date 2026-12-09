import pytest
from fastapi import APIRouter
from httpx import ASGITransport, AsyncClient
from pydantic import BaseModel, Field

from app.core.config import get_settings
from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.main import create_app


class SamplePayload(BaseModel):
    item_id: int = Field(..., gt=0)
    name: str = Field(..., min_length=2)


def get_test_app_with_error_routes():
    """Create a test app instance with deliberate error endpoints to test handlers."""
    test_app = create_app(settings=get_settings())
    test_router = APIRouter(prefix="/test")

    @test_router.get("/bad-request")
    async def trigger_bad_request():
        raise BadRequestError(
            message="Invalid parameters provided.",
            details={"param": "value is invalid"},
        )

    @test_router.get("/not-found")
    async def trigger_not_found():
        raise NotFoundError(message="Test resource does not exist.")

    @test_router.get("/conflict")
    async def trigger_conflict():
        raise ConflictError(message="Duplicate resource state.")

    @test_router.post("/validation")
    async def trigger_validation(payload: SamplePayload):
        return {"status": "ok", "payload": payload.model_dump()}

    test_app.include_router(test_router)
    return test_app


@pytest.mark.asyncio
async def test_404_not_found_structure():
    """Verify that accessing a non-existent route returns standard ErrorResponse."""
    app = get_test_app_with_error_routes()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/non-existent-endpoint")

    assert response.status_code == 404
    data = response.json()
    assert data["success"] is False
    assert data["error"]["code"] == "NOT_FOUND"
    assert "message" in data["error"]
    assert "timestamp" in data["error"]
    assert "X-Request-ID" in response.headers


@pytest.mark.asyncio
async def test_bad_request_handler():
    """Verify BadRequestError returns 400 with BAD_REQUEST code."""
    app = get_test_app_with_error_routes()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/test/bad-request")

    assert response.status_code == 400
    data = response.json()
    assert data["success"] is False
    assert data["error"]["code"] == "BAD_REQUEST"
    assert data["error"]["message"] == "Invalid parameters provided."
    assert data["error"]["details"] == {"param": "value is invalid"}


@pytest.mark.asyncio
async def test_not_found_handler():
    """Verify NotFoundError returns 404 with NOT_FOUND code."""
    app = get_test_app_with_error_routes()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/test/not-found")

    assert response.status_code == 404
    data = response.json()
    assert data["success"] is False
    assert data["error"]["code"] == "NOT_FOUND"


@pytest.mark.asyncio
async def test_conflict_handler():
    """Verify ConflictError returns 409 with CONFLICT code."""
    app = get_test_app_with_error_routes()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/test/conflict")

    assert response.status_code == 409
    data = response.json()
    assert data["success"] is False
    assert data["error"]["code"] == "CONFLICT"


@pytest.mark.asyncio
async def test_validation_error_handler():
    """Verify payload validation failure returns 422 with VALIDATION_ERROR code."""
    app = get_test_app_with_error_routes()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/test/validation", json={"item_id": -1, "name": "a"})

    assert response.status_code == 422
    data = response.json()
    assert data["success"] is False
    assert data["error"]["code"] == "VALIDATION_ERROR"
    assert "details" in data["error"]
    assert len(data["error"]["details"]) > 0
