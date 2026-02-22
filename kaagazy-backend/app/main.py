import logging
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from starlette.types import ASGIApp, Receive, Scope, Send

from app.api.v1.endpoints import onboarding, patients
from app.core.config import settings
from app.core.db import Base, engine
from app.core.exceptions import register_exception_handlers
from app.core.logging_config import setup_logging
from app.core.logging_context import set_request_id, set_user_id

# Import models so they are registered with Base.metadata
from app.modules.patient import models  # noqa: F401
from app.modules.user import models as user_models  # noqa: F401
from app.modules.clinic import models as clinic_models  # noqa: F401

setup_logging(settings.LOG_LEVEL)
logger = logging.getLogger(__name__)


class RequestLoggingMiddleware:
    """Pure ASGI middleware — avoids BaseHTTPMiddleware body-streaming issues."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request = Request(scope)
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        set_request_id(request_id)
        set_user_id("")

        logger.info(
            "Request started",
            extra={
                "method": request.method,
                "path": request.url.path,
                "query": str(request.query_params),
                "client_ip": request.client.host if request.client else "",
                "user_agent": request.headers.get("user-agent", ""),
            },
        )

        start = time.perf_counter()
        status_code = 500

        async def send_wrapper(message):
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
                headers = list(message.get("headers", []))
                headers.append((b"x-request-id", request_id.encode()))
                message = {**message, "headers": headers}
            await send(message)

        await self.app(scope, receive, send_wrapper)

        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        logger.info(
            "Request completed",
            extra={
                "status_code": status_code,
                "duration_ms": duration_ms,
            },
        )


def _apply_migrations() -> None:
    """
    Apply incremental schema changes that SQLAlchemy's create_all cannot handle
    (adding/removing columns on already-existing tables).
    Every statement uses IF EXISTS / IF NOT EXISTS so it is safe to run on
    every startup — it becomes a no-op once the schema is up to date.
    """
    # ── Step 1: Ensure enum types have all required values ─────────────────
    # ALTER TYPE ADD VALUE cannot run inside a transaction block on PostgreSQL,
    # so we use a dedicated AUTOCOMMIT connection.
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
        # onboarding_status_enum — lowercase values that match the Python enum
        for val in (
            "clinic_details_pending",
            "documents_pending",
            "email_verification_pending",
            "completed",
        ):
            conn.execute(text(
                f"ALTER TYPE onboarding_status_enum ADD VALUE IF NOT EXISTS '{val}'"
            ))

        # user_role — SQLAlchemy originally created this enum with uppercase
        # member NAMES (DOCTOR, ADMIN, RECEPTIONIST) instead of the title-case
        # VALUES (Doctor, Admin, Receptionist) that the Python code now stores.
        # Add the correct title-case values so new rows can be inserted.
        for val in ("Doctor", "Receptionist", "Admin"):
            conn.execute(text(
                f"ALTER TYPE user_role ADD VALUE IF NOT EXISTS '{val}'"
            ))

    # ── Step 2: Column and data fixes (inside a transaction) ───────────────
    with engine.begin() as conn:
        # onboarding_status moved to clinics; drop it from users if present.
        conn.execute(text(
            "ALTER TABLE users DROP COLUMN IF EXISTS onboarding_status"
        ))

        # onboarding_status now lives on clinics.
        conn.execute(text("""
            ALTER TABLE clinics
                ADD COLUMN IF NOT EXISTS onboarding_status onboarding_status_enum
                    NOT NULL DEFAULT 'documents_pending'
        """))

        # Document S3 URL columns.
        conn.execute(text(
            "ALTER TABLE clinics ADD COLUMN IF NOT EXISTS doc_aadhar_url VARCHAR(500)"
        ))
        conn.execute(text(
            "ALTER TABLE clinics ADD COLUMN IF NOT EXISTS doc_medical_registration_url VARCHAR(500)"
        ))
        conn.execute(text(
            "ALTER TABLE clinics ADD COLUMN IF NOT EXISTS doc_medical_degree_url VARCHAR(500)"
        ))
        conn.execute(text(
            "ALTER TABLE clinics ADD COLUMN IF NOT EXISTS doc_experience_url VARCHAR(500)"
        ))

        # ── Data fixes: uppercase enum values → values the Python code expects ──

        # Fix users.role: DOCTOR/ADMIN/RECEPTIONIST → Doctor/Admin/Receptionist
        conn.execute(text("""
            UPDATE users
            SET role = CASE role::text
                WHEN 'ADMIN'        THEN 'Admin'
                WHEN 'DOCTOR'       THEN 'Doctor'
                WHEN 'RECEPTIONIST' THEN 'Receptionist'
                ELSE role::text
            END::user_role
            WHERE role::text IN ('ADMIN', 'DOCTOR', 'RECEPTIONIST')
        """))

        # Fix clinics.onboarding_status: uppercase names → lowercase Python values
        conn.execute(text("""
            UPDATE clinics
            SET onboarding_status = CASE onboarding_status::text
                WHEN 'PROFILE_PENDING'            THEN 'clinic_details_pending'
                WHEN 'CLINIC_DETAILS_PENDING'     THEN 'clinic_details_pending'
                WHEN 'DOCUMENTS_PENDING'          THEN 'documents_pending'
                WHEN 'EMAIL_VERIFICATION_PENDING' THEN 'email_verification_pending'
                WHEN 'COMPLETED'                  THEN 'completed'
                ELSE onboarding_status::text
            END::onboarding_status_enum
            WHERE onboarding_status::text IN (
                'PROFILE_PENDING', 'CLINIC_DETAILS_PENDING', 'DOCUMENTS_PENDING',
                'EMAIL_VERIFICATION_PENDING', 'COMPLETED'
            )
        """))

    logger.info("Schema migrations applied")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 1. Create any brand-new tables (no-op for tables that already exist).
    Base.metadata.create_all(bind=engine)
    # 2. Apply column-level changes to existing tables.
    _apply_migrations()
    logger.info("Application startup complete")
    yield
    logger.info("Application shutdown")


app = FastAPI(
    title="Kaagazy EMR API",
    description="Electronic Medical Record System API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

register_exception_handlers(app)

app.add_middleware(RequestLoggingMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
app.include_router(patients.router, prefix="/api/v1", tags=["patients"])
app.include_router(onboarding.router, prefix="/api/v1", tags=["onboarding"])


@app.get("/")
async def root():
    return {"message": "Welcome to Kaagazy EMR API"}
