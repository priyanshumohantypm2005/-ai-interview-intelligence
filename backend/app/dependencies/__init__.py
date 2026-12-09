"""Reusable FastAPI route dependencies."""

from app.dependencies.auth import (
    get_auth_service,
    get_current_active_user,
    get_current_user,
    get_optional_current_user,
    require_role,
)
from app.dependencies.common import get_app_settings, get_health_service, get_request_id

__all__ = [
    "get_app_settings",
    "get_auth_service",
    "get_current_active_user",
    "get_current_user",
    "get_health_service",
    "get_optional_current_user",
    "get_request_id",
    "require_role",
]
