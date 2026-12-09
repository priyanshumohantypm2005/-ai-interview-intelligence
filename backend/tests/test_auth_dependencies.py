import uuid
from typing import Annotated

import pytest
from fastapi import APIRouter, Depends
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import get_settings
from app.core.security import create_access_token, hash_password
from app.db.base import Base
from app.db.dependencies import get_db
from app.db.models.profile import Profile
from app.db.models.user import User
from app.db.types import ExperienceLevel, UserRole
from app.dependencies.auth import (
    get_optional_current_user,
    require_role,
)
from app.main import create_app
from app.schemas.common import APIResponse

# Test router demonstrating dependency injection patterns
auth_dep_router = APIRouter(prefix="/api/v1/test-auth", tags=["Testing"])


@auth_dep_router.get("/candidate-only")
async def candidate_only_endpoint(
    current_user: Annotated[User, Depends(require_role(UserRole.CANDIDATE))],
) -> APIResponse[dict[str, str]]:
    return APIResponse(
        data={"user_id": str(current_user.id), "role": current_user.role.value},
        message="Candidate access granted",
    )


@auth_dep_router.get("/admin-only")
async def admin_only_endpoint(
    current_user: Annotated[User, Depends(require_role(UserRole.ADMIN))],
) -> APIResponse[dict[str, str]]:
    return APIResponse(
        data={"user_id": str(current_user.id), "role": current_user.role.value},
        message="Admin access granted",
    )


@auth_dep_router.get("/optional-auth")
async def optional_auth_endpoint(
    current_user: Annotated[User | None, Depends(get_optional_current_user)],
) -> APIResponse[dict[str, str | None]]:
    return APIResponse(
        data={"user_id": str(current_user.id) if current_user else None},
        message="Optional auth evaluated",
    )


@pytest.fixture
async def auth_deps_app():
    """Setup test application with auth dependency testing endpoints and seeded accounts."""
    test_engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(bind=test_engine, expire_on_commit=False)

    candidate_id = uuid.uuid4()
    admin_id = uuid.uuid4()
    inactive_id = uuid.uuid4()

    # Seed test users
    async with session_factory() as session:
        # 1. Candidate User
        cand_user = User(
            id=candidate_id,
            email="candidate@test.com",
            hashed_password=hash_password("StrongPassword123!"),
            role=UserRole.CANDIDATE,
            is_active=True,
            is_verified=True,
        )
        cand_prof = Profile(
            id=uuid.uuid4(),
            user_id=candidate_id,
            full_name="Candidate User",
            experience_level=ExperienceLevel.MID,
        )
        cand_user.profile = cand_prof
        session.add(cand_user)
        session.add(cand_prof)

        # 2. Admin User
        admin_user = User(
            id=admin_id,
            email="admin@test.com",
            hashed_password=hash_password("StrongPassword123!"),
            role=UserRole.ADMIN,
            is_active=True,
            is_verified=True,
        )
        admin_prof = Profile(
            id=uuid.uuid4(),
            user_id=admin_id,
            full_name="Admin User",
            experience_level=ExperienceLevel.LEAD,
        )
        admin_user.profile = admin_prof
        session.add(admin_user)
        session.add(admin_prof)

        # 3. Inactive User
        inactive_user = User(
            id=inactive_id,
            email="inactive@test.com",
            hashed_password=hash_password("StrongPassword123!"),
            role=UserRole.CANDIDATE,
            is_active=False,
            is_verified=True,
        )
        inactive_prof = Profile(
            id=uuid.uuid4(),
            user_id=inactive_id,
            full_name="Inactive User",
            experience_level=ExperienceLevel.ENTRY,
        )
        inactive_user.profile = inactive_prof
        session.add(inactive_user)
        session.add(inactive_prof)

        await session.commit()

    async def override_get_db():
        async with session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    app = create_app()
    app.include_router(auth_dep_router)
    app.dependency_overrides[get_db] = override_get_db

    settings = get_settings()
    tokens = {
        "candidate": create_access_token(
            {"sub": str(candidate_id), "email": "candidate@test.com", "role": "candidate"},
            settings=settings,
        ),
        "admin": create_access_token(
            {"sub": str(admin_id), "email": "admin@test.com", "role": "admin"},
            settings=settings,
        ),
        "inactive": create_access_token(
            {"sub": str(inactive_id), "email": "inactive@test.com", "role": "candidate"},
            settings=settings,
        ),
    }

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client, tokens

    app.dependency_overrides.clear()
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await test_engine.dispose()


@pytest.mark.asyncio
async def test_candidate_access_to_candidate_route(auth_deps_app):
    """Verify that a candidate user can access candidate-restricted endpoints."""
    client, tokens = auth_deps_app
    headers = {"Authorization": f"Bearer {tokens['candidate']}"}
    response = await client.get("/api/v1/test-auth/candidate-only", headers=headers)
    assert response.status_code == 200
    assert response.json()["data"]["role"] == "candidate"


@pytest.mark.asyncio
async def test_candidate_access_to_admin_route_forbidden(auth_deps_app):
    """Verify that candidate user is forbidden (403) from accessing admin routes."""
    client, tokens = auth_deps_app
    headers = {"Authorization": f"Bearer {tokens['candidate']}"}
    response = await client.get("/api/v1/test-auth/admin-only", headers=headers)
    assert response.status_code == 403
    data = response.json()
    assert data["success"] is False
    assert data["error"]["code"] == "FORBIDDEN"
    assert "admin" in data["error"]["message"].lower()


@pytest.mark.asyncio
async def test_admin_access_to_admin_route(auth_deps_app):
    """Verify that an admin user can access admin-restricted endpoints."""
    client, tokens = auth_deps_app
    headers = {"Authorization": f"Bearer {tokens['admin']}"}
    response = await client.get("/api/v1/test-auth/admin-only", headers=headers)
    assert response.status_code == 200
    assert response.json()["data"]["role"] == "admin"


@pytest.mark.asyncio
async def test_inactive_user_access_forbidden(auth_deps_app):
    """Verify that inactive user accounts are rejected with 403 Forbidden on active dependencies."""
    client, tokens = auth_deps_app
    headers = {"Authorization": f"Bearer {tokens['inactive']}"}
    response = await client.get("/api/v1/test-auth/candidate-only", headers=headers)
    assert response.status_code == 403
    data = response.json()
    assert data["error"]["code"] == "FORBIDDEN"
    assert "inactive" in data["error"]["message"].lower()


@pytest.mark.asyncio
async def test_optional_authentication_dependency(auth_deps_app):
    """Verify get_optional_current_user handles both authenticated and unauthenticated requests."""
    client, tokens = auth_deps_app

    # 1. Without Token -> Returns None (No 401 error)
    r1 = await client.get("/api/v1/test-auth/optional-auth")
    assert r1.status_code == 200
    assert r1.json()["data"]["user_id"] is None

    # 2. With Valid Token -> Returns user ID
    headers = {"Authorization": f"Bearer {tokens['candidate']}"}
    r2 = await client.get("/api/v1/test-auth/optional-auth", headers=headers)
    assert r2.status_code == 200
    assert r2.json()["data"]["user_id"] is not None
