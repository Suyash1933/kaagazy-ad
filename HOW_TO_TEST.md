A guide for the QA team to set up and test the application.

## Prerequisites

- _Docker Desktop_ installed and running
- _Node.js_ (v18+) and npm
- _Python_ (3.12+) and pip
- _Google account_ for OAuth testing

---

## Local Setup

### 1. Start the database

```bash
cd kaagazy-backend
docker-compose up -d
```

Verify it's running:

```bash
docker ps
# Should show kaagazy_db container as "Up"
```

> **Note:** Docker uses port 5433 to avoid conflict with any locally installed PostgreSQL.

### 2. Start the backend

```bash
cd kaagazy-backend
pip install -r requirements.txt   # first time only
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Verify: open http://localhost:8000 - should return `{"message": "Welcome to Kaagazy EMR API"}`

Health check: http://localhost:8000/api/v1/health

### 3. Start the frontend

```bash
cd kaagazy-frontend
npm install   # first time only
npm start
```

Verify: open http://localhost:3000 - login page should load.

---

## URLs

| Service      | Local                               | Staging |
| ------------ | ----------------------------------- | ------- |
| Frontend     | http://localhost:3000               | https://develop.dv1vri4k1331y.amplifyapp.com |
| Backend API  | http://localhost:8000/api/v1        | https://84t0asi1a3.execute-api.ap-south-1.amazonaws.com/dev/api/v1 |
| Swagger Docs | http://localhost:8000/docs          | N/A (Lambda) |
| Health Check | http://localhost:8000/api/v1/health | https://84t0asi1a3.execute-api.ap-south-1.amazonaws.com/dev/api/v1/health |

---

### Google OAuth (Local & Staging)

Use any Google account. The app will create a new user on first login.

### Cognito User Pool

- **Pool ID:** `ap-south-1_SFPwNJ7W5`
- **Region:** ap-south-1 (Mumbai)
- **AWS Console:** Search "Cognito" > User pools > click the pool > Users tab

---

## Testing Workflow

### First-time user (Sign up)

1. Go to http://localhost:3000/login
2. Click Google icon > sign in with Google
3. Select a role (Doctor / Receptionist / Admin)
4. Fill clinic details (name, location) > submit
5. Submit documents (auto-fills in dev mode since S3 is disabled)
6. Click "Verify & Continue" on email verification page
7. Should land on dashboard with sidebar navigation

### Returning user (Login)

1. Go to http://localhost:3000/login
2. Click Google icon > sign in with same Google account
3. Should skip onboarding and go directly to dashboard

### Key pages to verify

| Page      | URL          | What to check                     |
| --------- | ------------ | --------------------------------- |
| Login     | `/login`     | Google button works, form renders |
| Dashboard | `/dashboard` | Sidebar visible, sign out works   |
| Patients  | `/patients`  | List loads, add patient works     |

---

## Database Verification

Connect to the database:

```bash
docker exec -it kaagazy_db psql -U kaagazy -d kaagazy_dev
```

Useful queries:

```sql
-- All users
SELECT user_id, email, role, clinic_id FROM users;

-- All patients
SELECT patient_id, first_name, last_name, contact_number, clinic_id FROM patients;

-- All clinics
SELECT clinic_id, name, onboarding_status FROM clinics;

-- All visits
SELECT visit_id, patient_id, doctor_id, status, visit_date FROM visits;

-- List all tables
\dt

-- Exit
\q
```

One-liner from terminal (no need to enter psql):

```bash
docker exec -it kaagazy_db psql -U kaagazy -d kaagazy_dev -c "SELECT email, role FROM users;"
```
