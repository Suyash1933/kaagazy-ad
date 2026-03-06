from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Column, String, create_engine
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.core.db import Base, get_db
from app.api.dependencies import get_current_user, CurrentUser
from app.main import app
from app.modules.clinic.models import Clinic
from app.modules.user.models import User
from app.modules.user.schemas import OnboardingStatus, UserRole


# Stubs removed - using real models from app module imports


# Use the same dev database for tests
# In production, you'd point this to a separate test database
engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

MOCK_USER_ID = UUID("11111111-1111-1111-1111-111111111111")


@pytest.fixture(autouse=True)
def setup_db():
    """Drop + create tables before each test, drop after. Seed stub FK targets."""
    from sqlalchemy import text

    # Drop everything with CASCADE to handle external FK deps
    session = TestingSessionLocal()
    session.execute(text("DROP SCHEMA public CASCADE"))
    session.execute(text("CREATE SCHEMA public"))
    session.commit()
    session.close()

    Base.metadata.create_all(bind=engine)

    # Seed stub rows so FK constraints are satisfied
    session = TestingSessionLocal()
    try:
        # Seed using ORM objects to handle types (UUID, Enums) correctly
        clinic_a = Clinic(
            clinic_id=UUID("22222222-2222-2222-2222-222222222222"),
            name="Test Clinic",
            location="Test Loc",
        )
        clinic_b = Clinic(
            clinic_id=UUID("33333333-3333-3333-3333-333333333333"),
            name="Test Clinic B",
            location="Test Loc",
        )
        user = User(
            user_id=MOCK_USER_ID,
            email="mock@test.com",
            first_name="Mock",
            last_name="User",
            role=UserRole.DOCTOR,
            is_active=True,
        )
        session.add(clinic_a)
        session.add(clinic_b)
        session.add(user)
        session.commit()
    finally:
        session.close()

    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db_session():
    """Provide a transactional database session that rolls back after each test."""
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture
def client(db_session):
    """FastAPI test client with overridden dependencies."""

    def _override_get_db():
        yield db_session

    def _override_get_current_user():
        return CurrentUser(user_id=MOCK_USER_ID, email="mock@test.com")

    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_current_user] = _override_get_current_user

    with TestClient(app) as c:
        yield c

    app.dependency_overrides.clear()


@pytest.fixture
def valid_patient_data():
    """Valid full patient payload for testing (core + all nested)."""
    return {
        "first_name": "Mark",
        "last_name": "Twain",
        "date_of_birth": "1990-01-01",
        "gender": "Male",
        "clinic_id": "22222222-2222-2222-2222-222222222222",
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
    """Minimal patient payload (core fields only, no nested)."""
    return {
        "first_name": "Mark",
        "last_name": "Twain",
        "date_of_birth": "1990-01-01",
        "gender": "Male",
        "clinic_id": "22222222-2222-2222-2222-222222222222",
    }


def _create_patient(client, data=None):
    """Helper: create a patient and return its ID."""
    payload = data or {
        "first_name": "Mark",
        "last_name": "Twain",
        "date_of_birth": "1990-01-01",
        "gender": "Male",
        "clinic_id": "22222222-2222-2222-2222-222222222222",
        "contact_number": "+919999999999",
    }
    resp = client.post("/api/v1/patients", json=payload)
    assert resp.status_code == 201, resp.json()
    return resp.json()["data"]["patient_id"]
