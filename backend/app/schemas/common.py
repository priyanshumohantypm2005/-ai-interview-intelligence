from datetime import UTC, datetime
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, Field

DataT = TypeVar("DataT")


class ErrorDetail(BaseModel):
    """Structured error payload metadata."""

    code: str = Field(..., description="Machine-readable error classification code")
    message: str = Field(..., description="Human-readable error explanation")
    details: dict[str, Any] | list[Any] | None = Field(
        default=None, description="Detailed field errors or contextual metadata"
    )
    request_id: str | None = Field(default=None, description="Traceable request identifier")
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="UTC timestamp when error occurred",
    )


class ErrorResponse(BaseModel):
    """Standardized top-level API error envelope."""

    success: bool = Field(default=False, description="Always false for error responses")
    error: ErrorDetail = Field(..., description="Error payload details")


class APIResponse(BaseModel, Generic[DataT]):
    """Standardized top-level API success envelope."""

    success: bool = Field(default=True, description="Always true for successful operations")
    data: DataT = Field(..., description="Response payload")
    message: str = Field(
        default="Operation completed successfully",
        description="Human-readable operation summary",
    )
