"""Application exceptions and global exception handler."""

from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel


class ErrorResponse(BaseModel):
    """Standard error response structure."""

    error: str
    code: str
    detail: str | None = None
    request_id: str | None = None


class AppException(Exception):
    """
    Base application exception.

    Subclass this for domain-specific exceptions.

    Usage:
        class BatchNotFoundError(AppException):
            def __init__(self, batch_id: str):
                super().__init__(
                    status_code=404,
                    error="BatchNotFound",
                    detail=f"Batch {batch_id} not found",
                )
    """

    def __init__(
        self,
        status_code: int = 500,
        error: str = "InternalError",
        detail: str | None = None,
    ) -> None:
        self.status_code = status_code
        self.error = error
        self.detail = detail
        super().__init__(detail or error)


class NotFoundError(AppException):
    """Resource not found."""

    def __init__(self, resource: str, id: Any) -> None:
        super().__init__(
            status_code=404,
            error=f"{resource}NotFound",
            detail=f"{resource} with id '{id}' not found",
        )


class ConflictError(AppException):
    """Resource conflict (e.g., already exists, already claimed)."""

    def __init__(self, detail: str) -> None:
        super().__init__(
            status_code=409,
            error="Conflict",
            detail=detail,
        )


class ValidationError(AppException):
    """Business validation error."""

    def __init__(self, detail: str) -> None:
        super().__init__(
            status_code=422,
            error="ValidationError",
            detail=detail,
        )


async def exception_handler(request: Request, exc: AppException) -> JSONResponse:
    """
    Global exception handler for AppException.

    Returns a consistent JSON error response.
    """
    request_id = getattr(request.state, "request_id", None)

    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(
            error=exc.error,
            code=exc.error.upper().replace(" ", "_"),
            detail=exc.detail,
            request_id=request_id,
        ).model_dump(),
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Register all exception handlers on the FastAPI app."""
    app.add_exception_handler(AppException, exception_handler)  # type: ignore
