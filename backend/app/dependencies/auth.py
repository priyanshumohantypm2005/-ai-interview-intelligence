import uuid
from collections.abc import Callable
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import Settings
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_access_token
from app.db.dependencies import get_db
from app.db.models.user import User
from app.db.types import UserRole
from app.dependencies.common import get_app_settings
from app.services.auth_service import AuthService

# Bearer security scheme for OpenAPI documentation
http_bearer = HTTPBearer(auto_error=False)


def get_auth_service() -> AuthService:
    """Dependency providing the authentication service."""
    return AuthService()


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(http_bearer)],
    db: Annotated[AsyncSession, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> User:
    """Extract and validate JWT access token from request header and resolve User entity."""
    if credentials is None or not credentials.credentials:
        raise UnauthorizedError(
            message="Authentication credentials were not provided. Include 'Authorization: Bearer <token>'."
        )

    token = credentials.credentials
    payload = decode_access_token(token, settings=settings)

    sub = payload.get("sub")
    if not sub:
        raise UnauthorizedError("Token payload is missing subject identifier.")

    try:
        user_uuid = uuid.UUID(str(sub))
    except ValueError:
        raise UnauthorizedError("Invalid user identifier in token.") from None

    # Fetch user from database with profile preloaded
    stmt = (
        select(User)
        .options(selectinload(User.profile))
        .where(User.id == user_uuid)
    )
    user = (await db.execute(stmt)).scalar_one_or_none()

    if user is None:
        raise UnauthorizedError("User associated with this token does not exist.")

    return user


async def get_current_active_user(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    """Ensure that the authenticated user account is currently active."""
    if not current_user.is_active:
        raise ForbiddenError("User account is inactive or disabled.")
    return current_user


def require_role(*allowed_roles: UserRole) -> Callable[..., User]:
    """Dependency factory restricting endpoint access to specific user roles."""

    async def role_checker(
        current_user: Annotated[User, Depends(get_current_active_user)],
    ) -> User:
        if current_user.role not in allowed_roles:
            role_names = [r.value for r in allowed_roles]
            raise ForbiddenError(
                f"Access denied. This endpoint requires one of the following roles: {role_names}."
            )
        return current_user

    return role_checker


async def get_optional_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(http_bearer)],
    db: Annotated[AsyncSession, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> User | None:
    """Extract authenticated user if bearer token is present, otherwise return None."""
    if credentials is None or not credentials.credentials:
        return None
    try:
        return await get_current_user(credentials=credentials, db=db, settings=settings)
    except UnauthorizedError:
        return None
