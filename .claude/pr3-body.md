## Summary

**Why this PR exists:** Before this PR, a new clinic Admin could sign up but had no structured path to get the clinic operational — no role selection, no clinic registration, no document upload, and no patient record system. This PR adds everything needed for a user to go from a blank Cognito account to a fully onboarded, operational clinic in the system.

**What it delivers:**
- A guarded, step-ordered **onboarding flow** (role → profile → clinic details → document upload → email verification → completed). Steps cannot be skipped or repeated out of order.
- A complete **patient CRUD API** with 9 normalised tables, Pydantic v2 validation, and PII masking for Aadhar.
- Production-quality infrastructure: structured JSON logging, a DB-backed audit trail, a repository pattern, domain-layer exceptions, and an S3 direct-upload service.

**Two environment flags that control AWS dependency in dev:**

| Flag | Default | Effect when `false` |
|------|---------|---------------------|
| `AUTH_ENABLED` | `false` | Cognito JWT verification is skipped; a deterministic mock UUID is used as caller identity. The full backend runs without any AWS credentials. **Set to `true` in staging and production — leaving it `false` disables all authentication.** |
| `S3_ENABLED` | `false` | Presigned URL generation is skipped; dummy placeholder URLs are written to the DB instead. The full onboarding flow can be exercised without an S3 bucket. **Set to `true` in staging and production.** |

**Test suite:** 194 passing, 0 failures, 86% backend coverage.

---

## Related Ticket / Context

**Jira / Linear / GitHub Issue:** —

**Sprint:** Sprint 1

**Module or Service:** `kaagazy-backend` — onboarding, patient, user, clinic, core

---

## Type of Change

- [x] Feature
- [x] Bug fix
- [x] Refactor
- [ ] Performance improvement
- [x] Security fix
- [ ] Infra / DevOps
- [ ] Documentation

---

## What Changed

### New backend modules

| Path | Description |
|------|-------------|
| `app/modules/clinic/` | `Clinic` model and `ClinicRepository`; schemas including `PresignedUrlEntry`, `DocumentPresignedUrlSet`, `DocumentConfirmRequest`; `ClinicService` |
| `app/modules/user/` | `User` model and `UserRepository`; `OnboardingStatus` / `UserRole` enums; `UserService` |
| `app/modules/patient/` | 9-table normalised patient model, full CRUD service, Pydantic v2 schemas with phone and Aadhar validators |
| `app/modules/visit/` | Visit schemas stub — no DB layer yet |

### Core infrastructure

| Path | Description |
|------|-------------|
| `app/core/config.py` | `AUTH_ENABLED` (bypasses Cognito in dev); `S3_ENABLED`, `S3_BUCKET_NAME`, `S3_REGION` (skips S3 in dev) |
| `app/core/auth.py` | Cognito JWKS verification with a `threading.Lock`-protected cache; mock UUID fallback when `AUTH_ENABLED=false`; `admin_get_user` best-effort fallback for Google-federated users whose id token carries no `email` claim |
| `app/core/storage.py` | **New** — `StorageService` singleton: `generate_presigned_urls()` (live), `build_dummy_urls()` (when `S3_ENABLED=false`), `build_permanent_url()` |
| `app/core/domain_errors.py` | **New** — `DomainError`, `NotFoundError` (404), `ConflictError` (409). Service layer raises these; a global FastAPI handler converts them to HTTP — FastAPI never leaks into business logic |
| `app/core/exceptions.py` | Global exception handlers: `domain_error_handler`, `validation_exception_handler`, `http_exception_handler`, `generic_exception_handler` |
| `app/core/responses.py` | `BaseAPIResponse[T]` — standard envelope (`success`, `data`, `error`, `timestamp`) applied on every endpoint |
| `app/core/validators.py` | Phone validated + E.164-formatted via `phonenumbers` lib (India default); Aadhar validated as 12-digit numeric then masked to `XXXXXXXX{last4}` — raw number never stored or logged |
| `app/core/constants.py` | **New** — shared string constants (document field names, etc.) |
| `app/core/utils.py` | **New** — shared utility helpers |
| `app/api/dependencies.py` | Renamed from `deps.py`; centralised FastAPI dependency injection |
| `app/main.py` | `_apply_migrations()` — idempotent `ALTER TABLE` / `DROP TYPE` for enum → VARCHAR transition |
| `docker-compose.yml` | Local dev stack: PostgreSQL + backend service |
| `.env.example` | Updated with `AUTH_ENABLED`, `S3_ENABLED`, `S3_BUCKET_NAME`, `S3_REGION`, `AWS_COGNITO_*` |
| `.flake8` | Linting configuration |

### Audit logging — `app/core/audit.py` (new)

A DB-backed `audit_logs` table records sensitive actions:

| Column | Type | Description |
|--------|------|-------------|
| `id` | UUID | Primary key |
| `user_id` | UUID | Who performed the action |
| `action` | String | Action name e.g. `user_created`, `role_assigned` |
| `resource_type` | String | e.g. `user`, `clinic` |
| `resource_id` | String | ID of the affected resource |
| `detail` | Text | Optional free-text context |
| `created_at` | Timestamp (UTC) | When the action occurred |

`write_audit_log()` uses an **independent SQLAlchemy session** — a failure writing the audit log is caught and logged at ERROR level but never propagates to or rolls back the caller's request transaction.

Currently audited events: `user_created` (on first sign-in).

### Structured JSON logging — `app/core/logging_config.py` + `app/core/logging_context.py` (new)

Every log line emitted by the backend is a structured JSON object. Fields:

| Field | Source |
|-------|--------|
| `timestamp` | ISO 8601 |
| `level` | INFO / WARNING / ERROR |
| `logger` | Module name |
| `message` | Log message |
| `request_id` | Injected per-request via `ContextVar` |
| `user_id` | Injected per-request via `ContextVar` |

A `ContextFilter` on the root logger pulls `request_id` and `user_id` from context-local storage so every log line is automatically correlated to the user and request that produced it — no manual passing required. Noisy third-party loggers (`uvicorn.access`, `sqlalchemy.engine`) are suppressed to WARNING.

### Repository pattern

Raw `db.query(...)` calls removed from service methods and centralised in dedicated repository classes:

| File | Methods |
|------|---------|
| `app/modules/user/repository.py` | `get_by_id`, `save`, `update` |
| `app/modules/clinic/repository.py` | `get_by_id`, `get_by_user_id`, `save`, `update` |

### Schema changes — `app/modules/user/schemas.py`

- `UserCreate` — removed `user_id` from the request body; it is always server-generated
- `UserUpdate` split into two schemas:
  - `UserProfileUpdate` — safe fields any authenticated user can change: `email`, `first_name`, `last_name`, `phone`
  - `UserAdminUpdate` — privileged fields requiring Admin role: `role`, `clinic_id`, `is_active`
- `SetRoleRequest` moved from the endpoint file into `user/schemas.py`

### Onboarding endpoints — `app/api/v1/endpoints/onboarding.py`

Each endpoint checks that the previous step is complete before allowing the action. The state machine lives on the `Clinic.onboarding_status` column.

| Method | Path | Guard | Result |
|--------|------|-------|--------|
| `POST` | `/auth/role` | None (first step) | Sets `user.role`; blocks Admin re-assignment once clinic is linked |
| `POST` | `/onboarding/profile` | Role must be set | Saves `first_name`, `last_name`, `phone`; idempotent-guarded |
| `GET` | `/onboarding/status` | Authenticated | Returns `onboarding_status` + `clinic_id` |
| `POST` | `/onboarding/clinic` | Profile must be complete | Creates clinic, links to user, status → `documents_pending`; 409 if already exists |
| `PATCH` | `/onboarding/clinic` | Clinic must exist | Updates clinic fields; early return if body is empty |
| `GET` | `/onboarding/documents/presigned-urls` | Status must be `documents_pending` | Returns 4 presigned PUT URLs or `upload_url: null` when `S3_ENABLED=false` |
| `POST` | `/onboarding/documents` | Status must be `documents_pending` | Saves S3 keys / dummy URLs; status → `email_verification_pending` |
| `POST` | `/onboarding/verify-email` | Status must be `email_verification_pending` | Status → `completed` |

### Patient endpoints — `app/api/v1/endpoints/patients.py`

Full CRUD over 9 normalised tables. All responses wrapped in `BaseAPIResponse[T]`.

| Table | Relationship | Key fields |
|-------|-------------|------------|
| `Patient` | Root | name, DOB, gender, Aadhar (masked) |
| `PatientContact` | 1:1 | phone (E.164), email |
| `PatientAddress` | 1:1 | street, city, state, pincode |
| `EmergencyContact` | 1:many | name, relationship, phone |
| `Allergy` | 1:many | allergen, severity, reaction |
| `Insurance` | 1:1 | provider, policy number, validity |
| `MedicalProfile` | 1:1 | blood group, chronic conditions, medications |
| `PatientPreferences` | 1:1 | preferred language, communication channel |
| `PatientMedia` | 1:1 | profile photo URL, document URLs |

### Bug fixes

| Area | Fix |
|------|-----|
| Clinic creation | `clinic/services.py`: spread `clinic_in.model_dump()` into the `Clinic()` constructor — previously only `name/location/company_size/website` were forwarded, silently dropping `phone`, `email`, `address`, `license_number` |
| SQLAlchemy enum crash | `user/models.py`, `clinic/models.py`: switched from native PostgreSQL enum types to `native_enum=False` + `values_callable` — fixes `LookupError` on rows written before enum values existed |
| Migration idempotency | `main.py`: rewrote `_apply_migrations` — add columns (IF NOT EXISTS) → cast to VARCHAR → reset DEFAULT → DROP TYPE IF EXISTS. Fully idempotent, no AUTOCOMMIT required |
| Pydantic v2 deprecation | `user/services.py`: replaced `.dict()` with `.model_dump()` |
| `auth/me` flicker loop | Fixed 500 errors on the role-check endpoint that were causing repeated frontend refetches |
| Redundant DB query | `resolve_onboarding_status` now reads `user.clinic_id` directly instead of issuing a redundant user re-fetch through `get_clinic_by_user` |
| Google email not stored | Federated id tokens carry no `email` claim without Cognito attribute mapping; added `_fetch_email_from_cognito` fallback via `admin_get_user` + backfill on `get_or_create_user` |
| Deleted `.env` committed | `.env` removed from tracking; `.env.example` updated as the canonical reference |

---

## How to Test

**Prerequisites:** Python 3.11+, PostgreSQL running locally. Copy `kaagazy-backend/.env.example` → `.env` (keep `AUTH_ENABLED=false`, `S3_ENABLED=false`).

### Run all tests (no AWS required)

```bash
cd kaagazy-backend
pip install -r requirements.txt
pytest --cov=app -q
# Expected: 194 passed, 0 failed, 86% coverage
```

### Manual — full onboarding flow (no AWS)

Start backend: `uvicorn app.main:app --reload`

Any Bearer token is accepted when `AUTH_ENABLED=false`.

```
1. POST /auth/role                   { "role": "Admin" }
2. POST /onboarding/profile          { "first_name": "Test", "last_name": "Clinic", "role": "Admin" }
3. POST /onboarding/clinic           { "name": "Test Clinic", "address": "...", "license_number": "..." }
4. GET  /onboarding/documents/presigned-urls   → upload_url: null for all 4 (S3 disabled)
5. POST /onboarding/documents        { "uploaded_keys": ["registration", "tax", "owner_id", "clinic_photo"] }
6. POST /onboarding/verify-email
7. GET  /onboarding/status           → { "onboarding_status": "completed" }
```

**Step guard test:** Repeat step 1 after clinic is linked → expect **403**.

### Manual — patient CRUD

```
POST   /patients         Full payload; Aadhar as "123456789012"
GET    /patients/{id}    Verify Aadhar returned as "XXXXXXXX9012"
PATCH  /patients/{id}    Partial update (any subset of fields)
DELETE /patients/{id}
```

### Manual — live AWS paths (`AUTH_ENABLED=true`, `S3_ENABLED=true`)

- Use a real Cognito id token as Bearer
- Step 4 returns real S3 PUT URLs (15-min expiry)
- Upload a file from the browser directly to the URL (PUT, no proxy through backend)
- Step 5 with the real object keys

### Roles to cover

| Role | Expected access |
|------|----------------|
| `Admin` | Full 8-step onboarding flow + clinic creation |
| `Doctor` | Profile step only — clinic creation returns 403 |
| `Receptionist` | Profile step only — clinic creation returns 403 |

---

## Screenshots / Videos

N/A — backend-only changes; no UI visual regressions.

---

## Data and Security Impact

- [x] Writes PHI — patient records: name, DOB, phone, Aadhar, address, emergency contacts, insurance details, medical history, medications
- [x] Reads PHI — patient GET / list endpoints
- [x] Changes auth or access rules:
  - `UserAdminUpdate` separates Admin-only privileged fields from user-editable `UserProfileUpdate`
  - Admin self-assignment blocked after clinic is linked
  - Step guards enforce onboarding order; later steps cannot be accessed until prior steps complete

**Security notes:**

- **Aadhar masking** — raw 12-digit number is validated then immediately replaced with `XXXXXXXX{last4}`. The raw value never reaches the DB layer or any log output.
- **`AUTH_ENABLED=false` risk** — this flag entirely disables authentication. It must never be set in staging or production. The config default is `false`; production environments must explicitly set `AUTH_ENABLED=true`.
- **`S3_ENABLED=false` risk** — dummy URLs are stored in the DB. Production must set `S3_ENABLED=true` or documents will not actually be stored.
- **Presigned URLs** — expire after 15 minutes. Files go browser → S3 directly; the backend never proxies file data.
- **JWKS cache** — protected by `threading.Lock` to prevent cache-stampede under concurrent requests.
- **Audit log isolation** — `write_audit_log()` opens its own SQLAlchemy session. An audit failure is caught and logged at ERROR level but never rolls back or poisons the calling request's transaction.

---

## Offline and Sync Impact

Not applicable — backend API changes only; no offline/sync layer in scope for this PR.

---

## Backward Compatibility

- [x] No breaking changes — all endpoints and tables are net-new. No existing endpoint signatures or response shapes were modified.

---

## Checklist

- [x] Code compiles and tests pass — 194 passing, 0 failures
- [x] No secrets committed — `.env` removed from git tracking; `.env.example` is the reference
- [x] Linting applied — `.flake8` config present; checked before commit
- [x] Logging added — `user_created` audit log on first sign-in; domain errors logged at WARNING with user/request context; all log lines are structured JSON with `request_id` and `user_id`
- [x] Error handling covered — `DomainError` hierarchy catches 404/409 in the service layer; global handlers for validation errors, HTTP errors, and unhandled exceptions
- [x] `AUTH_ENABLED` and `S3_ENABLED` documented in `.env.example` with safe `false` defaults and inline comments explaining production requirements
- [x] API docs auto-generated at `/docs` via FastAPI OpenAPI (no manual update needed)
