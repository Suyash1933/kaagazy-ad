import logging
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from starlette.types import ASGIApp, Receive, Scope, Send

from app.api.v1.endpoints import allergies, onboarding, patients
from app.core.config import settings
from app.core.constants import AUTH_DISABLED_ALLOWED_ENVS
from app.core.db import Base, engine
from app.core.exceptions import register_exception_handlers
from app.core.logging_config import setup_logging
from app.core.logging_context import set_request_id, set_user_id

# Import models so they are registered with Base.metadata
from app.core import audit as audit_models  # noqa: F401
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
    (adding/removing columns, type changes on already-existing tables).
    Every statement uses IF EXISTS / IF NOT EXISTS so it is safe to run on
    every startup — it becomes a no-op once the schema is up to date.

    Order matters:
      1. Add missing columns first (so later steps can safely reference them).
      2. Convert native enum columns → VARCHAR before touching their data
         (PostgreSQL won't let you assign text back to an enum column directly).
      3. Data fixes on the now-VARCHAR columns (no cast gymnastics needed).
      4. Drop the old PostgreSQL enum types (no columns reference them anymore).
    """
    with engine.begin() as conn:
        # ── Step 1: Structural column additions ─────────────────────────────
        # Drop onboarding_status from users (moved to clinics).
        conn.execute(text("ALTER TABLE users DROP COLUMN IF EXISTS onboarding_status"))

        # onboarding_status on clinics — stored as VARCHAR, not a native PG enum.
        conn.execute(
            text("""
            ALTER TABLE clinics
                ADD COLUMN IF NOT EXISTS onboarding_status VARCHAR
                    NOT NULL DEFAULT 'documents_pending'
        """)
        )

        # Document S3 URL columns.
        conn.execute(
            text(
                "ALTER TABLE clinics ADD COLUMN IF NOT EXISTS doc_aadhar_url VARCHAR(500)"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE clinics ADD COLUMN IF NOT EXISTS doc_medical_registration_url VARCHAR(500)"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE clinics ADD COLUMN IF NOT EXISTS doc_medical_degree_url VARCHAR(500)"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE clinics ADD COLUMN IF NOT EXISTS doc_experience_url VARCHAR(500)"
            )
        )

        # ── Step 2: Convert native PostgreSQL enum columns → VARCHAR ────────
        # Models now use native_enum=False so SQLAlchemy validates enums in
        # Python rather than relying on PG's native enum type. This eliminates
        # a reflection bug: create_all reflects the old PG enum labels and caches
        # them in _object_lookup, making new title-case values unreadable even
        # after ALTER TYPE ADD VALUE succeeds.
        #
        # Casting any enum value to VARCHAR is always valid in PostgreSQL, and
        # casting VARCHAR to VARCHAR is a no-op — so both statements are idempotent.
        conn.execute(
            text("ALTER TABLE users ALTER COLUMN role TYPE VARCHAR USING role::VARCHAR")
        )
        conn.execute(
            text("""
            ALTER TABLE clinics
                ALTER COLUMN onboarding_status TYPE VARCHAR
                USING onboarding_status::VARCHAR
        """)
        )

        # ── Step 3: Data fixes ───────────────────────────────────────────────
        # Columns are VARCHAR now — plain string comparison, no enum casts.

        # users.role: old uppercase names → title-case values Python expects.
        conn.execute(
            text("""
            UPDATE users
            SET role = CASE role
                WHEN 'ADMIN'        THEN 'Admin'
                WHEN 'DOCTOR'       THEN 'Doctor'
                WHEN 'RECEPTIONIST' THEN 'Receptionist'
                ELSE role
            END
            WHERE role IN ('ADMIN', 'DOCTOR', 'RECEPTIONIST')
        """)
        )

        # clinics.onboarding_status: old names → current lowercase values.
        conn.execute(
            text("""
            UPDATE clinics
            SET onboarding_status = CASE onboarding_status
                WHEN 'PROFILE_PENDING'            THEN 'clinic_details_pending'
                WHEN 'CLINIC_DETAILS_PENDING'     THEN 'clinic_details_pending'
                WHEN 'DOCUMENTS_PENDING'          THEN 'documents_pending'
                WHEN 'EMAIL_VERIFICATION_PENDING' THEN 'email_verification_pending'
                WHEN 'COMPLETED'                  THEN 'completed'
                ELSE onboarding_status
            END
            WHERE onboarding_status IN (
                'PROFILE_PENDING', 'CLINIC_DETAILS_PENDING', 'DOCUMENTS_PENDING',
                'EMAIL_VERIFICATION_PENDING', 'COMPLETED'
            )
        """)
        )

        # ── Step 3b: allergies table ────────────────────────────────────────
        # Convert severity → VARCHAR (adds Life-Threatening support without
        # requiring ALTER TYPE ADD VALUE on the native PG enum).
        conn.execute(
            text(
                "ALTER TABLE allergies ALTER COLUMN severity TYPE VARCHAR USING severity::VARCHAR"
            )
        )
        # New reaction_type column — no-op if the column already exists.
        conn.execute(
            text(
                "ALTER TABLE allergies ADD COLUMN IF NOT EXISTS reaction_type VARCHAR(50)"
            )
        )

        # ── Step 4: Drop now-unused PostgreSQL enum types ───────────────────
        # Columns were converted to VARCHAR in step 2, but column DEFAULTs can
        # still hold a reference to the old enum type. Reset them to plain string
        # literals first, then the DROP has no remaining dependents.
        conn.execute(
            text(
                "ALTER TABLE clinics ALTER COLUMN onboarding_status SET DEFAULT 'documents_pending'"
            )
        )
        conn.execute(text("DROP TYPE IF EXISTS user_role"))
        conn.execute(text("DROP TYPE IF EXISTS onboarding_status_enum"))
        conn.execute(text("DROP TYPE IF EXISTS allergy_severity_enum"))

    logger.info("Schema migrations applied")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Guard: AUTH_ENABLED=False is only permitted in known-safe local environments.
    if (
        not settings.AUTH_ENABLED
        and settings.ENVIRONMENT not in AUTH_DISABLED_ALLOWED_ENVS
    ):
        raise RuntimeError(
            f"AUTH_ENABLED must be True in '{settings.ENVIRONMENT}' environment — refusing to start."
        )

    if not settings.AUTH_ENABLED:
        logger.warning(
            "AUTH DISABLED — mock Admin user active (env=%s). "
            "All requests will bypass Cognito and use a hard-coded Admin identity.",
            settings.ENVIRONMENT,
        )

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
app.include_router(allergies.router, prefix="/api/v1", tags=["allergies"])
app.include_router(onboarding.router, prefix="/api/v1", tags=["onboarding"])


@app.get("/")
async def root():
    return {"message": "Welcome to Kaagazy EMR API"}
