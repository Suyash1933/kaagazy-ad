# Hybrid Clinic Testing Guide

This document explains how to test with two isolated clinic types:
- **Cloud Clinic** — data goes to the main database
- **Hybrid Clinic** — data goes to a separate test database (isolated)

---

## Architecture

```
Frontend (Amplify)
  │
  ├── X-Clinic-Type: cloud  →  Lambda  →  Main DB
  │
  └── X-Clinic-Type: hybrid →  Lambda  →  Test DB
```

The backend routes requests to the correct database based on the `X-Clinic-Type` header.

---

## Setup

### 1. Create the test database

> **Important**: For HIPAA/DPDPA compliance, the test database should ideally be on a **separate RDS instance** from staging/production. If using the same instance for development purposes, ensure no PHI is present in the test database and that test credentials are different from staging/production credentials.

Create a separate database for test isolation. Refer to your team's infrastructure documentation or Secrets Manager for connection details.

```sql
-- Connect to your RDS instance (get credentials from Secrets Manager)
CREATE DATABASE <test_db_name> OWNER <db_user>;
```

### 2. Set Lambda environment variable

Add to Lambda environment variables (via AWS Console or IaC):

```
TEST_DATABASE_URL = postgresql://<user>:<password>@<rds-host>:5432/<test_db_name>
```

> **Note**: Store credentials in AWS Secrets Manager, not in source control.

### 3. Seed test data

```bash
cd kaagazy-backend

# Seed cloud clinic (main DB)
python scripts/seed_test_clinics.py --type cloud

# Seed hybrid clinic (test DB)
python scripts/seed_test_clinics.py --type hybrid

# Seed both
python scripts/seed_test_clinics.py --type both
```

### 4. Reset test data between runs

```bash
python scripts/reset_test_data.py --test-only
```

This deletes all test clinic data from the test database without affecting real user data.

---

## How to test

### Cloud Clinic (default)
Normal requests — no special header needed:

```bash
curl https://<api-gateway-url>/api/v1/patients \
  -H "Authorization: Bearer <token>"
```

### Hybrid Clinic
Add the `X-Clinic-Type: hybrid` header:

```bash
curl https://<api-gateway-url>/api/v1/patients \
  -H "Authorization: Bearer <token>" \
  -H "X-Clinic-Type: hybrid"
```

### Frontend integration
To test hybrid mode from the frontend, the API client can send the header:

```typescript
headers["X-Clinic-Type"] = "hybrid";
```

---

## Local development

Add to your `.env` (use local Docker credentials, never staging/production):

```
TEST_DATABASE_URL=postgresql://<user>:<password>@localhost:5432/<test_db_name>
```

Create the local test database:

```bash
docker exec -it kaagazy_db psql -U <user> -d postgres -c "CREATE DATABASE <test_db_name>;"
```

Then seed and test as above.

---

## Security Considerations

- Test databases must **never contain PHI** (Protected Health Information)
- Use separate credentials for test environments
- Store all database credentials in **AWS Secrets Manager**
- Do not commit connection strings, hostnames, or passwords to source control
- After testing, clean up test data using the reset script

## Datetime Requirements

- All timestamps must use **UTC** (`datetime.now(timezone.utc)`)
- Test fixtures and seed data must use UTC timestamps
- Never use local time — timezone bugs are a common source of clinical data errors

## Architecture Notes

- Database routing uses the **Repository Pattern** — all DB access goes through service → repository layers
- The `get_routed_db` dependency acts as a **Factory** that selects the correct database connection based on the `X-Clinic-Type` header
- The `X-Clinic-Type` header is validated server-side to only accept `cloud` or `hybrid` — unknown values default to `cloud`
- All hybrid database access is logged with user_id, email, clinic_id, path, and method for audit compliance
