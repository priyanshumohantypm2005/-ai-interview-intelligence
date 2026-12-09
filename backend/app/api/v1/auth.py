from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.db.dependencies import get_db
from app.db.models.user import User
from app.dependencies.auth import get_auth_service, get_current_active_user
from app.dependencies.common import get_app_settings
from app.schemas.auth import (
    AuthResponseData,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)
from app.schemas.common import APIResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=APIResponse[AuthResponseData],
    status_code=status.HTTP_201_CREATED,
    summary="User Registration",
    description="Register a new platform account, initialize default candidate profile, and issue JWT access token.",
)
async def register(
    request: UserRegisterRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_app_settings)],
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> APIResponse[AuthResponseData]:
    """Register a new user account with validated credentials."""
    auth_data = await auth_service.register_user(
        db=db,
        request=request,
        settings=settings,
    )
    return APIResponse(
        data=auth_data,
        message="Account registered and authenticated successfully.",
    )


@router.post(
    "/login",
    response_model=APIResponse[AuthResponseData],
    status_code=status.HTTP_200_OK,
    summary="User Login",
    description="Authenticate user email and password credentials, returning user profile and signed JWT access token.",
)
async def login(
    request: UserLoginRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_app_settings)],
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> APIResponse[AuthResponseData]:
    """Authenticate registered user credentials."""
    auth_data = await auth_service.authenticate_user(
        db=db,
        request=request,
        settings=settings,
    )
    return APIResponse(
        data=auth_data,
        message="Login successful.",
    )


@router.post(
    "/logout",
    response_model=APIResponse[dict[str, str]],
    status_code=status.HTTP_200_OK,
    summary="User Logout",
    description="Acknowledge client logout and signal client to discard local authentication state.",
)
async def logout() -> APIResponse[dict[str, str]]:
    """Acknowledge user logout."""
    return APIResponse(
        data={"status": "logged_out"},
        message="Logged out successfully. Please remove client-side token credentials.",
    )


@router.get(
    "/me",
    response_model=APIResponse[UserResponse],
    status_code=status.HTTP_200_OK,
    summary="Current User Profile",
    description="Retrieve the profile and identity metadata for the currently authenticated user.",
)
async def get_me(
    current_user: Annotated[User, Depends(get_current_active_user)],
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> APIResponse[UserResponse]:
    """Return authenticated caller's profile."""
    user_response = auth_service.get_user_response(current_user)
    return APIResponse(
        data=user_response,
        message="User profile retrieved successfully.",
    )
