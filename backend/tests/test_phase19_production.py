"""Phase 19 Production Architecture, Security Hardening & Isolation Tests."""

import json
import logging
from pathlib import Path
import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.core.logging import JSONLogFormatter, sanitize_log_message
from app.services.coding.models import CodingLanguage, ExecutionStatus, TestCase
from app.services.coding.sandbox import SecureExecutionEngine
from app.services.health_service import HealthService
from app.services.storage import LocalStorageBackend, S3StorageBackend, get_storage_service


def test_production_config_rejects_insecure_jwt_secret():
    """Verify production environment strictly rejects default insecure JWT secret."""
    with pytest.raises(ValidationError) as exc_info:
        Settings(
            ENVIRONMENT="production",
            STRICT_PRODUCTION_VALIDATION=True,
            JWT_SECRET_KEY="dev_insecure_jwt_secret_key_change_in_production_32b",
            _env_file=None,
        )
    assert "Insecure default JWT_SECRET_KEY cannot be used in production" in str(exc_info.value)


def test_production_config_rejects_missing_s3_bucket():
    """Verify production environment requires S3_BUCKET_NAME when STORAGE_BACKEND is s3."""
    with pytest.raises(ValidationError) as exc_info:
        Settings(
            ENVIRONMENT="production",
            STRICT_PRODUCTION_VALIDATION=True,
            JWT_SECRET_KEY="valid_strong_production_secret_key_1234567890",
            STORAGE_BACKEND="s3",
            S3_BUCKET_NAME=None,
            _env_file=None,
        )
    assert "S3_BUCKET_NAME must be specified" in str(exc_info.value)


def test_production_config_valid_in_production():
    """Verify production environment accepts valid production parameters."""
    prod_settings = Settings(
        ENVIRONMENT="production",
        DEBUG=False,
        JWT_SECRET_KEY="valid_strong_production_secret_key_1234567890",
        STORAGE_BACKEND="local",
        _env_file=None,
    )
    assert prod_settings.is_production is True
    assert prod_settings.ENVIRONMENT == "production"
    assert prod_settings.DEBUG is False


def test_sandbox_mode_limits_dictionary_development():
    """Verify development sandbox explicitly declares non-production disclaimer."""
    engine = SecureExecutionEngine(sandbox_mode="development_subprocess")
    limits = engine._get_limits_dict()
    assert limits["sandbox_backend"] == "development_subprocess"
    assert limits["production_isolated"] is False
    assert "DEVELOPMENT-ONLY" in limits["disclaimer"]


def test_sandbox_mode_limits_dictionary_docker():
    """Verify Docker sandbox mode advertises container isolation parameters."""
    engine = SecureExecutionEngine(
        sandbox_mode="docker",
        docker_image="custom-sandbox:latest",
    )
    limits = engine._get_limits_dict()
    assert limits["sandbox_backend"] == "docker_isolated_container"
    assert limits["production_isolated"] is True
    assert limits["network_isolated"] is True
    assert limits["capabilities_dropped"] == "ALL"
    assert limits["docker_image"] == "custom-sandbox:latest"


@pytest.mark.asyncio
async def test_sandbox_docker_mode_fails_safely_without_silent_fallback():
    """Verify Docker sandbox mode never silently falls back to host execution on error."""
    engine = SecureExecutionEngine(
        sandbox_mode="docker",
        docker_image="nonexistent_sandbox_image_12345:latest",
    )
    test_cases = [TestCase(test_id="t1", input_data=[2, 3], expected_output=5)]
    result = await engine.execute(
        language=CodingLanguage.PYTHON,
        source_code="def add(a, b): return a + b",
        function_name="add",
        test_cases=test_cases,
    )
    assert result.status == ExecutionStatus.SYSTEM_ERROR
    assert "Production Docker sandbox execution failed" in result.error_message
    assert result.limits_applied["sandbox_backend"] == "docker_isolated_container"


@pytest.mark.asyncio
async def test_storage_service_local_backend(tmp_path: Path):
    """Verify LocalStorageBackend file lifecycle and path traversal rejection."""
    backend = LocalStorageBackend(base_dir=tmp_path)

    # 1. Upload
    content = b"Resume of a Senior Software Engineer"
    file_key = await backend.upload_file(content, "resume.pdf", "application/pdf", folder="resumes")
    assert file_key.startswith("resumes/")

    # 2. Read
    read_bytes = await backend.read_file(file_key)
    assert read_bytes == content

    # 3. URL
    url = await backend.get_file_url(file_key)
    assert f"/api/v1/storage/files/{file_key}" in url

    # 4. Path traversal defense
    with pytest.raises(PermissionError):
        await backend.read_file("../../../etc/passwd")

    # 5. Delete
    deleted = await backend.delete_file(file_key)
    assert deleted is True


@pytest.mark.asyncio
async def test_storage_service_s3_backend_interface():
    """Verify S3StorageBackend URL generation and interface compliance."""
    backend = S3StorageBackend(bucket_name="my-test-bucket", region_name="us-east-1")
    url = await backend.get_file_url("resumes/candidate1.pdf", expires_in=600)
    assert "my-test-bucket" in url


def test_json_log_formatter_scrubs_bearer_tokens():
    """Verify JSONLogFormatter masks Bearer JWT tokens in log records."""
    formatter = JSONLogFormatter()
    record = logging.LogRecord(
        name="test_logger",
        level=logging.INFO,
        pathname="test.py",
        lineno=42,
        msg="User authenticated with Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.doNotLeakThisSignature",
        args=(),
        exc_info=None,
    )
    formatted = formatter.format(record)
    parsed = json.loads(formatted)

    assert "Bearer [REDACTED_TOKEN]" in parsed["message"]
    assert "doNotLeakThisSignature" not in parsed["message"]
    assert parsed["level"] == "INFO"
    assert parsed["logger"] == "test_logger"


def test_json_log_formatter_scrubs_passwords():
    """Verify JSONLogFormatter masks passwords in payload dumps."""
    formatter = JSONLogFormatter()
    record = logging.LogRecord(
        name="test_logger",
        level=logging.INFO,
        pathname="auth.py",
        lineno=10,
        msg='Registration payload received: {"email": "user@example.com", "password": "super_secret_password_123"}',
        args=(),
        exc_info=None,
    )
    formatted = formatter.format(record)
    parsed = json.loads(formatted)

    assert '"password": "[REDACTED]"' in parsed["message"]
    assert "super_secret_password_123" not in parsed["message"]


def test_health_service_phase19_status():
    """Verify HealthService returns Phase 19 completion metadata."""
    settings = Settings(_env_file=None)
    health = HealthService.get_health_status(settings)
    assert "Phase 19" in health.phase
    assert health.status == "ok"


@pytest.mark.asyncio
async def test_health_service_phase19_readiness_checks():
    """Verify HealthService checks storage and coding sandbox in readiness probe."""
    settings = Settings(_env_file=None)
    readiness = await HealthService.get_readiness_status(settings)
    assert "storage" in readiness.checks
    assert "coding_sandbox" in readiness.checks
