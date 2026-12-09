from datetime import timedelta

import pytest

from app.core.config import Settings
from app.core.exceptions import UnauthorizedError
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    validate_password_strength,
    verify_password,
)


def test_password_hashing_and_verification():
    """Verify that bcrypt hashes passwords securely with distinct salts and verifies correctly."""
    plain = "SuperSecret123!"
    hash1 = hash_password(plain)
    hash2 = hash_password(plain)

    # Hashes must differ due to unique salts
    assert hash1 != hash2
    assert hash1.startswith("$2b$12$")

    # Verification must succeed for correct password
    assert verify_password(plain, hash1) is True
    assert verify_password(plain, hash2) is True

    # Verification must fail for incorrect password
    assert verify_password("WrongPassword123!", hash1) is False
    assert verify_password("", hash1) is False

    # Verification handles corrupt or malformed hashes safely
    assert verify_password(plain, "invalid_hash_string") is False
    assert verify_password(plain, "") is False


def test_password_complexity_rules():
    """Verify enforcement of all password policy constraints."""
    # Valid passwords
    assert validate_password_strength("ValidPass123!")[0] is True
    assert validate_password_strength("My$ecureP@ssw0rd")[0] is True

    # Too short (<8)
    ok, err = validate_password_strength("Short1!")
    assert ok is False
    assert "at least 8" in err

    # Too long (>128)
    ok, err = validate_password_strength("A" * 126 + "1!a")
    assert ok is False
    assert "not exceed" in err

    # Missing uppercase
    ok, err = validate_password_strength("lowercase123!")
    assert ok is False
    assert "uppercase" in err

    # Missing lowercase
    ok, err = validate_password_strength("UPPERCASE123!")
    assert ok is False
    assert "lowercase" in err

    # Missing digit
    ok, err = validate_password_strength("NoDigitsHere!")
    assert ok is False
    assert "numeric digit" in err

    # Missing special character
    ok, err = validate_password_strength("NoSpecialChar123")
    assert ok is False
    assert "special character" in err


def test_jwt_create_and_decode_cycle():
    """Verify JWT access token generation, claims encoding, and signature verification."""
    settings = Settings(
        JWT_SECRET_KEY="test_secret_key_for_unit_tests_only_32b",
        JWT_ALGORITHM="HS256",
        ACCESS_TOKEN_EXPIRE_MINUTES=30,
    )
    user_data = {
        "sub": "12345678-1234-5678-1234-567812345678",
        "email": "candidate@example.com",
        "role": "candidate",
    }

    token = create_access_token(user_data, settings=settings)
    assert isinstance(token, str)

    decoded = decode_access_token(token, settings=settings)
    assert decoded["sub"] == user_data["sub"]
    assert decoded["email"] == user_data["email"]
    assert decoded["role"] == user_data["role"]
    assert decoded["type"] == "access"
    assert "exp" in decoded
    assert "iat" in decoded


def test_jwt_expired_token_rejection():
    """Verify that expired JWT access tokens are rejected with UnauthorizedError."""
    settings = Settings(
        JWT_SECRET_KEY="test_secret_key_for_unit_tests_only_32b",
        JWT_ALGORITHM="HS256",
        ACCESS_TOKEN_EXPIRE_MINUTES=30,
    )
    user_data = {"sub": "12345678-1234-5678-1234-567812345678"}

    # Issue an immediately expired token
    token = create_access_token(
        user_data,
        settings=settings,
        expires_delta=timedelta(seconds=-10),
    )

    with pytest.raises(UnauthorizedError) as exc_info:
        decode_access_token(token, settings=settings)

    assert "expired" in str(exc_info.value.message).lower()


def test_jwt_tampered_token_rejection():
    """Verify that tampered or improperly signed tokens are rejected."""
    settings = Settings(
        JWT_SECRET_KEY="test_secret_key_for_unit_tests_only_32b",
        JWT_ALGORITHM="HS256",
        ACCESS_TOKEN_EXPIRE_MINUTES=30,
    )
    user_data = {"sub": "12345678-1234-5678-1234-567812345678"}

    token = create_access_token(user_data, settings=settings)

    # Tamper with token string
    tampered_token = token[:-5] + "XXXXX"

    with pytest.raises(UnauthorizedError) as exc_info:
        decode_access_token(tampered_token, settings=settings)

    assert "invalid" in str(exc_info.value.message).lower()


def test_jwt_invalid_token_type_rejection():
    """Verify that tokens with unexpected type claim are rejected."""
    import jwt

    settings = Settings(
        JWT_SECRET_KEY="test_secret_key_for_unit_tests_only_32b",
        JWT_ALGORITHM="HS256",
    )
    # Token with wrong type claim
    payload = {
        "sub": "12345678-1234-5678-1234-567812345678",
        "type": "refresh",
        "exp": 9999999999,
    }
    token = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)

    with pytest.raises(UnauthorizedError) as exc_info:
        decode_access_token(token, settings=settings)

    assert "expected access token" in str(exc_info.value.message).lower()
