import logging
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from starlette.types import ASGIApp, Receive, Scope, Send

from app.api.v1.endpoints import onboarding, patients
from app.modules.visit.router import router as visits_router  # PR-1
from app.core.config import settings
from app.core.db import Base, engine
from app.core.exceptions import register_exception_handlers
from app.core.logging_config import setup_logging
from app.core.logging_context import set_ip_address, set_request_id, set_user_id  # PR-A1

# Import models so they are registered with Base.metadata
from app.core import audit as audit_models  # noqa: F401
from app.core import compliance_audit as compliance_audit_models  # noqa: F401  # PR-A2
from app.modules.patient import models  # noqa: F401
from app.modules.user import models as user_models  # noqa: F401
from app.modules.clinic import models as clinic_models  # noqa: F401
from app.modules.visit import models as visit_models  # noqa: F401  # PR-1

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
        set_ip_address(request.client.host if request.client else "")  # PR-A1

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

        # ── PR-A7: FK constraint corrections on visits and vitals ────────────
        # visits → patients: RESTRICT (cannot delete patient who has visits).
        # vitals → visits:   CASCADE  (deleting a visit cleans up its vitals).
        #
        # SQLAlchemy create_all generates ON DELETE NO ACTION by default.
        # These DO blocks find the SA-generated constraint name and upgrade it.
        #
        # Safety: RESTRICT ≈ NO ACTION for non-deferrable PG constraints.
        # Brief ShareRowExclusive lock is acquired; run during maintenance window
        # on tables with heavy write load in production.
        # The IF FOUND guard makes each block a no-op on subsequent startups.
        conn.execute(
            text("""
            DO $$
            DECLARE v_cname TEXT;
            BEGIN
                SELECT rc.constraint_name INTO v_cname
                FROM information_schema.referential_constraints rc
                JOIN information_schema.key_column_usage kcu
                    ON kcu.constraint_name = rc.constraint_name
                WHERE kcu.table_name = 'visits'
                  AND kcu.column_name = 'patient_id'
                  AND rc.delete_rule NOT IN ('RESTRICT', 'NO ACTION');
                IF FOUND THEN
                    EXECUTE 'ALTER TABLE visits DROP CONSTRAINT '
                            || quote_ident(v_cname);
                    ALTER TABLE visits ADD CONSTRAINT fk_visits_patient_restrict
                        FOREIGN KEY (patient_id)
                        REFERENCES patients(patient_id)
                        ON DELETE RESTRICT;
                END IF;
            END $$;
        """)
        )
        conn.execute(
            text("""
            DO $$
            DECLARE v_cname TEXT;
            BEGIN
                SELECT rc.constraint_name INTO v_cname
                FROM information_schema.referential_constraints rc
                JOIN information_schema.key_column_usage kcu
                    ON kcu.constraint_name = rc.constraint_name
                WHERE kcu.table_name = 'vitals'
                  AND kcu.column_name = 'visit_id'
                  AND rc.delete_rule != 'CASCADE';
                IF FOUND THEN
                    EXECUTE 'ALTER TABLE vitals DROP CONSTRAINT '
                            || quote_ident(v_cname);
                    ALTER TABLE vitals ADD CONSTRAINT fk_vitals_visit_cascade
                        FOREIGN KEY (visit_id)
                        REFERENCES visits(visit_id)
                        ON DELETE CASCADE;
                END IF;
            END $$;
        """)
        )

        # ── PR-9: SOAP alignment columns on visits ───────────────────────────
        # visit_type: encounter categorisation (OPD/IPD/Emergency/Follow-up/Teleconsult)
        # subjective: S in SOAP — patient-reported symptoms / HPI
        # objective:  O in SOAP — clinician observations / physical exam findings
        # All nullable; safe no-op on subsequent startups via IF NOT EXISTS.
        conn.execute(
            text("ALTER TABLE visits ADD COLUMN IF NOT EXISTS visit_type VARCHAR(20)")
        )
        conn.execute(
            text("ALTER TABLE visits ADD COLUMN IF NOT EXISTS subjective TEXT")
        )
        conn.execute(
            text("ALTER TABLE visits ADD COLUMN IF NOT EXISTS objective TEXT")
        )

        # ── PR-8: Offline sync columns on visits ────────────────────────────
        # All columns are nullable — PostgreSQL adds them with an instant metadata
        # update (no row rewrite, no table lock) for nullable columns on PG 11+.
        # IF NOT EXISTS makes every startup a safe no-op once applied.
        conn.execute(
            text("ALTER TABLE visits ADD COLUMN IF NOT EXISTS sync_version INTEGER")
        )
        conn.execute(
            text(
                "ALTER TABLE visits ADD COLUMN IF NOT EXISTS sync_status VARCHAR(20)"
            )
        )
        conn.execute(
            text("ALTER TABLE visits ADD COLUMN IF NOT EXISTS device_id UUID")
        )
        conn.execute(
            text(
                "ALTER TABLE visits ADD COLUMN IF NOT EXISTS"
                " last_synced_at TIMESTAMP WITH TIME ZONE"
            )
        )

    logger.info("Schema migrations applied")


# ── PR-A6: Concurrent index creation ──────────────────────────────────────────
# CREATE INDEX CONCURRENTLY cannot run inside any transaction block.
# We use an AUTOCOMMIT connection so each statement executes outside a
# transaction.  Individual failures are isolated — one bad index never
# prevents the rest or blocks application startup.
#
# ⚠️  Production note: on tables with millions of rows the FIRST run of
# CONCURRENTLY index creation can take several minutes.  On subsequent
# startups it becomes an instant no-op (IF NOT EXISTS).
# For large prod deployments run this as an offline maintenance script
# before deploying, then the startup path is always a no-op.
#
# Index rationale:
#   idx_patient_contact      — contact_number: 90-sec patient lookup goal
#   idx_patient_name         — (last_name, first_name): name search
#   idx_patient_sync         — server_updated_at: offline delta-sync queries
#   idx_contact_aadhar       — aadhar_number: unique-but-named for traceability
#   idx_visit_patient_date   — (patient_id, visit_date DESC): visit timeline
#   idx_visit_doctor_date    — (doctor_id, visit_date DESC): doctor dashboard
#   idx_audit_timestamp      — audit_logs.created_at: compliance date queries
#   idx_compliance_audit_ts  — compliance_audit_logs.timestamp: same
#   idx_compliance_patient   — compliance_audit_logs.patient_id: "who saw patient X"
#
# Skipped (tables not yet created):
#   idx_appt_doctor_status  — appointments table (future sprint)
#   idx_drug_generic_name   — drug_master table (future sprint)


def _apply_concurrent_indexes() -> None:
    """Create performance and compliance indexes using AUTOCOMMIT connections."""
    _INDEXES = [
        ("idx_patient_contact",     "patients",              "contact_number"),
        ("idx_patient_name",        "patients",              "last_name, first_name"),
        ("idx_patient_sync",        "patients",              "server_updated_at DESC"),
        ("idx_contact_aadhar",      "patient_contacts",      "aadhar_number"),
        ("idx_visit_patient_date",  "visits",                "patient_id, visit_date DESC"),
        ("idx_visit_doctor_date",   "visits",                "doctor_id, visit_date DESC"),
        ("idx_audit_timestamp",     "audit_logs",            "created_at DESC"),
        ("idx_compliance_audit_ts", "compliance_audit_logs", "timestamp DESC"),
        ("idx_compliance_patient",  "compliance_audit_logs", "patient_id"),
    ]
    # Note: table and column names here are 100% developer-controlled constants.
    # There is no user input reaching this f-string.
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
        for idx_name, table_name, columns in _INDEXES:
            try:
                conn.execute(
                    text(
                        f"CREATE INDEX CONCURRENTLY IF NOT EXISTS {idx_name}"
                        f" ON {table_name} ({columns})"
                    )
                )
                logger.debug("Index ensured: %s on %s(%s)", idx_name, table_name, columns)
            except Exception:
                # Log and continue — a missing index degrades performance but
                # does NOT break correctness.  It will retry on next startup.
                logger.warning(
                    "Could not create index %s on %s — will retry on next startup",
                    idx_name,
                    table_name,
                    exc_info=True,
                )
    logger.info("Concurrent index pass complete")


_AUTH_DISABLED_ALLOWED_ENVS = {"local", "development", "test"}


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Guard: AUTH_ENABLED=False is only permitted in known-safe local environments.
    if (
        not settings.AUTH_ENABLED
        and settings.ENVIRONMENT not in _AUTH_DISABLED_ALLOWED_ENVS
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
    # 2. Apply column-level changes to existing tables (runs in a transaction).
    _apply_migrations()
    # 3. Create/verify performance + compliance indexes (AUTOCOMMIT — outside tx).
    #    Each index uses IF NOT EXISTS so this is a no-op after first startup.
    _apply_concurrent_indexes()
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
app.include_router(visits_router, prefix="/api/v1", tags=["visits"])  # PR-1


@app.get("/")
async def root():
    return {"message": "Welcome to Kaagazy EMR API"}
