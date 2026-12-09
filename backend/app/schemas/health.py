from datetime import UTC, datetime

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Overall application health and service metadata."""

    status: str = Field(default="ok", description="Overall health status")
    name: str = Field(..., description="Service application name")
    version: str = Field(..., description="Application semantic version")
    phase: str = Field(..., description="Current development phase")
    environment: str = Field(..., description="Runtime environment (development/production)")
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="UTC timestamp of the check",
    )


class LivenessResponse(BaseModel):
    """Process liveness probe response."""

    status: str = Field(default="ok", description="Process liveness indicator")
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="UTC timestamp of liveness probe",
    )


class ReadinessResponse(BaseModel):
    """Traffic readiness probe response."""

    status: str = Field(default="ok", description="Readiness status for accepting requests")
    environment: str = Field(..., description="Runtime environment")
    checks: dict[str, str] = Field(
        default_factory=dict,
        description="Status of active subsystem dependencies",
    )
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="UTC timestamp of readiness probe",
    )
