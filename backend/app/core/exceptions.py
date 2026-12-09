from typing import Any


class AppException(Exception):
    """Base application domain exception for all expected operational errors."""

    def __init__(
        self,
        message: str = "An application error occurred.",
        error_code: str = "APPLICATION_ERROR",
        status_code: int = 500,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.status_code = status_code
        self.details = details or {}


class BadRequestError(AppException):
    """Raised when client input or request parameters are invalid."""

    def __init__(
        self,
        message: str = "Invalid request parameters or payload.",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            message=message,
            error_code="BAD_REQUEST",
            status_code=400,
            details=details,
        )


class NotFoundError(AppException):
    """Raised when a requested resource does not exist."""

    def __init__(
        self,
        message: str = "Requested resource was not found.",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            message=message,
            error_code="NOT_FOUND",
            status_code=404,
            details=details,
        )


class UnauthorizedError(AppException):
    """Raised when authentication is missing, invalid, or expired."""

    def __init__(
        self,
        message: str = "Authentication required or invalid credentials.",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            message=message,
            error_code="UNAUTHORIZED",
            status_code=401,
            details=details,
        )


class ForbiddenError(AppException):
    """Raised when an authenticated user lacks permissions for an operation."""

    def __init__(
        self,
        message: str = "You do not have permission to access this resource.",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            message=message,
            error_code="FORBIDDEN",
            status_code=403,
            details=details,
        )


class ConflictError(AppException):
    """Raised when a resource state conflict occurs."""

    def __init__(
        self,
        message: str = "Resource conflict encountered.",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            message=message,
            error_code="CONFLICT",
            status_code=409,
            details=details,
        )


class InternalError(AppException):
    """Raised for unexpected internal server errors."""

    def __init__(
        self,
        message: str = "An internal server error occurred.",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            message=message,
            error_code="INTERNAL_SERVER_ERROR",
            status_code=500,
            details=details,
        )
