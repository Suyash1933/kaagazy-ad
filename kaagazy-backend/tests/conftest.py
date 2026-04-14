import re

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.core.constants import MOCK_EMAIL, MOCK_USER_ID, TEST_CLINIC_A_ID, TEST_CLINIC_B_ID
from app.core.db import Base, get_db
from app.api.dependencies import get_current_user, CurrentUser
from app.main import app
from app.modules.clinic.models import Clinic
from app.modules.user.models import User
from app.modules.user.schemas import UserRole
# Derive the test database URL by replacing the database name with kaagazy_test.
# All other connection parameters (host, port, credentials) remain identical to the
# main DATABASE_URL so tests run against a local throwaway database.
_TEST_DATABASE_URL = re.sub(r"/[^/]+$", "/kaagazy_test", settings.DATABASE_URL)

# Safety guard: refuse to run if the derived URL doesn't target kaagazy_test.
# A malformed DATABASE_URL (e.g. with query params) could cause the regex to
# fail silently and point DROP SCHEMA CASCADE at the dev/prod database.
assert "kaagazy_test" in _TEST_DATABASE_URL, (
    f"Refusing to run tests against non-test database: {_TEST_DATABASE_URL}. "
    "Check that DATABASE_URL in .env points to a kaagazy_* database."
)

engine = create_engine(_TEST_DATABASE_URL, pool_pre_ping=True)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(autouse=True)
def setup_db():
    """Reset the test schema before each test and tear it down after."""
    from sqlalchemy import text

    session = TestingSessionLocal()
    session.execute(text("DROP SCHEMA public CASCADE"))
    session.execute(text("CREATE SCHEMA public"))
    session.commit()
    session.close()

    Base.metadata.create_all(bind=engine)

    # clinic_patient_counters is a raw DDL table not in Base.metadata — create manually.
    raw_session = TestingSessionLocal()
    from sqlalchemy import text as _text
    raw_session.execute(_text("""
        CREATE TABLE IF NOT EXISTS clinic_patient_counters (
            clinic_id UUID PRIMARY KEY,
            last_no   BIGINT NOT NULL DEFAULT 0
        )
    """))
    raw_session.commit()
    raw_session.close()

    session = TestingSessionLocal()
    try:
        session.add_all([
            Clinic(
                clinic_id=TEST_CLINIC_A_ID,
                name="Test Clinic A",
                location="Test Location",
            ),
            Clinic(
                clinic_id=TEST_CLINIC_B_ID,
                name="Test Clinic B",
                location="Test Location",
            ),
            User(
                user_id=MOCK_USER_ID,
                email=MOCK_EMAIL,
                first_name="Mock",
                last_name="User",
                role=UserRole.DOCTOR,
                is_active=True,
            ),
        ])
        session.commit()
    finally:
        session.close()

    # Patch app.core.db.SessionLocal to use the test DB so write_compliance_log
    # and other internal DB operations use kaagazy_test instead of kaagazy_dev.
    import unittest.mock as _mock
    import app.core.db as _core_db
    _patch = _mock.patch.object(_core_db, "SessionLocal", TestingSessionLocal)
    _patch.start()

    yield

    _patch.stop()
    # Teardown: DROP SCHEMA is handled at the start of each test's setup_db
    # drop_all is skipped to avoid enum type issues with consecutive test runs


@pytest.fixture
def db_session():
    """Provide a database session that rolls back after each test."""
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture
def client(db_session):
    """FastAPI test client with DB and auth dependencies overridden."""

    def _override_get_db():
        yield db_session

    def _override_get_current_user():
        return CurrentUser(user_id=MOCK_USER_ID, email=MOCK_EMAIL, clinic_id=TEST_CLINIC_A_ID)

    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_current_user] = _override_get_current_user

    with TestClient(app) as c:
        yield c

    app.dependency_overrides.clear()


@pytest.fixture
def valid_patient_data():
    """Full patient payload including all nested sub-resources."""
    return {
        "first_name": "Mark",
        "last_name": "Twain",
        "date_of_birth": "1990-01-01",
        "gender": "Male",
        "clinic_id": str(TEST_CLINIC_A_ID),
        "contact": {
            "contact_number": "+919999999999",
            "aadhar_number": "123456789012",
        },
        "address": {
            "address": "123 Main Street",
            "city": "Mumbai",
            "state": "Maharashtra",
            "pincode": "400001",
        },
        "emergency_contacts": [
            {
                "name": "Jane Doe",
                "relationship": "Spouse",
                "contact_number": "+918888888888",
            },
        ],
        "insurance": {
            "provider": "HealthPlus",
            "policy_number": "HP-12345",
            "policy_holder_name": "Mark Twain",
        },
        "medical_profile": {
            "medical_conditions": ["Diabetes", "Hypertension"],
            "current_medications": "Metformin 500mg",
            "medical_history_notes": "Family history of heart disease",
        },
        "preferences": {
            "appointment_confirmations": True,
            "appointment_reminders": True,
            "prescription_ready": True,
            "payment_received": False,
            "payment_reminders": True,
            "system_updates": False,
        },
        "media": {
            "photo_s3_key": "patients/photos/mark-twain.jpg",
        },
    }


@pytest.fixture
def core_only_patient_data():
    """Minimal patient payload (core fields only, no nested sub-resources)."""
    return {
        "first_name": "Mark",
        "last_name": "Twain",
        "date_of_birth": "1990-01-01",
        "gender": "Male",
        "clinic_id": str(TEST_CLINIC_A_ID),
    }


def _create_patient(client, data=None):
    """Helper: POST /api/v1/patients and return the created patient_id."""
    payload = data or {
        "first_name": "Mark",
        "last_name": "Twain",
        "date_of_birth": "1990-01-01",
        "gender": "Male",
        "clinic_id": str(TEST_CLINIC_A_ID),
        "contact_number": "+919999999999",
    }
    resp = client.post("/api/v1/patients", json=payload)
    assert resp.status_code == 201, resp.json()
    return resp.json()["data"]["patient_id"]
