import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import Settings
from app.core.exceptions import BadRequestError, ConflictError, UnauthorizedError
from app.core.security import (
    create_access_token,
    hash_password,
    validate_password_strength,
    verify_password,
)
from app.db.models.profile import Profile
from app.db.models.user import User
from app.db.types import ExperienceLevel
from app.schemas.auth import (
    AuthResponseData,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)

# Constant dummy hash used to neutralize timing attacks when email does not exist
DUMMY_HASH = "$2b$12$KIX2e5bI9Jq0f6QzOqZ1ee9a1V5R.Jp1n1N5B1n5T2N7O4E8I2Geq"


class AuthService:
    """Service handling user registration, authentication, and credential lifecycle."""

    @staticmethod
    def get_user_response(user: User) -> UserResponse:
        """Convert a User entity to a safe UserResponse DTO."""
        full_name = user.profile.full_name if user.profile else None
        return UserResponse(
            id=user.id,
            email=user.email,
            role=user.role,
            is_active=user.is_active,
            is_verified=user.is_verified,
            full_name=full_name,
            created_at=user.created_at or datetime.now(UTC),
            last_login_at=user.last_login_at,
        )

    async def register_user(
        self,
        db: AsyncSession,
        request: UserRegisterRequest,
        settings: Settings,
    ) -> AuthResponseData:
        """Register a new user account and initialize candidate profile."""
        normalized_email = request.email.strip().lower()

        # 1. Enforce password complexity rules
        is_valid_pw, pw_error = validate_password_strength(request.password)
        if not is_valid_pw:
            raise BadRequestError(
                message=pw_error or "Password does not meet complexity requirements.",
                details={"field": "password"},
            )

        # 2. Check for duplicate email registration
        stmt = select(User).where(User.email == normalized_email)
        existing = (await db.execute(stmt)).scalar_one_or_none()
        if existing:
            raise ConflictError(
                message="An account with this email address already exists.",
                details={"email": normalized_email},
            )

        # 3. Hash password securely with bcrypt
        pw_hash = hash_password(request.password)

        # 4. Create User entity
        now = datetime.now(UTC)
        user_id = uuid.uuid4()
        user = User(
            id=user_id,
            email=normalized_email,
            hashed_password=pw_hash,
            role=request.role,
            is_active=True,
            is_verified=False,
            last_login_at=now,
            created_at=now,
            updated_at=now,
        )

        # 5. Create default candidate Profile
        profile = Profile(
            id=uuid.uuid4(),
            user_id=user_id,
            full_name=request.full_name.strip(),
            experience_level=ExperienceLevel.ENTRY,
            created_at=now,
            updated_at=now,
        )
        user.profile = profile

        db.add(user)
        db.add(profile)
        await db.flush()

        # 6. Issue JWT Access Token
        token_payload = {
            "sub": str(user.id),
            "email": user.email,
            "role": user.role.value,
        }
        access_token = create_access_token(token_payload, settings=settings)

        return AuthResponseData(
            user=self.get_user_response(user),
            access_token=access_token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )

    async def authenticate_user(
        self,
        db: AsyncSession,
        request: UserLoginRequest,
        settings: Settings,
    ) -> AuthResponseData:
        """Authenticate user credentials and issue an access token."""
        normalized_email = request.email.strip().lower()

        # Query user with profile eagerly loaded
        stmt = (
            select(User)
            .options(selectinload(User.profile))
            .where(User.email == normalized_email)
        )
        user = (await db.execute(stmt)).scalar_one_or_none()

        if user is None:
            # Perform dummy verification to neutralize timing attacks
            verify_password(request.password, DUMMY_HASH)
            raise UnauthorizedError("Invalid email or password.")

        # Verify password in constant time
        if not verify_password(request.password, user.hashed_password):
            raise UnauthorizedError("Invalid email or password.")

        # Verify account active status
        if not user.is_active:
            raise UnauthorizedError("Account is deactivated. Please contact support.")

        # Update last login timestamp
        now = datetime.now(UTC)
        user.last_login_at = now
        await db.flush()

        # Issue access token
        token_payload = {
            "sub": str(user.id),
            "email": user.email,
            "role": user.role.value,
        }
        access_token = create_access_token(token_payload, settings=settings)

        return AuthResponseData(
            user=self.get_user_response(user),
            access_token=access_token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )
