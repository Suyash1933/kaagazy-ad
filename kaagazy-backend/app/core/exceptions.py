import logging
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.responses import BaseAPIResponse, ErrorDetail, ErrorResponse

logger = logging.getLogger(__name__)

HTTP_STATUS_TO_CODE = {
    400: "BAD_REQUEST",
    401: "AUTHENTICATION_ERROR",
    403: "AUTHENTICATION_ERROR",
    404: "NOT_FOUND",
    405: "METHOD_NOT_ALLOWED",
    409: "CONFLICT",
}


def _make_error_response(
    status_code: int,
    error: ErrorResponse,
) -> JSONResponse:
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
    errors = exc.errors()
    first = errors[0] if errors else {}
    field = " -> ".join(str(loc) for loc in first.get("loc", []))
    value = first.get("input")
    message = first.get("msg", "Validation error")

    if len(errors) > 1:
        message = f"{message} (and {len(errors) - 1} more error(s))"

    logger.warning(
        "Validation error",
        extra={"field": field, "error_count": len(errors), "path": request.url.path},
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
    code = HTTP_STATUS_TO_CODE.get(exc.status_code, "HTTP_ERROR")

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
    logger.error(
        "Unhandled exception",
        extra={"path": request.url.path, "exception_type": type(exc).__name__},
        exc_info=True,
    )

    response = _make_error_response(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        error=ErrorResponse(
            code="INTERNAL_SERVER_ERROR",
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


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.add_exception_handler(Exception, generic_exception_handler)
