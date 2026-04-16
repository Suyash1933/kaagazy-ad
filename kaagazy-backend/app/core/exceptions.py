import logging
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.domain_errors import (
    AuthenticationError,
    ConflictError,
    DomainError,
    DomainValidationError,
    ForbiddenError,
    NotFoundError,
)
from app.core.constants import HTTP_ERROR_CODE, HTTP_STATUS_TO_CODE, INTERNAL_SERVER_ERROR_CODE
from app.core.responses import BaseAPIResponse, ErrorDetail, ErrorResponse

logger = logging.getLogger(__name__)


def unauthorized(detail: str) -> HTTPException:
    """Return a 401 Unauthorized HTTPException."""
    return HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=detail)


def _make_error_response(
    status_code: int,
    error: ErrorResponse,
) -> JSONResponse:
    """Serialize a BaseAPIResponse error envelope into a JSONResponse."""
    body = BaseAPIResponse(
        success=False,
        error=error,
        timestamp=datetime.now(timezone.utc),
    )
    return JSONResponse(
        status_code=status_code,
        content=body.model_dump(mode="json"),
    )


async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Normalize Pydantic validation errors into the standard error envelope."""
    errors = exc.errors()
    first = errors[0] if errors else {}
    # Build a human-readable field path, skipping the leading 'body' loc
    raw_locs = [str(loc) for loc in first.get("loc", [])]
    display_locs = raw_locs[1:] if raw_locs and raw_locs[0] == "body" else raw_locs
    field = " → ".join(raw_locs)
    display_field = " → ".join(display_locs) if display_locs else field
    value = first.get("input")
    base_message = first.get("msg", "Validation error")

    # Include field in message so the frontend toast shows which field failed
    message = f"{base_message}: {display_field}" if display_field else base_message

    if len(errors) > 1:
        message = f"{message} (and {len(errors) - 1} more error(s))"

    logger.warning(
        "Validation error",
        extra={
            "field": field,
            "error_count": len(errors),
            "path": request.url.path,
            "errors": [{"loc": e.get("loc"), "msg": e.get("msg"), "type": e.get("type")} for e in errors],
        },
    )

    return _make_error_response(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        error=ErrorResponse(
            code="VALIDATION_ERROR",
            message=message,
            details=ErrorDetail(field=field, value=str(value) if value is not None else None),
        ),
    )


async def http_exception_handler(
    request: Request, exc: HTTPException
) -> JSONResponse:
    """Convert HTTPException into the standard error envelope."""
    code = HTTP_STATUS_TO_CODE.get(exc.status_code, HTTP_ERROR_CODE)

    if exc.status_code >= 500:
        logger.error(
            "HTTP error",
            extra={"status_code": exc.status_code, "code": code, "path": request.url.path},
        )
    else:
        logger.warning(
            "HTTP error",
            extra={"status_code": exc.status_code, "code": code, "path": request.url.path},
        )

    return _make_error_response(
        status_code=exc.status_code,
        error=ErrorResponse(
            code=code,
            message=str(exc.detail),
        ),
    )


async def generic_exception_handler(
    request: Request, exc: Exception
) -> JSONResponse:
    """Catch-all for unhandled exceptions - returns a 500 with no internal detail exposed."""
    logger.error(
        "Unhandled exception",
        extra={"path": request.url.path, "exception_type": type(exc).__name__},
        exc_info=True,
    )

    response = _make_error_response(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        error=ErrorResponse(
            code=INTERNAL_SERVER_ERROR_CODE,
            message="An unexpected error occurred",
        ),
    )

    # FastAPI's ServerErrorMiddleware sits OUTSIDE CORSMiddleware in the middleware
    # stack, so 500 responses handled here bypass CORSMiddleware and lack CORS
    # headers. Add them manually so the browser can read the error body.
    origin = request.headers.get("origin", "")
    if origin in settings.CORS_ORIGINS:
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Access-Control-Allow-Credentials"] = "true"
        response.headers["Vary"] = "Origin"

    return response


async def domain_error_handler(request: Request, exc: DomainError) -> JSONResponse:
    """Convert a service-layer DomainError into the standard HTTP error envelope."""
    code = HTTP_STATUS_TO_CODE.get(exc.status_code, HTTP_ERROR_CODE)
    logger.warning(
        "Domain error",
        extra={"status_code": exc.status_code, "code": code, "path": request.url.path},
    )
    return _make_error_response(
        status_code=exc.status_code,
        error=ErrorResponse(code=code, message=exc.message),
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Attach all custom exception handlers to the FastAPI application.

    Registration order matters: subclasses must be registered before the base
    DomainError handler, otherwise FastAPI matches the base class first.
    """
    app.add_exception_handler(NotFoundError, domain_error_handler)
    app.add_exception_handler(ConflictError, domain_error_handler)
    app.add_exception_handler(ForbiddenError, domain_error_handler)
    app.add_exception_handler(AuthenticationError, domain_error_handler)
    app.add_exception_handler(DomainValidationError, domain_error_handler)
    app.add_exception_handler(DomainError, domain_error_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.add_exception_handler(Exception, generic_exception_handler)
