# Hybrid Clinic Testing Guide

This document explains how to test with two isolated clinic types:
- **Cloud Clinic** — data goes to the main staging database
- **Hybrid Clinic** — data goes to a separate test database (isolated from staging)

---

## Architecture

```
Frontend (Amplify)
  │
  ├── X-Clinic-Type: cloud  →  Lambda  →  Main RDS (kaagazy_staging)
  │
  └── X-Clinic-Type: hybrid →  Lambda  →  Test DB  (kaagazy_test)
```

The backend routes requests to the correct database based on the `X-Clinic-Type` header.

---

## Setup

### 1. Create the test database

On the same RDS instance, create a second database:

```sql
-- Connect to RDS via psql or a bastion host
CREATE DATABASE kaagazy_test OWNER kaagazy_admin;
```

### 2. Set Lambda environment variable

Add to Lambda → `kaagazy-api-staging` → Environment variables:

```
TEST_DATABASE_URL = postgresql://kaagazy_admin:<password>@kaagazy-emr.cpemmsuis3t4.ap-south-1.rds.amazonaws.com:5432/kaagazy_test
```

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
python scripts/seed_test_clinics.py --reset
```

This deletes all test clinic data from both databases without affecting real user data.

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
To test hybrid mode from the frontend, the API client can be configured to send the header:

```typescript
// In api.client.ts — add header for hybrid testing
headers["X-Clinic-Type"] = "hybrid";
```

---

## Local development

Add to your `.env`:

```
TEST_DATABASE_URL=postgresql://kaagazy:kaagazy_pw@localhost:5432/kaagazy_test
```

Create the local test database:

```bash
docker exec -it kaagazy_db psql -U kaagazy -d postgres -c "CREATE DATABASE kaagazy_test OWNER kaagazy;"
```

Then seed and test as above.

---

## Test Clinic IDs

| Clinic | Clinic ID | Doctor ID | Database |
|--------|-----------|-----------|----------|
| Cloud  | `cc000000-0000-0000-0000-000000000001` | `cd000000-0000-0000-0000-000000000001` | Main (kaagazy_staging) |
| Hybrid | `hc000000-0000-0000-0000-000000000001` | `hd000000-0000-0000-0000-000000000001` | Test (kaagazy_test) |
