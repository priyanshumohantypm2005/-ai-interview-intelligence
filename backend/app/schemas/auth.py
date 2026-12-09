import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.db.types import UserRole


class UserRegisterRequest(BaseModel):
    """Payload schema for new user registration."""

    model_config = ConfigDict(str_strip_whitespace=True)

    email: EmailStr = Field(
        ...,
        description="Candidate email address (unique identifier)",
        examples=["candidate@example.com"],
    )
    password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="Plaintext password satisfying complexity rules",
        examples=["StrongPassword123!"],
    )
    full_name: str = Field(
        ...,
        min_length=1,
        max_length=128,
        description="User full legal name",
        examples=["Alex Mercer"],
    )
    role: UserRole = Field(
        default=UserRole.CANDIDATE,
        description="User platform role",
        examples=[UserRole.CANDIDATE],
    )


class UserLoginRequest(BaseModel):
    """Payload schema for user credential authentication."""

    model_config = ConfigDict(str_strip_whitespace=True)

    email: EmailStr = Field(
        ...,
        description="Registered user email",
        examples=["candidate@example.com"],
    )
    password: str = Field(
        ...,
        min_length=1,
        max_length=128,
        description="Account password",
        examples=["StrongPassword123!"],
    )


class TokenResponse(BaseModel):
    """OAuth2 / JWT access token response payload."""

    access_token: str = Field(..., description="Signed JWT bearer access token")
    token_type: str = Field(default="bearer", description="Token scheme type")
    expires_in: int = Field(..., description="Token lifespan in seconds")


class UserResponse(BaseModel):
    """Safe user profile response schema with no sensitive credentials exposed."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID = Field(..., description="Unique user identifier")
    email: str = Field(..., description="User email address")
    role: UserRole = Field(..., description="Assigned platform role")
    is_active: bool = Field(..., description="Whether user account is active")
    is_verified: bool = Field(..., description="Whether user email is verified")
    full_name: str | None = Field(default=None, description="User full name")
    created_at: datetime = Field(..., description="Account creation timestamp")
    last_login_at: datetime | None = Field(
        default=None, description="Most recent successful login timestamp"
    )


class AuthResponseData(BaseModel):
    """Combined authentication payload returned upon successful login or registration."""

    user: UserResponse = Field(..., description="Authenticated user account details")
    access_token: str = Field(..., description="Signed JWT bearer access token")
    token_type: str = Field(default="bearer", description="Token scheme type")
    expires_in: int = Field(..., description="Token lifespan in seconds")


class TokenPayload(BaseModel):
    """Decoded JWT claims payload structure."""

    sub: str = Field(..., description="Subject (User UUID string)")
    email: str = Field(..., description="Subject email address")
    role: UserRole = Field(..., description="Subject role")
    type: str = Field(default="access", description="Token type")
    exp: int = Field(..., description="Expiration timestamp (epoch)")
    iat: int = Field(..., description="Issued at timestamp (epoch)")
