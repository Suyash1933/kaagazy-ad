from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Column, String, create_engine
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.core.db import Base, get_db
from app.api.deps import get_current_user
from app.main import app


# Stub tables referenced by Patient FKs (clinics, users)
# These don't have real models yet, so we define minimal stubs for test DB creation.
class _ClinicStub(Base):
    __tablename__ = "clinics"
    __table_args__ = {"extend_existing": True}
    id = Column(PG_UUID(as_uuid=True), primary_key=True)
    name = Column(String(100))


class _UserStub(Base):
    __tablename__ = "users"
    __table_args__ = {"extend_existing": True}
    id = Column(PG_UUID(as_uuid=True), primary_key=True)
    email = Column(String(100))


# Use the same dev database for tests
# In production, you'd point this to a separate test database
engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

MOCK_USER_ID = UUID("11111111-1111-1111-1111-111111111111")


@pytest.fixture(autouse=True)
def setup_db():
    """Create tables before each test, drop after. Seed stub FK targets."""
    Base.metadata.create_all(bind=engine)

    # Seed stub rows so FK constraints are satisfied
    session = TestingSessionLocal()
    try:
        from sqlalchemy import text

        session.execute(
            text(
                "INSERT INTO clinics (id, name) VALUES (:id, :name) ON CONFLICT DO NOTHING"
            ),
            {"id": "22222222-2222-2222-2222-222222222222", "name": "Test Clinic"},
        )
        session.execute(
            text(
                "INSERT INTO clinics (id, name) VALUES (:id, :name) ON CONFLICT DO NOTHING"
            ),
            {"id": "33333333-3333-3333-3333-333333333333", "name": "Test Clinic B"},
        )
        session.execute(
            text(
                "INSERT INTO users (id, email) VALUES (:id, :email) ON CONFLICT DO NOTHING"
            ),
            {"id": str(MOCK_USER_ID), "email": "mock@test.com"},
        )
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
        return MOCK_USER_ID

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
        "contact_number": "+919999999999",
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
        "contact_number": "+919999999999",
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
    return resp.json()["data"]["patient_id"]
