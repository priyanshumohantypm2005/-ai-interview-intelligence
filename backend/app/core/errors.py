from datetime import UTC, datetime
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.exceptions import AppException
from app.core.logging import logger
from app.schemas.common import ErrorDetail, ErrorResponse


def _build_error_response(
    code: str,
    message: str,
    status_code: int,
    request: Request,
    details: dict[str, Any] | list[Any] | None = None,
) -> JSONResponse:
    """Helper to assemble a standardized ErrorResponse JSONResponse."""
    request_id = getattr(request.state, "request_id", None)
    error_payload = ErrorResponse(
        success=False,
        error=ErrorDetail(
            code=code,
            message=message,
            details=details,
            request_id=request_id,
            timestamp=datetime.now(UTC),
        ),
    )
    headers = {"X-Request-ID": request_id} if request_id else {}
    return JSONResponse(
        status_code=status_code,
        content=error_payload.model_dump(mode="json"),
        headers=headers,
    )


async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    """Handle custom application domain exceptions."""
    logger.warning(
        "Application exception: code=%s message=%s path=%s",
        exc.error_code,
        exc.message,
        request.url.path,
    )
    return _build_error_response(
        code=exc.error_code,
        message=exc.message,
        status_code=exc.status_code,
        request=request,
        details=exc.details,
    )


def _sanitize_validation_errors(errors: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Ensure all error context fields (such as Exception instances) are JSON-serializable."""
    sanitized: list[dict[str, Any]] = []
    for err in errors:
        clean_err = dict(err)
        if "ctx" in clean_err and isinstance(clean_err["ctx"], dict):
            clean_ctx: dict[str, Any] = {}
            for k, v in clean_err["ctx"].items():
                clean_ctx[k] = str(v) if isinstance(v, Exception) else v
            clean_err["ctx"] = clean_ctx
        sanitized.append(clean_err)
    return sanitized


async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Handle Pydantic request validation failures."""
    sanitized_errors = _sanitize_validation_errors(exc.errors())
    logger.info(
        "Validation error: path=%s errors=%s",
        request.url.path,
        sanitized_errors,
    )
    return _build_error_response(
        code="VALIDATION_ERROR",
        message="Request payload or parameter validation failed.",
        status_code=422,
        request=request,
        details=sanitized_errors,
    )



async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    """Handle standard HTTP exceptions (404, 405, etc.)."""
    error_code = "NOT_FOUND" if exc.status_code == status.HTTP_404_NOT_FOUND else "HTTP_ERROR"
    return _build_error_response(
        code=error_code,
        message=str(exc.detail),
        status_code=exc.status_code,
        request=request,
    )


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handle unhandled server exceptions safely without leaking internal traces."""
    logger.error(
        "Unhandled exception: %s on path=%s",
        exc,
        request.url.path,
        exc_info=True,
    )
    return _build_error_response(
        code="INTERNAL_SERVER_ERROR",
        message="An unexpected server error occurred. Please try again later.",
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        request=request,
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Register all centralized exception handlers on the FastAPI application."""
    app.add_exception_handler(AppException, app_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)
