import logging
import os
import re
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from starlette.types import ASGIApp, Receive, Scope, Send
from app.api.v1.endpoints import doctors
from app.modules.doctor import models as doctor_models  # noqa: F401
from app.modules.appointment import models as appointment_models  # noqa: F401
from app.modules.appointment.router import router as appointments_router

from app.api.v1.endpoints import allergies, onboarding, patients
from app.modules.visit.router import router as visits_router
from app.modules.prescription.router import router as prescriptions_router
from app.modules.soap_note.router import router as soap_note_router
from app.modules.drug.router import router as drug_router
from app.modules.soap_note import models as soap_note_models  # noqa: F401
from app.core.config import settings
from app.core.constants import AUTH_DISABLED_ALLOWED_ENVS
from app.core.db import Base, engine, test_engine
from app.core.exceptions import register_exception_handlers
from app.core.logging_config import setup_logging
from app.core.logging_context import set_ip_address, set_request_id, set_user_id

from app.core import audit as audit_models  # noqa: F401
from app.core import compliance_audit as compliance_audit_models  # noqa: F401
from app.modules.patient import models  # noqa: F401
from app.modules.user import models as user_models  # noqa: F401
from app.modules.clinic import models as clinic_models  # noqa: F401
from app.modules.visit import models as visit_models  # noqa: F401
from app.modules.prescription import models as prescription_models  # noqa: F401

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
        set_ip_address(request.client.host if request.client else "")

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
    """Incremental schema changes that create_all cannot handle. Idempotent on every startup."""
    with engine.begin() as conn:
        conn.execute(text("ALTER TABLE users DROP COLUMN IF EXISTS onboarding_status"))

        conn.execute(
            text("""
            ALTER TABLE clinics
                ADD COLUMN IF NOT EXISTS onboarding_status VARCHAR
                    NOT NULL DEFAULT 'documents_pending'
        """)
        )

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

        # Convert native enum columns → VARCHAR (idempotent; no-op if already VARCHAR).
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

        # Normalise enum values to the casing Python expects.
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

        # ── Allergies table ────────────────────────────────────────────────
        conn.execute(
            text(
                "ALTER TABLE allergies ALTER COLUMN severity TYPE VARCHAR USING severity::VARCHAR"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE allergies ADD COLUMN IF NOT EXISTS reaction_type VARCHAR(50)"
            )
        )

        # ── Drop legacy PostgreSQL enum types ──────────────────────────────
        # Reset DEFAULTs first so the types are not still referenced.
        conn.execute(
            text(
                "ALTER TABLE clinics ALTER COLUMN onboarding_status SET DEFAULT 'documents_pending'"
            )
        )
        conn.execute(text("DROP TYPE IF EXISTS user_role"))
        conn.execute(text("DROP TYPE IF EXISTS onboarding_status_enum"))
        conn.execute(text("DROP TYPE IF EXISTS allergy_severity_enum"))

        # Upgrade FK rules: visits→patients RESTRICT, vitals→visits CASCADE.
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

        conn.execute(
            text("ALTER TABLE visits ADD COLUMN IF NOT EXISTS visit_type VARCHAR(20)")
        )
        conn.execute(
            text("ALTER TABLE visits ADD COLUMN IF NOT EXISTS subjective TEXT")
        )
        conn.execute(
            text("ALTER TABLE visits ADD COLUMN IF NOT EXISTS objective TEXT")
        )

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

        # Move notes from vitals → visits; add lab_tests (array) and advice to visits.
        conn.execute(text("ALTER TABLE visits ADD COLUMN IF NOT EXISTS notes TEXT"))
        conn.execute(text("ALTER TABLE visits ADD COLUMN IF NOT EXISTS lab_tests TEXT[]"))
        conn.execute(text("ALTER TABLE visits ADD COLUMN IF NOT EXISTS advice TEXT"))
        conn.execute(text("ALTER TABLE vitals DROP COLUMN IF EXISTS notes"))
        conn.execute(text("ALTER TABLE vitals ADD COLUMN IF NOT EXISTS blood_sugar NUMERIC(6,1)"))
        conn.execute(text("ALTER TABLE prescriptions ADD COLUMN IF NOT EXISTS observation TEXT"))
        # If lab_tests was previously created as TEXT, convert it to TEXT[].
        conn.execute(text("""
            DO $$
            BEGIN
                IF EXISTS (
                    SELECT 1 FROM information_schema.columns
                    WHERE table_name = 'visits'
                      AND column_name = 'lab_tests'
                      AND data_type = 'text'
                      AND udt_name != '_text'
                ) THEN
                    ALTER TABLE visits ALTER COLUMN lab_tests TYPE TEXT[]
                        USING ARRAY[lab_tests]::TEXT[];
                END IF;
            END $$;
        """))

        # ── Patient display ID: per-clinic counter table ────────────────────
        conn.execute(text("""
            ALTER TABLE patients
                ADD COLUMN IF NOT EXISTS patient_no BIGINT
        """))
        # Per-clinic atomic counter table.
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS clinic_patient_counters (
                clinic_id UUID PRIMARY KEY,
                last_no   BIGINT NOT NULL DEFAULT 0
            )
        """))
        # Backfill existing patients: assign per-clinic sequential numbers.
        # Offset by existing max per clinic so new rows never collide with already-assigned ones.
        conn.execute(text("""
            WITH clinic_max AS (
                SELECT clinic_id, COALESCE(MAX(patient_no), 0) AS max_no
                FROM patients
                WHERE patient_no IS NOT NULL
                GROUP BY clinic_id
            ),
            numbered AS (
                SELECT p.patient_id, p.clinic_id,
                       COALESCE(cm.max_no, 0) + ROW_NUMBER() OVER (
                           PARTITION BY p.clinic_id ORDER BY p.created_at, p.patient_id
                       ) AS rn
                FROM patients p
                LEFT JOIN clinic_max cm ON cm.clinic_id = p.clinic_id
                WHERE p.patient_no IS NULL
            )
            UPDATE patients p
            SET patient_no = n.rn
            FROM numbered n
            WHERE p.patient_id = n.patient_id
        """))
        # Seed counters from backfilled data.
        conn.execute(text("""
            INSERT INTO clinic_patient_counters (clinic_id, last_no)
            SELECT clinic_id, MAX(patient_no)
            FROM patients
            WHERE patient_no IS NOT NULL
            GROUP BY clinic_id
            ON CONFLICT (clinic_id) DO UPDATE
                SET last_no = GREATEST(
                    clinic_patient_counters.last_no,
                    EXCLUDED.last_no
                )
        """))
        # Drop old global unique constraint if it exists from a prior migration run.
        conn.execute(text("""
            DO $$
            BEGIN
                IF EXISTS (
                    SELECT 1 FROM pg_constraint WHERE conname = 'uq_patients_patient_no'
                ) THEN
                    ALTER TABLE patients DROP CONSTRAINT uq_patients_patient_no;
                END IF;
            END $$
        """))
        # Remove the nextval default first (sequence can't be dropped while referenced).
        conn.execute(text("""
            ALTER TABLE patients ALTER COLUMN patient_no DROP DEFAULT
        """))
        # Drop old global sequence if it exists.
        conn.execute(text("DROP SEQUENCE IF EXISTS patient_no_seq"))
        # Add composite unique constraint (clinic_id, patient_no).
        conn.execute(text("""
            DO $$
            BEGIN
                IF NOT EXISTS (
                    SELECT 1 FROM pg_constraint
                    WHERE conname = 'uq_patients_clinic_patient_no'
                ) THEN
                    ALTER TABLE patients
                        ADD CONSTRAINT uq_patients_clinic_patient_no
                        UNIQUE (clinic_id, patient_no);
                END IF;
            END $$
        """))

        # ── Doctor display ID: global sequence on users table ──────────────
        conn.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS user_no BIGINT"))
        conn.execute(text("CREATE SEQUENCE IF NOT EXISTS user_no_seq START WITH 1"))
        # Backfill existing users. Offset by current max so new rows never collide.
        conn.execute(text("""
            WITH current_max AS (
                SELECT COALESCE(MAX(user_no), 0) AS max_no FROM users WHERE user_no IS NOT NULL
            ),
            numbered AS (
                SELECT user_id,
                       (SELECT max_no FROM current_max) +
                       ROW_NUMBER() OVER (ORDER BY created_at, user_id) AS rn
                FROM users WHERE user_no IS NULL
            )
            UPDATE users u SET user_no = n.rn FROM numbered n WHERE u.user_id = n.user_id
        """))
        # Advance sequence past highest backfilled value.
        conn.execute(text("""
            SELECT setval('user_no_seq',
                COALESCE((SELECT MAX(user_no) FROM users), 0) + 1, false)
        """))
        conn.execute(text(
            "ALTER TABLE users ALTER COLUMN user_no SET DEFAULT nextval('user_no_seq')"
        ))
        conn.execute(text("""
            DO $$
            BEGIN
                IF NOT EXISTS (
                    SELECT 1 FROM pg_constraint WHERE conname = 'uq_users_user_no'
                ) THEN
                    ALTER TABLE users ADD CONSTRAINT uq_users_user_no UNIQUE (user_no);
                END IF;
            END $$
        """))

        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS soap_notes (
                soap_note_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                visit_id UUID NOT NULL UNIQUE REFERENCES visits(visit_id) ON DELETE CASCADE,
                chief_complaint TEXT,
                hpi TEXT,
                ros TEXT,
                physical_exam TEXT,
                lab_results TEXT,
                primary_dx TEXT,
                differential_dx TEXT,
                clinical_impression TEXT,
                medications_text TEXT,
                procedures TEXT,
                follow_up TEXT,
                patient_education TEXT,
                referrals TEXT,
                created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
                updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
                created_by UUID REFERENCES users(user_id)
            )
        """))

        # ── Drug Master: migrate to new schema ────────────────────────────────
        # Enable pg_trgm for fuzzy search
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS pg_trgm"))

        # Add new columns (idempotent)
        conn.execute(text("ALTER TABLE drug_master ADD COLUMN IF NOT EXISTS drug_name VARCHAR(200)"))
        conn.execute(text("ALTER TABLE drug_master ADD COLUMN IF NOT EXISTS drug_type VARCHAR(20)"))
        conn.execute(text("ALTER TABLE drug_master ADD COLUMN IF NOT EXISTS manufacturer VARCHAR(200)"))
        conn.execute(text("ALTER TABLE drug_master ADD COLUMN IF NOT EXISTS strength VARCHAR(50)"))
        conn.execute(text("ALTER TABLE drug_master ADD COLUMN IF NOT EXISTS unit VARCHAR(20)"))
        conn.execute(text("ALTER TABLE drug_master ADD COLUMN IF NOT EXISTS is_controlled_substance BOOLEAN NOT NULL DEFAULT false"))
        conn.execute(text("ALTER TABLE drug_master ADD COLUMN IF NOT EXISTS clinic_id UUID REFERENCES clinics(clinic_id) ON DELETE CASCADE"))
        conn.execute(text("ALTER TABLE drug_master ADD COLUMN IF NOT EXISTS is_active BOOLEAN NOT NULL DEFAULT true"))

        # Backfill drug_name from generic_name for any legacy rows
        conn.execute(text("""
            UPDATE drug_master
            SET drug_name = generic_name
            WHERE drug_name IS NULL AND generic_name IS NOT NULL
        """))

        # Backfill strength for any legacy rows that have none
        conn.execute(text("""
            UPDATE drug_master SET strength = 'N/A' WHERE strength IS NULL
        """))

        # Backfill drug_type for any legacy rows
        conn.execute(text("""
            UPDATE drug_master SET drug_type = 'tablet' WHERE drug_type IS NULL
        """))

        # Make the new required columns NOT NULL now that they are backfilled
        conn.execute(text("ALTER TABLE drug_master ALTER COLUMN drug_name SET NOT NULL"))
        conn.execute(text("ALTER TABLE drug_master ALTER COLUMN drug_type SET NOT NULL"))
        conn.execute(text("ALTER TABLE drug_master ALTER COLUMN strength SET NOT NULL"))

        # Deduplicate unique index: global drugs (clinic_id IS NULL)
        conn.execute(text("""
            CREATE UNIQUE INDEX IF NOT EXISTS uq_drug_global
            ON drug_master (LOWER(generic_name), LOWER(strength))
            WHERE clinic_id IS NULL
        """))

        # Deduplicate unique index: clinic-specific drugs
        conn.execute(text("""
            CREATE UNIQUE INDEX IF NOT EXISTS uq_drug_clinic
            ON drug_master (LOWER(generic_name), LOWER(strength), clinic_id)
            WHERE clinic_id IS NOT NULL
        """))

        # Drop legacy columns no longer in the ORM model (idempotent).
        # SAFETY: column names below are hardcoded string literals defined in this
        # function — they are NOT derived from user input, so there is no injection
        # risk.  Do not make this list dynamic without adding an allowlist check.
        _LEGACY_DRUG_COLS = (
            "brand_names", "drug_class", "dosage_forms", "standard_dosages",
            "contraindications", "common_interactions", "pregnancy_category",
            "requires_prescription", "is_controlled",
        )
        _ALLOWED_COL_RE = re.compile(r"^[a-z_]+$")
        for col in _LEGACY_DRUG_COLS:
            if not _ALLOWED_COL_RE.match(col):
                raise ValueError(f"Unexpected column name in migration allowlist: {col!r}")
            conn.execute(text(f"ALTER TABLE drug_master DROP COLUMN IF EXISTS {col}"))

        # ── Doctor soft-delete columns ─────────────────────────────────────
        conn.execute(text(
            "ALTER TABLE doctors ADD COLUMN IF NOT EXISTS deleted_at TIMESTAMP WITH TIME ZONE"
        ))
        conn.execute(text(
            "ALTER TABLE doctors ADD COLUMN IF NOT EXISTS deleted_by UUID"
        ))

    logger.info("Schema migrations applied")


def _apply_concurrent_indexes() -> None:
    """Create performance indexes using AUTOCOMMIT (CONCURRENTLY cannot run in a transaction).

    All index names, table names, and column expressions in _INDEXES / _GIN_INDEXES are
    hardcoded string literals defined in this function — not user-supplied. The runtime
    regex checks below are a defense-in-depth guard so a future developer can't introduce
    user-derived identifiers into these tuples without it failing loudly.
    """
    # `^[a-z_][a-z0-9_]*$` — single SQL identifier (no quotes, no special chars).
    _IDENT_RE = re.compile(r"^[a-z_][a-z0-9_]*$")
    # Column expression: comma-separated identifiers, each optionally followed by ASC/DESC.
    _COLS_RE  = re.compile(
        r"^\s*[a-z_][a-z0-9_]*(?:\s+(?:ASC|DESC))?"
        r"(?:\s*,\s*[a-z_][a-z0-9_]*(?:\s+(?:ASC|DESC))?)*\s*$",
        re.IGNORECASE,
    )

    def _check(idx_name: str, table_name: str, columns: str) -> None:
        if not _IDENT_RE.match(idx_name):
            raise ValueError(f"Unsafe index name in DDL allowlist: {idx_name!r}")
        if not _IDENT_RE.match(table_name):
            raise ValueError(f"Unsafe table name in DDL allowlist: {table_name!r}")
        if not _COLS_RE.match(columns):
            raise ValueError(f"Unsafe column expression in DDL allowlist: {columns!r}")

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
    _GIN_INDEXES = [
        ("idx_drug_name_trgm",    "drug_master", "drug_name"),
        ("idx_drug_generic_trgm", "drug_master", "generic_name"),
    ]
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
        for idx_name, table_name, columns in _INDEXES:
            _check(idx_name, table_name, columns)
            try:
                conn.execute(
                    text(
                        f"CREATE INDEX CONCURRENTLY IF NOT EXISTS {idx_name}"
                        f" ON {table_name} ({columns})"
                    )
                )
                logger.debug("Index ensured: %s on %s(%s)", idx_name, table_name, columns)
            except Exception:
                logger.warning(
                    "Could not create index %s on %s — will retry on next startup",
                    idx_name,
                    table_name,
                    exc_info=True,
                )
        for idx_name, table_name, column in _GIN_INDEXES:
            _check(idx_name, table_name, column)
            try:
                conn.execute(
                    text(
                        f"CREATE INDEX CONCURRENTLY IF NOT EXISTS {idx_name}"
                        f" ON {table_name} USING GIN ({column} gin_trgm_ops)"
                    )
                )
                logger.debug("GIN index ensured: %s on %s(%s)", idx_name, table_name, column)
            except Exception:
                logger.warning(
                    "Could not create GIN index %s on %s — will retry on next startup",
                    idx_name,
                    table_name,
                    exc_info=True,
                )
    logger.info("Concurrent index pass complete")



_SEED_LOCK_KEY = 41815  # Stable arbitrary integer for pg_advisory_lock.


def _seed_reference_data() -> None:
    """Seed global reference data on first boot (or after a test DB wipe). Idempotent.

    Runs on every startup via the lifespan handler but skips immediately when
    global drug rows already exist (single COUNT(*) query). The actual seed
    (~700 NLEM 2022 drugs) takes ~2 s on first run; repeat startups are negligible.

    Multi-worker safety: wraps the check-and-seed in a session-level
    pg_advisory_lock so concurrent cold-starts (Lambda / ECS / multiple
    uvicorn workers) cannot all see count=0 and parallel-insert duplicates.
    Subsequent workers block on the lock briefly, then re-check the count
    inside the lock and skip the seed.
    """
    from app.modules.prescription.models import DrugMaster
    from app.core.db import SessionLocal

    with engine.connect() as lock_conn:
        lock_conn.execute(text(f"SELECT pg_advisory_lock({_SEED_LOCK_KEY})"))
        try:
            with SessionLocal() as db:
                count = db.query(DrugMaster).filter(DrugMaster.clinic_id.is_(None)).count()
                if count == 0:
                    logger.info("drug_master is empty — seeding NLEM 2022 reference data …")
                    from scripts.seed_drugs import run as _seed_drugs
                    _seed_drugs()
                    logger.info("NLEM 2022 drug seed complete")
                else:
                    logger.debug("drug_master already has %d global entries — skipping seed", count)
        finally:
            lock_conn.execute(text(f"SELECT pg_advisory_unlock({_SEED_LOCK_KEY})"))


@asynccontextmanager
async def lifespan(app: FastAPI):
    if (
        not settings.AUTH_ENABLED
        and settings.ENVIRONMENT not in AUTH_DISABLED_ALLOWED_ENVS
    ):
        raise RuntimeError(
            f"AUTH_ENABLED must be True in '{settings.ENVIRONMENT}' environment — refusing to start."
        )

    if (
        not settings.S3_ENABLED
        and settings.ENVIRONMENT not in AUTH_DISABLED_ALLOWED_ENVS
    ):
        raise RuntimeError(
            f"S3_ENABLED must be True in '{settings.ENVIRONMENT}' environment — refusing to start."
        )

    if not settings.AUTH_ENABLED:
        logger.warning(
            "AUTH DISABLED — mock Admin user active (env=%s). "
            "All requests will bypass Cognito and use a hard-coded Admin identity.",
            settings.ENVIRONMENT,
        )

    Base.metadata.create_all(bind=engine)
    if test_engine is not None:
        Base.metadata.create_all(bind=test_engine)
        logger.info("Test database tables created")
    _apply_migrations()
    _apply_concurrent_indexes()
    _seed_reference_data()

    # Auto-seed test doctor in local dev (no-auth mode only)
    if not settings.AUTH_ENABLED:
        from app.core.dev_seeds import run_dev_seeds
        run_dev_seeds()
    logger.info("Application startup complete")
    yield
    logger.info("Application shutdown")


_is_dev = settings.ENVIRONMENT in AUTH_DISABLED_ALLOWED_ENVS

app = FastAPI(
    title="Kaagazy EMR API",
    description="Electronic Medical Record System API",
    version="1.0.0",
    docs_url="/docs" if _is_dev else None,
    redoc_url="/redoc" if _is_dev else None,
    openapi_url="/openapi.json" if _is_dev else None,
    lifespan=lifespan,
)

register_exception_handlers(app)

app.add_middleware(RequestLoggingMiddleware)

_default_origins = "http://localhost:3000,https://develop.dv1vri4k1331y.amplifyapp.com,https://kaagazy-suy-1.dv1vri4k1331y.amplifyapp.com"
_origins = os.environ.get("ALLOWED_ORIGINS", _default_origins).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(patients.router, prefix="/api/v1", tags=["patients"])
app.include_router(allergies.router, prefix="/api/v1", tags=["allergies"])
app.include_router(onboarding.router, prefix="/api/v1", tags=["onboarding"])
app.include_router(visits_router, prefix="/api/v1", tags=["visits"])
app.include_router(prescriptions_router, prefix="/api/v1", tags=["prescriptions"])
app.include_router(soap_note_router, prefix="/api/v1", tags=["soap-notes"])
app.include_router(drug_router,      prefix="/api/v1", tags=["drugs"])
app.include_router(doctors.router, prefix="/api/v1", tags=["doctors"])
app.include_router(appointments_router, prefix="/api/v1", tags=["appointments"])


@app.get("/")
async def root():
    return {"message": "Welcome to Kaagazy EMR API"}


