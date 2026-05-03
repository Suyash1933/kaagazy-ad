**🏥 Kaagazy EMR**

Modern, fast, doctor-first Electronic Medical Records

Kaagazy is a mobile-first, cloud-native EMR designed for Indian OPD clinics.
The product is built to enable a 90-second clinical workflow from patient lookup to prescription, while remaining compliant, auditable, and extensible.

This repository contains the Phase-1 MVP (OPD Essentials) implementation covering authentication, onboarding, and core clinic workflows.

**✨ Product Vision**

Kaagazy is built around three core principles:

1. Speed over complexity

Doctors should not fight software. Every workflow is optimized for minimum clicks, minimal typing, and instant access to patient history.

2. Trust & compliance by design

Healthcare data is sensitive. Kaagazy enforces:

- Role-based access

- Audit trails

- Secure exports

- Offline-safe syncing

3. Scalable healthcare rails

Phase-1 focuses on OPD clinics, but the architecture supports:

- Multi-clinic setups

- AI scribe workflows

- Integrations with ABDM, labs, insurers, and pharmacies

**🧭 Phase-1 MVP Scope (OPD Essentials)**

The MVP follows the patient journey:

Auth → Onboarding → Patient Master → Scheduling → Consultation → Billing

**🧱 Architecture Overview**

Frontend :-

- React + TypeScript

- Tailwind CSS

- AWS Amplify (Auth, API, DataStore)

- Mobile & tablet-first layouts (Figma-driven)

Backend :-

- AWS AppSync (GraphQL API Gateway)

- AWS Lambda (Python microservices)

- Amazon Aurora Serverless (PostgreSQL)

- Amazon S3 (documents, audio, exports)

- Auth & Security

- Amazon Cognito User Pools

- Role-based access (Doctor, Receptionist, Admin)

- OAuth (Google enabled, Apple planned)

- Fine-grained AppSync authorization

**🚀 Local Development Setup**

1. Prerequisites

Make sure you have:

- Node.js ≥ 18

- npm or yarn

- AWS CLI configured

- team's AWS account with Cognito access

```bash
node -v
aws configure
```

2. Clone the repository (get URL from your team — do not share publicly)
```bash
git clone <repo-url>
cd kaagazy-emr/kaagazy-frontend
```

3. Install dependencies
```bash
npm install
```

4. Configure Amplify Auth — contact team for Amplify/Cognito credentials

> **Note:** Cognito values must exactly match the User Pool configuration. Google sign-in requires `/oauth2/idpresponse` redirect to be registered.

### How to Run (3 Terminals)

#### Terminal 1 — Start PostgreSQL locally

```bash
cd kaagazy-backend
docker-compose up -d
```

If Docker port 5432 conflicts with a locally installed PostgreSQL, stop it first:

**Windows (run as Administrator):**
```bash
net stop postgresql-x64-17
net stop postgresql-x64-18
```

**macOS:**
```bash
brew services stop postgresql
```

**Linux:**
```bash
sudo systemctl stop postgresql
```

#### Terminal 2 — Start backend

```bash
cd kaagazy-backend
pip install -r requirements.txt  # first time only
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### Terminal 3 — Start frontend

```bash
cd kaagazy-frontend
npm install  # first time only
npm start
```

App runs on:

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- Swagger Docs: http://localhost:8000/docs

### Database Access (Local Development Only)

> **Warning:** These credentials and queries are for the **local Docker dev database only**. Never use these patterns for staging or production.
>
> **HIPAA/DPDPA Notice:** Queries below reference PII/PHI fields (names, contact numbers). Only run these against local dev databases with synthetic test data. Never query staging/production PHI without proper access controls, audit logging, and data masking.

Connect to the database:

```bash
docker exec -it kaagazy_db psql -U kaagazy -d kaagazy_dev
```

**Common queries:**

List all tables:

```bash
docker exec -it kaagazy_db psql -U kaagazy -d kaagazy_dev -c "\dt"
```

View all registered users:

```bash
docker exec -it kaagazy_db psql -U kaagazy -d kaagazy_dev -c "SELECT user_id, email, role, clinic_id FROM users;"
```

View all patients:

```bash
docker exec -it kaagazy_db psql -U kaagazy -d kaagazy_dev -c "SELECT patient_id, first_name, last_name, contact_number, clinic_id FROM patients;"
```

View clinics and onboarding status:

```bash
docker exec -it kaagazy_db psql -U kaagazy -d kaagazy_dev -c "SELECT clinic_id, name, onboarding_status FROM clinics;"
```

> **Note:** Tables are created when the backend starts for the first time. If `\dt` shows no tables, make sure the backend has been started at least once.

**🧪 Testing Philosophy**

Before moving to the next sprint:

- Happy path must work end-to-end

- Auth, onboarding, and protected routes verified

- No silent Cognito or AppSync failures

- Clear error handling surfaced to UI

**Enterprise rule:**

No sprint progresses with broken authentication or partial flows

**🛣️ Active Work**

Sprint-1: Foundation & Authentication

Sprint-2 Patient Master & Search

Sprint-3 Scheduling & Queue

**🤝 Contributing**

We follow:

- Small PRs

- Sprint-scoped commits

- No UI without backend contracts

- No backend without validation

- If you’re contributing, read the Phase-1 MVP Plan first.

📜 License

Private repository.
All rights reserved © Kaagazy technologies pvt ltd.
All rights reserved © SwasthiQ
