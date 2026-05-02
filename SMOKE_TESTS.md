Run these 5 critical flows after every deploy to verify the system is working end-to-end.

---

## 1. Sign Up with Google

| Step | Action                      | Expected Result                                 |
| ---- | --------------------------- | ----------------------------------------------- |
| 1.1  | Go to `/login`              | Login page loads with Google button             |
| 1.2  | Click Google icon           | Redirects to Google OAuth                       |
| 1.3  | Complete Google sign-in     | Redirects back to app                           |
| 1.4  | Role selection page appears | Select Doctor/Receptionist/Admin                |
| 1.5  | Fill clinic details         | Form submits, moves to documents step           |
| 1.6  | Submit documents            | Moves to email verification step                |
| 1.7  | Click "Verify & Continue"   | Redirects to `/dashboard`                       |
| 1.8  | Check DB                    | `SELECT email, role FROM users;` shows new user |

---

## 2. Login with Existing Account

| Step | Action                               | Expected Result                                       |
| ---- | ------------------------------------ | ----------------------------------------------------- |
| 2.1  | Go to `/login`                       | Login page loads                                      |
| 2.2  | Click Google icon (existing account) | Redirects to Google OAuth                             |
| 2.3  | Complete Google sign-in              | Redirects directly to `/dashboard` (skips onboarding) |
| 2.4  | Dashboard shows sidebar + sign out   | Navigation is functional                              |

---

## 3. Navigate to Patient List

| Step | Action                                      | Expected Result                       |
| ---- | ------------------------------------------- | ------------------------------------- |
| 3.1  | From dashboard, click "Patients" in sidebar | Navigates to `/patients`              |
| 3.2  | Patient list page loads                     | Table/list UI renders without errors  |
| 3.3  | Check browser DevTools Console              | No API errors (network tab shows 200) |

## 4. Create New Patient

1. Go to `/patients` and click "Add Patient" or "+"
2. Fill in: name, DOB, gender, phone number
3. Submit — patient should appear in the list

Verify in DB:

```bash
docker exec -it kaagazy_db psql -U kaagazy -d kaagazy_dev -c "SELECT first_name, last_name, contact_number FROM patients;"
```

## 5. Logout

1. Click "Sign out" (top-right on dashboard)
2. Should redirect to `/login`
3. Try opening `/dashboard` or `/patients` directly — should redirect back to `/login`

## Quick DB Verification Commands (Local Dev Only)

> **HIPAA/DPDPA Notice:** These queries reference PII/PHI fields. Only run against local dev databases with synthetic test data. Never run against staging/production without proper access controls and audit logging.

```bash
# Check users
docker exec -it kaagazy_db psql -U kaagazy -d kaagazy_dev -c "SELECT user_id, email, role, clinic_id FROM users;"

# Check patients
docker exec -it kaagazy_db psql -U kaagazy -d kaagazy_dev -c "SELECT patient_id, first_name, last_name, contact_number FROM patients;"

# Check clinics
docker exec -it kaagazy_db psql -U kaagazy -d kaagazy_dev -c "SELECT clinic_id, name, onboarding_status FROM clinics;"
```

---

## Summary

| #   | Flow                        |
| --- | --------------------------- |
| 1   | Sign up with Google         |
| 2   | Login with existing account |
| 3   | Navigate to patient list    |
| 4   | Create new patient          |
| 5   | Logout                      |

**Tested by:** _______________
**Date (UTC):** _______________
**Environment:** [ ] Local (`http://localhost:3000`) [ ] Staging (see Amplify Console for URL)

> **Datetime Note:** All timestamps in the system use UTC. When verifying test data, ensure timestamps are in UTC format. Test fixtures and seed data must use `datetime.now(timezone.utc)` — never local time.
