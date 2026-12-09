import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import get_settings
from app.db.base import Base
from app.db.dependencies import get_db
from app.main import create_app


@pytest.fixture
async def async_test_app():
    """Setup isolated async SQLite database and FastAPI test client."""
    test_engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(bind=test_engine, expire_on_commit=False)

    async def override_get_db():
        async with session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    app = create_app()
    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client, session_factory

    app.dependency_overrides.clear()
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await test_engine.dispose()


@pytest.mark.asyncio
async def test_user_registration_success(async_test_app):
    """Verify that candidate registration succeeds, persists profile, and returns JWT."""
    client, _ = async_test_app
    payload = {
        "email": "Candidate.One@example.com",
        "password": "StrongPassword123!",
        "full_name": "Jane Doe",
    }
    response = await client.post("/api/v1/auth/register", json=payload)

    assert response.status_code == 201
    data = response.json()
    assert data["success"] is True
    assert "data" in data

    auth_data = data["data"]
    assert "access_token" in auth_data
    assert auth_data["token_type"] == "bearer"
    assert auth_data["expires_in"] == 3600

    user = auth_data["user"]
    assert user["email"] == "candidate.one@example.com"  # Normalized lowercase
    assert user["full_name"] == "Jane Doe"
    assert user["role"] == "candidate"
    assert user["is_active"] is True
    assert user["is_verified"] is False
    assert "id" in user
    assert "created_at" in user
    assert "last_login_at" in user

    # Ensure sensitive credentials are NEVER exposed
    assert "password" not in str(data)
    assert "hashed_password" not in str(data)
    assert "password_hash" not in str(data)


@pytest.mark.asyncio
async def test_duplicate_email_registration_fails(async_test_app):
    """Verify that registering with an already existing email returns 409 Conflict."""
    client, _ = async_test_app
    payload = {
        "email": "duplicate@example.com",
        "password": "StrongPassword123!",
        "full_name": "First User",
    }
    # First registration
    r1 = await client.post("/api/v1/auth/register", json=payload)
    assert r1.status_code == 201

    # Second registration with same email
    r2 = await client.post("/api/v1/auth/register", json=payload)
    assert r2.status_code == 409
    data = r2.json()
    assert data["success"] is False
    assert data["error"]["code"] == "CONFLICT"
    assert "already exists" in data["error"]["message"].lower()


@pytest.mark.asyncio
async def test_invalid_email_format_fails(async_test_app):
    """Verify that invalid email formats are rejected with 422 Unprocessable Entity."""
    client, _ = async_test_app
    payload = {
        "email": "not-a-valid-email",
        "password": "StrongPassword123!",
        "full_name": "Test User",
    }
    response = await client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 422
    data = response.json()
    assert data["success"] is False
    assert data["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.asyncio
async def test_weak_password_registration_fails(async_test_app):
    """Verify that weak passwords failing complexity rules return 400 Bad Request."""
    client, _ = async_test_app
    weak_passwords = [
        "short1!",  # Too short (<8)
        "nouppercase123!",  # No uppercase
        "NOLOWERCASE123!",  # No lowercase
        "NoDigitsHere!!",  # No numbers
        "NoSpecialChar123",  # No special character
    ]

    for weak_pw in weak_passwords:
        payload = {
            "email": f"user_{weak_pw[:5]}@example.com",
            "password": weak_pw,
            "full_name": "Test User",
        }
        response = await client.post("/api/v1/auth/register", json=payload)
        assert response.status_code in (400, 422), f"Failed to reject weak password: {weak_pw}"
        data = response.json()
        assert data["success"] is False


@pytest.mark.asyncio
async def test_login_success_and_case_insensitivity(async_test_app):
    """Verify that login succeeds, is case-insensitive, and returns valid JWT."""
    client, _ = async_test_app
    # Register with mixed case
    reg_payload = {
        "email": "Alex.Mercer@Example.COM",
        "password": "StrongPassword123!",
        "full_name": "Alex Mercer",
    }
    r_reg = await client.post("/api/v1/auth/register", json=reg_payload)
    assert r_reg.status_code == 201

    # Login with all lowercase
    login_payload = {
        "email": "alex.mercer@example.com",
        "password": "StrongPassword123!",
    }
    response = await client.post("/api/v1/auth/login", json=login_payload)
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert "access_token" in data["data"]
    assert data["data"]["user"]["email"] == "alex.mercer@example.com"
    assert data["data"]["user"]["full_name"] == "Alex Mercer"


@pytest.mark.asyncio
async def test_login_with_incorrect_password_fails(async_test_app):
    """Verify that login with wrong password returns 401 Unauthorized."""
    client, _ = async_test_app
    reg_payload = {
        "email": "user@example.com",
        "password": "CorrectPassword123!",
        "full_name": "Test User",
    }
    await client.post("/api/v1/auth/register", json=reg_payload)

    # Attempt login with wrong password
    login_payload = {
        "email": "user@example.com",
        "password": "WrongPassword123!",
    }
    response = await client.post("/api/v1/auth/login", json=login_payload)
    assert response.status_code == 401
    data = response.json()
    assert data["success"] is False
    assert data["error"]["code"] == "UNAUTHORIZED"
    assert "invalid email or password" in data["error"]["message"].lower()


@pytest.mark.asyncio
async def test_login_with_unknown_user_fails(async_test_app):
    """Verify that login with non-existent email returns 401 without user enumeration."""
    client, _ = async_test_app
    login_payload = {
        "email": "nonexistent@example.com",
        "password": "AnyPassword123!",
    }
    response = await client.post("/api/v1/auth/login", json=login_payload)
    assert response.status_code == 401
    data = response.json()
    assert data["success"] is False
    assert data["error"]["code"] == "UNAUTHORIZED"
    assert "invalid email or password" in data["error"]["message"].lower()


@pytest.mark.asyncio
async def test_inactive_user_cannot_authenticate(async_test_app):
    """Verify that deactivated user accounts cannot log in or access protected endpoints."""
    from sqlalchemy import select

    from app.db.models.user import User

    client, session_factory = async_test_app
    reg_payload = {
        "email": "deactivated@example.com",
        "password": "StrongPassword123!",
        "full_name": "Inactive User",
    }
    r_reg = await client.post("/api/v1/auth/register", json=reg_payload)
    assert r_reg.status_code == 201

    # Deactivate the user in database
    async with session_factory() as session:
        stmt = select(User).where(User.email == "deactivated@example.com")
        user = (await session.execute(stmt)).scalar_one()
        user.is_active = False
        await session.commit()

    # Attempt login
    login_payload = {
        "email": "deactivated@example.com",
        "password": "StrongPassword123!",
    }
    response = await client.post("/api/v1/auth/login", json=login_payload)
    assert response.status_code == 401
    data = response.json()
    assert data["success"] is False
    assert "deactivated" in data["error"]["message"].lower()


@pytest.mark.asyncio
async def test_get_current_user_me_endpoint(async_test_app):
    """Verify GET /api/v1/auth/me returns authenticated user profile."""
    client, _ = async_test_app
    reg_payload = {
        "email": "me.test@example.com",
        "password": "StrongPassword123!",
        "full_name": "Alex Mercer",
    }
    r_reg = await client.post("/api/v1/auth/register", json=reg_payload)
    assert r_reg.status_code == 201
    token = r_reg.json()["data"]["access_token"]

    # Call /api/v1/auth/me with Bearer token
    headers = {"Authorization": f"Bearer {token}"}
    response = await client.get("/api/v1/auth/me", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    user = data["data"]
    assert user["email"] == "me.test@example.com"
    assert user["full_name"] == "Alex Mercer"
    assert user["role"] == "candidate"
    assert user["is_active"] is True


@pytest.mark.asyncio
async def test_get_me_missing_or_invalid_token_rejected(async_test_app):
    """Verify that unauthenticated requests to /api/v1/auth/me return 401."""
    client, _ = async_test_app

    # Missing token
    r1 = await client.get("/api/v1/auth/me")
    assert r1.status_code == 401
    assert r1.json()["error"]["code"] == "UNAUTHORIZED"

    # Invalid token string
    r2 = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer not_a_valid_jwt_string"},
    )
    assert r2.status_code == 401
    assert r2.json()["error"]["code"] == "UNAUTHORIZED"


@pytest.mark.asyncio
async def test_get_me_expired_token_rejected(async_test_app):
    """Verify that requests with expired tokens to /api/v1/auth/me return 401."""
    from datetime import timedelta

    from app.core.security import create_access_token

    client, _ = async_test_app
    reg_payload = {
        "email": "expired@example.com",
        "password": "StrongPassword123!",
        "full_name": "Expired User",
    }
    r_reg = await client.post("/api/v1/auth/register", json=reg_payload)
    user_id = r_reg.json()["data"]["user"]["id"]

    # Manually create an expired token for this user
    settings = get_settings()
    expired_token = create_access_token(
        {"sub": user_id, "email": "expired@example.com", "role": "candidate"},
        settings=settings,
        expires_delta=timedelta(seconds=-60),
    )

    response = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {expired_token}"},
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"
    assert "expired" in response.json()["error"]["message"].lower()


@pytest.mark.asyncio
async def test_auth_logout_endpoint(async_test_app):
    """Verify that POST /api/v1/auth/logout succeeds and returns confirmation."""
    client, _ = async_test_app
    response = await client.post("/api/v1/auth/logout")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["data"]["status"] == "logged_out"
