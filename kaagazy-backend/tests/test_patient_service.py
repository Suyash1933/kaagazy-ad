"""Exhaustive unit/integration tests for the Patient CRUD service layer."""

from datetime import date, datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest
from fastapi import HTTPException

from app.modules.patient.models import (
    Allergy,
    EmergencyContact,
    Insurance,
    MedicalProfile,
    Patient,
    PatientAddress,
    PatientContact,
    PatientMedia,
    PatientPreferences,
)
from app.modules.patient.schemas import (
    AllergyCreate,
    AllergySeverity,
    AllergyUpdate,
    EmergencyContactCreate,
    EmergencyContactUpdate,
    Gender,
    InsuranceCreate,
    InsuranceUpdate,
    MedicalProfileCreate,
    MedicalProfileUpdate,
    PatientAddressCreate,
    PatientAddressUpdate,
    PatientContactCreate,
    PatientContactUpdate,
    PatientCreate,
    PatientFullCreate,
    PatientFullUpdate,
    PatientMediaCreate,
    PatientMediaUpdate,
    PatientPatchUpdate,
    PatientPreferencesCreate,
    PatientPreferencesUpdate,
    PatientTableUpdate,
    PatientUpdate,
)
from app.modules.patient.services import (
    patient_service,
    patient_contact_service,
    patient_address_service,
    emergency_contact_service,
    allergy_service,
    insurance_service,
    medical_profile_service,
    patient_preferences_service,
    patient_media_service,
)


MOCK_USER_ID = UUID("11111111-1111-1111-1111-111111111111")
MOCK_CLINIC_ID = UUID("22222222-2222-2222-2222-222222222222")


# ═══════════════════════════════════════════════════════════════════════════════
# FIXTURES
# ═══════════════════════════════════════════════════════════════════════════════


@pytest.fixture
def patient_create_data():
    return PatientCreate(
        clinic_id=MOCK_CLINIC_ID,
        first_name="John",
        last_name="Doe",
        date_of_birth=date(1990, 5, 15),
        gender=Gender.MALE,
        contact_number="+919876543210",
    )


@pytest.fixture
def patient_full_create_data():
    return PatientFullCreate(
        clinic_id=MOCK_CLINIC_ID,
        first_name="Jane",
        last_name="Smith",
        date_of_birth=date(1985, 3, 20),
        gender=Gender.FEMALE,
        contact_number="+919876543210",
        title="Ms",
        blood_group="A+",
        marital_status="Single",
        occupation="Engineer",
        company="Tech Corp",
        contact=PatientContactCreate(
            contact_number="+919876543210",
            aadhar_number="111122223333",
        ),
        address=PatientAddressCreate(
            address="456 Tech Park",
            city="Bangalore",
            state="Karnataka",
            pincode="560001",
        ),
        emergency_contacts=[
            EmergencyContactCreate(
                name="Bob Smith",
                relationship="Father",
                contact_number="+919988776655",
            )
        ],
        allergies=[
            AllergyCreate(
                allergen="Peanuts",
                severity=AllergySeverity.SEVERE,
                reaction="Anaphylaxis",
            )
        ],
        insurance=InsuranceCreate(
            provider="ICICI Lombard",
            policy_number="IL-55555",
            coverage_amount=500000.0,
        ),
        medical_profile=MedicalProfileCreate(
            medical_conditions=["Asthma"],
            current_medications="Inhaler as needed",
        ),
        preferences=PatientPreferencesCreate(
            appointment_confirmations=True,
            system_updates=True,
        ),
        media=PatientMediaCreate(
            photo_s3_key="patients/jane-smith.jpg",
        ),
    )


@pytest.fixture
def created_patient(db_session, patient_create_data):
    """Create and return a basic patient for tests that need an existing patient."""
    patient = patient_service.create_patient(
        db=db_session, patient_in=patient_create_data, created_by=MOCK_USER_ID
    )
    return patient


@pytest.fixture
def created_full_patient(db_session, patient_full_create_data):
    """Create and return a full patient with all sub-records."""
    patient = patient_service.create_patient_full(
        db=db_session, data=patient_full_create_data, created_by=MOCK_USER_ID
    )
    return patient


# ═══════════════════════════════════════════════════════════════════════════════
# 1. PATIENT SERVICE - CORE CRUD
# ═══════════════════════════════════════════════════════════════════════════════


class TestPatientServiceCreate:
    def test_create_patient_success(self, db_session, patient_create_data):
        patient = patient_service.create_patient(
            db=db_session, patient_in=patient_create_data, created_by=MOCK_USER_ID
        )
        assert patient.patient_id is not None
        assert patient.first_name == "John"
        assert patient.last_name == "Doe"
        assert patient.gender == Gender.MALE
        assert patient.is_active is True
        assert patient.created_by == MOCK_USER_ID

    def test_create_patient_with_all_optional_fields(self, db_session):
        data = PatientCreate(
            clinic_id=MOCK_CLINIC_ID,
            first_name="Complete",
            last_name="Patient",
            date_of_birth=date(1975, 12, 25),
            gender=Gender.OTHER,
            contact_number="+919876543210",
            title="Dr",
            blood_group="AB-",
            marital_status="Married",
            occupation="Physician",
            company="City Hospital",
        )
        patient = patient_service.create_patient(
            db=db_session, patient_in=data, created_by=MOCK_USER_ID
        )
        assert patient.title == "Dr"
        assert patient.blood_group == "AB-"
        assert patient.marital_status == "Married"
        assert patient.occupation == "Physician"
        assert patient.company == "City Hospital"

    def test_create_patient_sets_timestamps(self, db_session, patient_create_data):
        before = datetime.now(timezone.utc)
        patient = patient_service.create_patient(
            db=db_session, patient_in=patient_create_data, created_by=MOCK_USER_ID
        )
        after = datetime.now(timezone.utc)
        assert before <= patient.created_at <= after
        assert before <= patient.updated_at <= after

    def test_create_multiple_patients(self, db_session, patient_create_data):
        p1 = patient_service.create_patient(
            db=db_session, patient_in=patient_create_data, created_by=MOCK_USER_ID
        )
        patient_create_data.first_name = "Jane"
        p2 = patient_service.create_patient(
            db=db_session, patient_in=patient_create_data, created_by=MOCK_USER_ID
        )
        assert p1.patient_id != p2.patient_id
        assert p1.first_name == "John"
        assert p2.first_name == "Jane"


class TestPatientServiceGet:
    def test_get_patient_success(self, db_session, created_patient):
        fetched = patient_service.get_patient(
            db=db_session, patient_id=created_patient.patient_id
        )
        assert fetched.patient_id == created_patient.patient_id
        assert fetched.first_name == created_patient.first_name

    def test_get_patient_not_found(self, db_session):
        with pytest.raises(HTTPException) as exc:
            patient_service.get_patient(db=db_session, patient_id=uuid4())
        assert exc.value.status_code == 404
        assert "Patient not found" in exc.value.detail


class TestPatientServiceGetPatients:
    def test_get_patients_empty(self, db_session):
        patients = patient_service.get_patients(db=db_session)
        assert patients == []

    def test_get_patients_returns_active_only(self, db_session, patient_create_data):
        p1 = patient_service.create_patient(
            db=db_session, patient_in=patient_create_data, created_by=MOCK_USER_ID
        )
        patient_create_data.first_name = "Inactive"
        p2 = patient_service.create_patient(
            db=db_session, patient_in=patient_create_data, created_by=MOCK_USER_ID
        )
        patient_service.delete_patient(db=db_session, patient_id=p2.patient_id)

        patients = patient_service.get_patients(db=db_session)
        assert len(patients) == 1
        assert patients[0].patient_id == p1.patient_id

    def test_get_patients_pagination(self, db_session, patient_create_data):
        for i in range(5):
            patient_create_data.first_name = f"Patient{i}"
            patient_service.create_patient(
                db=db_session, patient_in=patient_create_data, created_by=MOCK_USER_ID
            )

        page1 = patient_service.get_patients(db=db_session, skip=0, limit=2)
        page2 = patient_service.get_patients(db=db_session, skip=2, limit=2)
        page3 = patient_service.get_patients(db=db_session, skip=4, limit=2)

        assert len(page1) == 2
        assert len(page2) == 2
        assert len(page3) == 1

    def test_get_patients_filter_by_clinic(self, db_session, patient_create_data):
        clinic_b = UUID("33333333-3333-3333-3333-333333333333")
        patient_service.create_patient(
            db=db_session, patient_in=patient_create_data, created_by=MOCK_USER_ID
        )
        patient_create_data.clinic_id = clinic_b
        patient_create_data.first_name = "Other"
        patient_service.create_patient(
            db=db_session, patient_in=patient_create_data, created_by=MOCK_USER_ID
        )

        result = patient_service.get_patients(db=db_session, clinic_id=MOCK_CLINIC_ID)
        assert len(result) == 1
        assert result[0].first_name == "John"


class TestPatientServiceUpdate:
    def test_update_patient_single_field(self, db_session, created_patient):
        update_data = PatientUpdate(first_name="Updated")
        updated = patient_service.update_patient(
            db=db_session, patient_id=created_patient.patient_id, patient_in=update_data
        )
        assert updated.first_name == "Updated"
        assert updated.last_name == "Doe"  # unchanged

    def test_update_patient_multiple_fields(self, db_session, created_patient):
        update_data = PatientUpdate(
            first_name="New",
            last_name="Name",
            blood_group="O+",
            occupation="Manager",
        )
        updated = patient_service.update_patient(
            db=db_session, patient_id=created_patient.patient_id, patient_in=update_data
        )
        assert updated.first_name == "New"
        assert updated.last_name == "Name"
        assert updated.blood_group == "O+"
        assert updated.occupation == "Manager"

    def test_update_patient_not_found(self, db_session):
        with pytest.raises(HTTPException) as exc:
            patient_service.update_patient(
                db=db_session,
                patient_id=uuid4(),
                patient_in=PatientUpdate(first_name="X"),
            )
        assert exc.value.status_code == 404

    def test_update_patient_empty_update(self, db_session, created_patient):
        original_name = created_patient.first_name
        updated = patient_service.update_patient(
            db=db_session,
            patient_id=created_patient.patient_id,
            patient_in=PatientUpdate(),
        )
        assert updated.first_name == original_name

    def test_update_patient_change_gender(self, db_session, created_patient):
        update_data = PatientUpdate(gender=Gender.OTHER)
        updated = patient_service.update_patient(
            db=db_session, patient_id=created_patient.patient_id, patient_in=update_data
        )
        assert updated.gender == Gender.OTHER


class TestPatientServiceDelete:
    def test_delete_patient_soft_delete(self, db_session, created_patient):
        deleted = patient_service.delete_patient(
            db=db_session, patient_id=created_patient.patient_id
        )
        assert deleted.is_active is False

        # Verify in DB
        db_patient = db_session.get(Patient, created_patient.patient_id)
        assert db_patient is not None
        assert db_patient.is_active is False

    def test_delete_patient_not_found(self, db_session):
        with pytest.raises(HTTPException) as exc:
            patient_service.delete_patient(db=db_session, patient_id=uuid4())
        assert exc.value.status_code == 404

    def test_delete_patient_still_fetchable(self, db_session, created_patient):
        patient_service.delete_patient(
            db=db_session, patient_id=created_patient.patient_id
        )
        fetched = patient_service.get_patient(
            db=db_session, patient_id=created_patient.patient_id
        )
        assert fetched.is_active is False


# ═══════════════════════════════════════════════════════════════════════════════
# 2. PATIENT FULL SERVICE (FLAT API)
# ═══════════════════════════════════════════════════════════════════════════════


class TestPatientFullCreate:
    def test_create_full_patient_all_nested(self, db_session, patient_full_create_data):
        patient = patient_service.create_patient_full(
            db=db_session, data=patient_full_create_data, created_by=MOCK_USER_ID
        )
        assert patient.first_name == "Jane"
        assert patient.contact is not None
        assert patient.contact.contact_number == "+919876543210"
        assert patient.address is not None
        assert patient.address.city == "Bangalore"
        assert len(patient.emergency_contacts) == 1
        assert len(patient.allergies) == 1
        assert patient.allergies[0].allergen == "Peanuts"
        assert patient.insurance is not None
        assert patient.insurance.provider == "ICICI Lombard"
        assert patient.medical_profile is not None
        assert patient.preferences is not None
        assert patient.media is not None

    def test_create_full_patient_core_only(self, db_session):
        data = PatientFullCreate(
            clinic_id=MOCK_CLINIC_ID,
            first_name="Core",
            last_name="Only",
            date_of_birth=date(2000, 1, 1),
            gender=Gender.MALE,
            contact_number="+919876543210",
        )
        patient = patient_service.create_patient_full(
            db=db_session, data=data, created_by=MOCK_USER_ID
        )
        assert patient.contact is None
        assert patient.address is None
        assert patient.emergency_contacts == []
        assert patient.allergies == []
        # Insurance requires provider/policy_number, so not auto-created
        assert patient.insurance is None
        # These tables have all-optional fields, so always initialized
        assert patient.medical_profile is not None
        assert patient.preferences is not None
        assert patient.media is not None

    def test_create_full_patient_with_multiple_emergency_contacts(self, db_session):
        data = PatientFullCreate(
            clinic_id=MOCK_CLINIC_ID,
            first_name="Multi",
            last_name="Emergency",
            date_of_birth=date(1995, 6, 15),
            gender=Gender.FEMALE,
            contact_number="+919876543210",
            emergency_contacts=[
                EmergencyContactCreate(
                    name="Contact1",
                    relationship="Friend",
                    contact_number="+919876543211",
                ),
                EmergencyContactCreate(
                    name="Contact2",
                    relationship="Sibling",
                    contact_number="+919876543212",
                ),
                EmergencyContactCreate(
                    name="Contact3",
                    relationship="Spouse",
                    contact_number="+919876543213",
                ),
            ],
        )
        patient = patient_service.create_patient_full(
            db=db_session, data=data, created_by=MOCK_USER_ID
        )
        assert len(patient.emergency_contacts) == 3


class TestPatientFullGet:
    def test_get_patient_full_with_nested(self, db_session, patient_full_create_data):
        created = patient_service.create_patient_full(
            db=db_session, data=patient_full_create_data, created_by=MOCK_USER_ID
        )
        fetched = patient_service.get_patient_full(
            db=db_session, patient_id=created.patient_id
        )
        assert fetched.contact is not None
        assert fetched.address is not None
        assert fetched.insurance is not None

    def test_get_patient_full_not_found(self, db_session):
        with pytest.raises(HTTPException) as exc:
            patient_service.get_patient_full(db=db_session, patient_id=uuid4())
        assert exc.value.status_code == 404


class TestPatientFullUpdate:
    def test_update_full_patient_core_fields(
        self, db_session, patient_full_create_data
    ):
        created = patient_service.create_patient_full(
            db=db_session, data=patient_full_create_data, created_by=MOCK_USER_ID
        )
        update = PatientFullUpdate(first_name="Updated", occupation="CEO")
        updated = patient_service.update_patient_full(
            db=db_session, patient_id=created.patient_id, data=update
        )
        assert updated.first_name == "Updated"
        assert updated.occupation == "CEO"

    def test_update_full_patient_nested_contact(self, db_session, created_patient):
        update = PatientFullUpdate(
            contact=PatientContactCreate(
                contact_number="+911234567890",
                aadhar_number="999988887777",
            )
        )
        updated = patient_service.update_patient_full(
            db=db_session, patient_id=created_patient.patient_id, data=update
        )
        assert updated.contact is not None
        assert updated.contact.contact_number == "+911234567890"

    def test_update_full_patient_upsert_contact(
        self, db_session, patient_full_create_data
    ):
        created = patient_service.create_patient_full(
            db=db_session, data=patient_full_create_data, created_by=MOCK_USER_ID
        )
        original_contact_id = created.contact.contact_id

        update = PatientFullUpdate(
            contact=PatientContactCreate(
                contact_number="+919999999999",
                aadhar_number="111122223333",
                email="new@email.com",
            )
        )
        updated = patient_service.update_patient_full(
            db=db_session, patient_id=created.patient_id, data=update
        )
        # Should update existing, not create new
        assert updated.contact.contact_id == original_contact_id
        assert updated.contact.email == "new@email.com"

    def test_update_full_patient_replace_emergency_contacts(
        self, db_session, patient_full_create_data
    ):
        created = patient_service.create_patient_full(
            db=db_session, data=patient_full_create_data, created_by=MOCK_USER_ID
        )
        assert len(created.emergency_contacts) == 1

        update = PatientFullUpdate(
            emergency_contacts=[
                EmergencyContactCreate(
                    name="New1", relationship="Friend", contact_number="+919876543211"
                ),
                EmergencyContactCreate(
                    name="New2", relationship="Sibling", contact_number="+919876543212"
                ),
            ]
        )
        updated = patient_service.update_patient_full(
            db=db_session, patient_id=created.patient_id, data=update
        )
        assert len(updated.emergency_contacts) == 2
        names = {ec.name for ec in updated.emergency_contacts}
        assert names == {"New1", "New2"}

    def test_update_full_patient_clear_emergency_contacts(
        self, db_session, patient_full_create_data
    ):
        created = patient_service.create_patient_full(
            db=db_session, data=patient_full_create_data, created_by=MOCK_USER_ID
        )
        update = PatientFullUpdate(emergency_contacts=[])
        updated = patient_service.update_patient_full(
            db=db_session, patient_id=created.patient_id, data=update
        )
        assert updated.emergency_contacts == []


# ═══════════════════════════════════════════════════════════════════════════════
# 3. PATIENT CONTACT SERVICE
# ═══════════════════════════════════════════════════════════════════════════════


class TestPatientContactService:
    def test_upsert_creates_new_contact(self, db_session, created_patient):
        data = PatientContactCreate(
            contact_number="+919876543210",
            aadhar_number="123456789012",
        )
        contact = patient_contact_service.upsert(
            db=db_session, patient_id=created_patient.patient_id, data=data
        )
        assert contact.patient_id == created_patient.patient_id
        assert contact.aadhar_number == "XXXXXXXX9012"  # masked at validator

    def test_upsert_updates_existing_contact(self, db_session, created_patient):
        data = PatientContactCreate(
            contact_number="+919876543210",
            aadhar_number="123456789012",
        )
        contact1 = patient_contact_service.upsert(
            db=db_session, patient_id=created_patient.patient_id, data=data
        )

        data2 = PatientContactCreate(
            contact_number="+919876543211",
            aadhar_number="999999999999",
            email="test@test.com",
        )
        contact2 = patient_contact_service.upsert(
            db=db_session, patient_id=created_patient.patient_id, data=data2
        )

        assert contact1.contact_id == contact2.contact_id
        assert contact2.email == "test@test.com"

    def test_get_contact_success(self, db_session, created_patient):
        data = PatientContactCreate(
            contact_number="+919876543210",
            aadhar_number="123456789012",
        )
        patient_contact_service.upsert(
            db=db_session, patient_id=created_patient.patient_id, data=data
        )
        contact = patient_contact_service.get(
            db=db_session, patient_id=created_patient.patient_id
        )
        assert contact.aadhar_number == "XXXXXXXX9012"  # masked at validator

    def test_get_contact_not_found(self, db_session, created_patient):
        with pytest.raises(HTTPException) as exc:
            patient_contact_service.get(
                db=db_session, patient_id=created_patient.patient_id
            )
        assert exc.value.status_code == 404


# ═══════════════════════════════════════════════════════════════════════════════
# 4. PATIENT ADDRESS SERVICE
# ═══════════════════════════════════════════════════════════════════════════════


class TestPatientAddressService:
    def test_upsert_creates_new_address(self, db_session, created_patient):
        data = PatientAddressCreate(
            address="123 Main St",
            city="Mumbai",
            state="Maharashtra",
            pincode="400001",
        )
        address = patient_address_service.upsert(
            db=db_session, patient_id=created_patient.patient_id, data=data
        )
        assert address.city == "Mumbai"

    def test_upsert_updates_existing_address(self, db_session, created_patient):
        data1 = PatientAddressCreate(
            address="Old Address",
            city="Mumbai",
            state="Maharashtra",
            pincode="400001",
        )
        patient_address_service.upsert(
            db=db_session, patient_id=created_patient.patient_id, data=data1
        )

        data2 = PatientAddressCreate(
            address="New Address",
            city="Delhi",
            state="Delhi",
            pincode="110001",
        )
        address = patient_address_service.upsert(
            db=db_session, patient_id=created_patient.patient_id, data=data2
        )
        assert address.address == "New Address"
        assert address.city == "Delhi"


# ═══════════════════════════════════════════════════════════════════════════════
# 5. EMERGENCY CONTACT SERVICE
# ═══════════════════════════════════════════════════════════════════════════════


class TestEmergencyContactService:
    def test_create_emergency_contact(self, db_session, created_patient):
        data = EmergencyContactCreate(
            name="Emergency Person",
            relationship="Sibling",
            contact_number="+919999999999",
        )
        ec = emergency_contact_service.create(
            db=db_session, patient_id=created_patient.patient_id, data=data
        )
        assert ec.name == "Emergency Person"
        assert ec.relationship_ == "Sibling"

    def test_list_emergency_contacts(self, db_session, created_patient):
        for i in range(3):
            data = EmergencyContactCreate(
                name=f"Contact{i}",
                relationship="Friend",
                contact_number=f"+91999999999{i}",
            )
            emergency_contact_service.create(
                db=db_session, patient_id=created_patient.patient_id, data=data
            )

        contacts = emergency_contact_service.list(
            db=db_session, patient_id=created_patient.patient_id
        )
        assert len(contacts) == 3

    def test_delete_emergency_contact(self, db_session, created_patient):
        data = EmergencyContactCreate(
            name="ToDelete", relationship="Friend", contact_number="+919999999999"
        )
        ec = emergency_contact_service.create(
            db=db_session, patient_id=created_patient.patient_id, data=data
        )

        emergency_contact_service.delete(
            db=db_session,
            patient_id=created_patient.patient_id,
            ec_id=ec.emergency_contact_id,
        )

        contacts = emergency_contact_service.list(
            db=db_session, patient_id=created_patient.patient_id
        )
        assert len(contacts) == 0


# ═══════════════════════════════════════════════════════════════════════════════
# 5b. ALLERGY SERVICE
# ═══════════════════════════════════════════════════════════════════════════════


class TestAllergyService:
    def test_create_allergy(self, db_session, created_patient):
        data = AllergyCreate(
            allergen="Penicillin",
            severity=AllergySeverity.MODERATE,
            reaction="Rash",
        )
        allergy = allergy_service.create(
            db=db_session, patient_id=created_patient.patient_id, data=data
        )
        assert allergy.allergen == "Penicillin"
        assert allergy.severity == AllergySeverity.MODERATE
        assert allergy.reaction == "Rash"

    def test_list_allergies(self, db_session, created_patient):
        for allergen in ["Peanuts", "Dust", "Latex"]:
            data = AllergyCreate(
                allergen=allergen,
                severity=AllergySeverity.MILD,
            )
            allergy_service.create(
                db=db_session, patient_id=created_patient.patient_id, data=data
            )

        allergies = allergy_service.list(
            db=db_session, patient_id=created_patient.patient_id
        )
        assert len(allergies) == 3

    def test_get_allergy(self, db_session, created_patient):
        data = AllergyCreate(
            allergen="Shellfish",
            severity=AllergySeverity.SEVERE,
        )
        created = allergy_service.create(
            db=db_session, patient_id=created_patient.patient_id, data=data
        )
        fetched = allergy_service.get(
            db=db_session,
            patient_id=created_patient.patient_id,
            allergy_id=created.allergy_id,
        )
        assert fetched.allergen == "Shellfish"

    def test_update_allergy(self, db_session, created_patient):
        data = AllergyCreate(
            allergen="Pollen",
            severity=AllergySeverity.MILD,
        )
        created = allergy_service.create(
            db=db_session, patient_id=created_patient.patient_id, data=data
        )
        update = AllergyUpdate(severity=AllergySeverity.MODERATE, notes="Seasonal")
        updated = allergy_service.update(
            db=db_session,
            patient_id=created_patient.patient_id,
            allergy_id=created.allergy_id,
            data=update,
        )
        assert updated.severity == AllergySeverity.MODERATE
        assert updated.notes == "Seasonal"
        assert updated.allergen == "Pollen"  # unchanged

    def test_delete_allergy(self, db_session, created_patient):
        data = AllergyCreate(
            allergen="ToDelete",
            severity=AllergySeverity.MILD,
        )
        created = allergy_service.create(
            db=db_session, patient_id=created_patient.patient_id, data=data
        )
        allergy_service.delete(
            db=db_session,
            patient_id=created_patient.patient_id,
            allergy_id=created.allergy_id,
        )
        allergies = allergy_service.list(
            db=db_session, patient_id=created_patient.patient_id
        )
        assert len(allergies) == 0

    def test_get_allergy_not_found(self, db_session, created_patient):
        with pytest.raises(HTTPException) as exc:
            allergy_service.get(
                db=db_session,
                patient_id=created_patient.patient_id,
                allergy_id=uuid4(),
            )
        assert exc.value.status_code == 404


# ═══════════════════════════════════════════════════════════════════════════════
# 6. INSURANCE SERVICE
# ═══════════════════════════════════════════════════════════════════════════════


class TestInsuranceService:
    def test_upsert_creates_insurance(self, db_session, created_patient):
        data = InsuranceCreate(
            provider="HealthCare Plus",
            policy_number="HC-12345",
            coverage_amount=1000000.0,
        )
        insurance = insurance_service.upsert(
            db=db_session, patient_id=created_patient.patient_id, data=data
        )
        assert insurance.provider == "HealthCare Plus"
        assert insurance.coverage_amount == 1000000.0

    def test_upsert_updates_insurance(self, db_session, created_patient):
        data1 = InsuranceCreate(provider="Old Provider", policy_number="OP-001")
        insurance_service.upsert(
            db=db_session, patient_id=created_patient.patient_id, data=data1
        )

        data2 = InsuranceCreate(provider="New Provider", policy_number="NP-999")
        insurance = insurance_service.upsert(
            db=db_session, patient_id=created_patient.patient_id, data=data2
        )
        assert insurance.provider == "New Provider"

    def test_delete_insurance(self, db_session, created_patient):
        data = InsuranceCreate(provider="ToDelete", policy_number="TD-001")
        insurance_service.upsert(
            db=db_session, patient_id=created_patient.patient_id, data=data
        )

        insurance_service.delete(db=db_session, patient_id=created_patient.patient_id)

        with pytest.raises(HTTPException) as exc:
            insurance_service.get(db=db_session, patient_id=created_patient.patient_id)
        assert exc.value.status_code == 404


# ═══════════════════════════════════════════════════════════════════════════════
# 7. MEDICAL PROFILE SERVICE
# ═══════════════════════════════════════════════════════════════════════════════


class TestMedicalProfileService:
    def test_upsert_creates_profile(self, db_session, created_patient):
        data = MedicalProfileCreate(
            medical_conditions=["Diabetes", "Hypertension"],
            current_medications="Metformin 500mg",
            medical_history_notes="Family history of heart disease",
        )
        profile = medical_profile_service.upsert(
            db=db_session, patient_id=created_patient.patient_id, data=data
        )
        assert profile.medical_conditions == ["Diabetes", "Hypertension"]

    def test_upsert_updates_profile(self, db_session, created_patient):
        data1 = MedicalProfileCreate(current_medications="Old meds")
        medical_profile_service.upsert(
            db=db_session, patient_id=created_patient.patient_id, data=data1
        )

        data2 = MedicalProfileCreate(
            current_medications="New meds", previous_surgeries="Appendectomy"
        )
        profile = medical_profile_service.upsert(
            db=db_session, patient_id=created_patient.patient_id, data=data2
        )
        assert profile.current_medications == "New meds"
        assert profile.previous_surgeries == "Appendectomy"


# ═══════════════════════════════════════════════════════════════════════════════
# 8. PATIENT PREFERENCES SERVICE
# ═══════════════════════════════════════════════════════════════════════════════


class TestPatientPreferencesService:
    def test_upsert_creates_preferences(self, db_session, created_patient):
        data = PatientPreferencesCreate(
            appointment_confirmations=True,
            system_updates=False,
            email_frequency="weekly",
        )
        prefs = patient_preferences_service.upsert(
            db=db_session, patient_id=created_patient.patient_id, data=data
        )
        assert prefs.appointment_confirmations is True
        assert prefs.email_frequency == "weekly"

    def test_upsert_updates_preferences(self, db_session, created_patient):
        data1 = PatientPreferencesCreate(system_updates=False)
        patient_preferences_service.upsert(
            db=db_session, patient_id=created_patient.patient_id, data=data1
        )

        data2 = PatientPreferencesCreate(system_updates=True, quiet_hours="22:00-08:00")
        prefs = patient_preferences_service.upsert(
            db=db_session, patient_id=created_patient.patient_id, data=data2
        )
        assert prefs.system_updates is True
        assert prefs.quiet_hours == "22:00-08:00"


# ═══════════════════════════════════════════════════════════════════════════════
# 9. PATIENT MEDIA SERVICE
# ═══════════════════════════════════════════════════════════════════════════════


class TestPatientMediaService:
    def test_upsert_creates_media(self, db_session, created_patient):
        data = PatientMediaCreate(photo_s3_key="patients/photos/test.jpg")
        media = patient_media_service.upsert(
            db=db_session, patient_id=created_patient.patient_id, data=data
        )
        assert media.photo_s3_key == "patients/photos/test.jpg"

    def test_delete_media(self, db_session, created_patient):
        data = PatientMediaCreate(photo_s3_key="patients/photos/test.jpg")
        patient_media_service.upsert(
            db=db_session, patient_id=created_patient.patient_id, data=data
        )

        patient_media_service.delete(
            db=db_session, patient_id=created_patient.patient_id
        )

        with pytest.raises(HTTPException) as exc:
            patient_media_service.get(
                db=db_session, patient_id=created_patient.patient_id
            )
        assert exc.value.status_code == 404


# ═══════════════════════════════════════════════════════════════════════════════
# 10. EDGE CASES & ERROR HANDLING
# ═══════════════════════════════════════════════════════════════════════════════


class TestEdgeCases:
    def test_nested_service_with_nonexistent_patient(self, db_session):
        fake_id = uuid4()
        with pytest.raises(HTTPException) as exc:
            patient_contact_service.upsert(
                db=db_session,
                patient_id=fake_id,
                data=PatientContactCreate(
                    contact_number="+919999999999", aadhar_number="123456789012"
                ),
            )
        assert exc.value.status_code == 404

    def test_get_emergency_contact_wrong_patient(self, db_session, patient_create_data):
        p1 = patient_service.create_patient(
            db=db_session, patient_in=patient_create_data, created_by=MOCK_USER_ID
        )
        patient_create_data.first_name = "Other"
        p2 = patient_service.create_patient(
            db=db_session, patient_in=patient_create_data, created_by=MOCK_USER_ID
        )

        ec = emergency_contact_service.create(
            db=db_session,
            patient_id=p1.patient_id,
            data=EmergencyContactCreate(
                name="Test", relationship="Friend", contact_number="+919999999999"
            ),
        )

        # Try to get p1's emergency contact using p2's id
        with pytest.raises(HTTPException) as exc:
            emergency_contact_service.get(
                db=db_session, patient_id=p2.patient_id, ec_id=ec.emergency_contact_id
            )
        assert exc.value.status_code == 404

    def test_update_deactivated_patient(self, db_session, created_patient):
        patient_service.delete_patient(
            db=db_session, patient_id=created_patient.patient_id
        )
        # Should still be able to update a soft-deleted patient
        updated = patient_service.update_patient(
            db=db_session,
            patient_id=created_patient.patient_id,
            patient_in=PatientUpdate(first_name="StillWorks"),
        )
        assert updated.first_name == "StillWorks"

    def test_reactivate_patient(self, db_session, created_patient):
        patient_service.delete_patient(
            db=db_session, patient_id=created_patient.patient_id
        )
        reactivated = patient_service.update_patient(
            db=db_session,
            patient_id=created_patient.patient_id,
            patient_in=PatientUpdate(is_active=True),
        )
        assert reactivated.is_active is True


# ═══════════════════════════════════════════════════════════════════════════════
# 11. DATABASE PERSISTENCE VERIFICATION
# ═══════════════════════════════════════════════════════════════════════════════


class TestDatabasePersistence:
    """
    Tests that explicitly verify data is persisted to the database
    by querying directly after operations.
    """

    def test_create_patient_persists_to_db(self, db_session, patient_create_data):
        """Verify patient creation is committed to database."""
        patient = patient_service.create_patient(
            db=db_session, patient_in=patient_create_data, created_by=MOCK_USER_ID
        )

        # Query DB directly
        db_patient = db_session.get(Patient, patient.patient_id)
        assert db_patient is not None
        assert db_patient.first_name == "John"
        assert db_patient.last_name == "Doe"
        assert db_patient.clinic_id == MOCK_CLINIC_ID

    def test_update_patient_persists_to_db(self, db_session, created_patient):
        """Verify patient update is committed to database."""
        patient_service.update_patient(
            db=db_session,
            patient_id=created_patient.patient_id,
            patient_in=PatientUpdate(first_name="UpdatedName", blood_group="O+"),
        )

        # Query DB directly
        db_patient = db_session.get(Patient, created_patient.patient_id)
        assert db_patient.first_name == "UpdatedName"
        assert db_patient.blood_group == "O+"

    def test_soft_delete_persists_to_db(self, db_session, created_patient):
        """Verify soft delete sets is_active=False in database."""
        patient_service.delete_patient(
            db=db_session, patient_id=created_patient.patient_id
        )

        # Query DB directly
        db_patient = db_session.get(Patient, created_patient.patient_id)
        assert db_patient is not None  # Not physically deleted
        assert db_patient.is_active is False

    def test_contact_upsert_persists_to_db(self, db_session, created_patient):
        """Verify contact creation/update persists to database."""
        data = PatientContactCreate(
            contact_number="+919876543210",
            aadhar_number="123456789012",
            email="test@example.com",
        )
        patient_contact_service.upsert(
            db=db_session, patient_id=created_patient.patient_id, data=data
        )

        # Query DB directly
        db_contact = (
            db_session.query(PatientContact)
            .filter(PatientContact.patient_id == created_patient.patient_id)
            .first()
        )
        assert db_contact is not None
        assert db_contact.email == "test@example.com"
        assert db_contact.aadhar_number == "XXXXXXXX9012"  # masked at validator

    def test_address_upsert_persists_to_db(self, db_session, created_patient):
        """Verify address creation/update persists to database."""
        data = PatientAddressCreate(
            address="123 Main Street",
            city="Mumbai",
            state="Maharashtra",
            pincode="400001",
        )
        patient_address_service.upsert(
            db=db_session, patient_id=created_patient.patient_id, data=data
        )

        # Query DB directly
        db_address = (
            db_session.query(PatientAddress)
            .filter(PatientAddress.patient_id == created_patient.patient_id)
            .first()
        )
        assert db_address is not None
        assert db_address.city == "Mumbai"
        assert db_address.pincode == "400001"

    def test_emergency_contact_create_persists_to_db(self, db_session, created_patient):
        """Verify emergency contact creation persists to database."""
        data = EmergencyContactCreate(
            name="Emergency Person",
            relationship="Spouse",
            contact_number="+919876543210",
        )
        ec = emergency_contact_service.create(
            db=db_session, patient_id=created_patient.patient_id, data=data
        )

        # Query DB directly
        db_ec = db_session.get(EmergencyContact, ec.emergency_contact_id)
        assert db_ec is not None
        assert db_ec.name == "Emergency Person"
        assert db_ec.relationship_ == "Spouse"

    def test_emergency_contact_delete_removes_from_db(
        self, db_session, created_patient
    ):
        """Verify emergency contact deletion removes from database."""
        data = EmergencyContactCreate(
            name="ToDelete", relationship="Friend", contact_number="+919876543210"
        )
        ec = emergency_contact_service.create(
            db=db_session, patient_id=created_patient.patient_id, data=data
        )
        ec_id = ec.emergency_contact_id

        emergency_contact_service.delete(
            db=db_session,
            patient_id=created_patient.patient_id,
            ec_id=ec_id,
        )

        # Query DB directly - should be None
        db_ec = db_session.get(EmergencyContact, ec_id)
        assert db_ec is None

    def test_allergy_create_persists_to_db(self, db_session, created_patient):
        """Verify allergy creation persists to database."""
        data = AllergyCreate(
            allergen="Penicillin",
            severity=AllergySeverity.SEVERE,
            reaction="Anaphylaxis",
        )
        allergy = allergy_service.create(
            db=db_session, patient_id=created_patient.patient_id, data=data
        )

        # Query DB directly
        db_allergy = db_session.get(Allergy, allergy.allergy_id)
        assert db_allergy is not None
        assert db_allergy.allergen == "Penicillin"
        assert db_allergy.severity == AllergySeverity.SEVERE
        assert db_allergy.reaction == "Anaphylaxis"

    def test_allergy_delete_removes_from_db(self, db_session, created_patient):
        """Verify allergy deletion removes from database."""
        data = AllergyCreate(
            allergen="ToDelete",
            severity=AllergySeverity.MILD,
        )
        allergy = allergy_service.create(
            db=db_session, patient_id=created_patient.patient_id, data=data
        )
        allergy_id = allergy.allergy_id

        allergy_service.delete(
            db=db_session,
            patient_id=created_patient.patient_id,
            allergy_id=allergy_id,
        )

        db_allergy = db_session.get(Allergy, allergy_id)
        assert db_allergy is None

    def test_insurance_upsert_persists_to_db(self, db_session, created_patient):
        """Verify insurance creation/update persists to database."""
        data = InsuranceCreate(
            provider="HealthCare Plus",
            policy_number="HC-12345",
            coverage_amount=500000.0,
        )
        insurance_service.upsert(
            db=db_session, patient_id=created_patient.patient_id, data=data
        )

        # Query DB directly
        db_insurance = (
            db_session.query(Insurance)
            .filter(Insurance.patient_id == created_patient.patient_id)
            .first()
        )
        assert db_insurance is not None
        assert db_insurance.provider == "HealthCare Plus"
        assert db_insurance.coverage_amount == 500000.0

    def test_medical_profile_upsert_persists_to_db(self, db_session, created_patient):
        """Verify medical profile creation/update persists to database."""
        data = MedicalProfileCreate(
            medical_conditions=["Diabetes", "Hypertension"],
            current_medications="Metformin 500mg",
        )
        medical_profile_service.upsert(
            db=db_session, patient_id=created_patient.patient_id, data=data
        )

        # Query DB directly
        db_profile = (
            db_session.query(MedicalProfile)
            .filter(MedicalProfile.patient_id == created_patient.patient_id)
            .first()
        )
        assert db_profile is not None
        assert db_profile.medical_conditions == ["Diabetes", "Hypertension"]

    def test_preferences_upsert_persists_to_db(self, db_session, created_patient):
        """Verify preferences creation/update persists to database."""
        data = PatientPreferencesCreate(
            appointment_confirmations=True,
            system_updates=True,
            email_frequency="weekly",
        )
        patient_preferences_service.upsert(
            db=db_session, patient_id=created_patient.patient_id, data=data
        )

        # Query DB directly
        db_prefs = (
            db_session.query(PatientPreferences)
            .filter(PatientPreferences.patient_id == created_patient.patient_id)
            .first()
        )
        assert db_prefs is not None
        assert db_prefs.system_updates is True
        assert db_prefs.email_frequency == "weekly"

    def test_media_upsert_persists_to_db(self, db_session, created_patient):
        """Verify media creation/update persists to database."""
        data = PatientMediaCreate(photo_s3_key="patients/photos/test.jpg")
        patient_media_service.upsert(
            db=db_session, patient_id=created_patient.patient_id, data=data
        )

        # Query DB directly
        db_media = (
            db_session.query(PatientMedia)
            .filter(PatientMedia.patient_id == created_patient.patient_id)
            .first()
        )
        assert db_media is not None
        assert db_media.photo_s3_key == "patients/photos/test.jpg"

    def test_full_patient_create_persists_all_nested_to_db(
        self, db_session, patient_full_create_data
    ):
        """Verify full patient creation persists all nested entities to database."""
        patient = patient_service.create_patient_full(
            db=db_session, data=patient_full_create_data, created_by=MOCK_USER_ID
        )
        pid = patient.patient_id

        # Query each table directly
        db_patient = db_session.get(Patient, pid)
        assert db_patient is not None
        assert db_patient.first_name == "Jane"

        db_contact = (
            db_session.query(PatientContact)
            .filter(PatientContact.patient_id == pid)
            .first()
        )
        assert db_contact is not None

        db_address = (
            db_session.query(PatientAddress)
            .filter(PatientAddress.patient_id == pid)
            .first()
        )
        assert db_address is not None

        db_ecs = (
            db_session.query(EmergencyContact)
            .filter(EmergencyContact.patient_id == pid)
            .all()
        )
        assert len(db_ecs) == 1

        db_allergies = db_session.query(Allergy).filter(Allergy.patient_id == pid).all()
        assert len(db_allergies) == 1
        assert db_allergies[0].allergen == "Peanuts"

        db_insurance = (
            db_session.query(Insurance).filter(Insurance.patient_id == pid).first()
        )
        assert db_insurance is not None

        db_profile = (
            db_session.query(MedicalProfile)
            .filter(MedicalProfile.patient_id == pid)
            .first()
        )
        assert db_profile is not None

        db_prefs = (
            db_session.query(PatientPreferences)
            .filter(PatientPreferences.patient_id == pid)
            .first()
        )
        assert db_prefs is not None

        db_media = (
            db_session.query(PatientMedia)
            .filter(PatientMedia.patient_id == pid)
            .first()
        )
        assert db_media is not None

    def test_full_patient_update_persists_changes_to_db(
        self, db_session, patient_full_create_data
    ):
        """Verify full patient update persists all changes to database."""
        patient = patient_service.create_patient_full(
            db=db_session, data=patient_full_create_data, created_by=MOCK_USER_ID
        )
        pid = patient.patient_id

        # Update with new data
        update = PatientFullUpdate(
            first_name="UpdatedJane",
            contact=PatientContactCreate(
                contact_number="+919999999999",
                aadhar_number="999999999999",
                email="updated@example.com",
            ),
            address=PatientAddressCreate(
                address="New Address",
                city="Delhi",
                state="Delhi",
                pincode="110001",
            ),
        )
        patient_service.update_patient_full(db=db_session, patient_id=pid, data=update)

        # Query DB directly to verify persistence
        db_patient = db_session.get(Patient, pid)
        assert db_patient.first_name == "UpdatedJane"

        db_contact = (
            db_session.query(PatientContact)
            .filter(PatientContact.patient_id == pid)
            .first()
        )
        assert db_contact.email == "updated@example.com"

        db_address = (
            db_session.query(PatientAddress)
            .filter(PatientAddress.patient_id == pid)
            .first()
        )
        assert db_address.city == "Delhi"


# ═══════════════════════════════════════════════════════════════════════════════
# 12. DUPLICATE AADHAR (IntegrityError handling)
# ═══════════════════════════════════════════════════════════════════════════════


class TestCreatePatientDuplicateAadhar:
    def test_duplicate_aadhar_raises_409(self, db_session):
        data1 = PatientFullCreate(
            clinic_id=MOCK_CLINIC_ID,
            first_name="First",
            last_name="Patient",
            date_of_birth=date(1990, 1, 1),
            gender=Gender.MALE,
            contact_number="+919876543210",
            contact=PatientContactCreate(
                contact_number="+919876543210",
                aadhar_number="111111111111",
            ),
        )
        patient_service.create_patient_full(
            db=db_session, data=data1, created_by=MOCK_USER_ID
        )

        data2 = PatientFullCreate(
            clinic_id=MOCK_CLINIC_ID,
            first_name="Second",
            last_name="Patient",
            date_of_birth=date(1991, 2, 2),
            gender=Gender.FEMALE,
            contact_number="+919876543211",
            contact=PatientContactCreate(
                contact_number="+919876543211",
                aadhar_number="111111111111",  # same aadhar
            ),
        )
        with pytest.raises(HTTPException) as exc:
            patient_service.create_patient_full(
                db=db_session, data=data2, created_by=MOCK_USER_ID
            )
        assert exc.value.status_code == 409
        assert "Aadhar" in exc.value.detail


# ═══════════════════════════════════════════════════════════════════════════════
# 13. PATCH PATIENT (table-based PATCH)
# ═══════════════════════════════════════════════════════════════════════════════


class TestPatchPatient:
    def test_patch_core_fields(self, db_session, created_full_patient):
        patch = PatientPatchUpdate(
            patients=PatientTableUpdate(first_name="Patched", occupation="Artist")
        )
        result = patient_service.update_patient_by_tables(
            db=db_session, patient_id=created_full_patient.patient_id, data=patch
        )
        assert result.first_name == "Patched"
        assert result.occupation == "Artist"
        assert result.last_name == "Smith"  # unchanged

    def test_patch_contact(self, db_session, created_full_patient):
        patch = PatientPatchUpdate(
            patient_contacts=PatientContactUpdate(email="patched@email.com")
        )
        result = patient_service.update_patient_by_tables(
            db=db_session, patient_id=created_full_patient.patient_id, data=patch
        )
        assert result.contact.email == "patched@email.com"

    def test_patch_address(self, db_session, created_full_patient):
        patch = PatientPatchUpdate(
            patient_addresses=PatientAddressUpdate(city="Patched City")
        )
        result = patient_service.update_patient_by_tables(
            db=db_session, patient_id=created_full_patient.patient_id, data=patch
        )
        assert result.address.city == "Patched City"

    def test_patch_insurance(self, db_session, created_full_patient):
        patch = PatientPatchUpdate(
            insurance=InsuranceUpdate(provider="Patched Insurance")
        )
        result = patient_service.update_patient_by_tables(
            db=db_session, patient_id=created_full_patient.patient_id, data=patch
        )
        assert result.insurance.provider == "Patched Insurance"

    def test_patch_medical_profile(self, db_session, created_full_patient):
        patch = PatientPatchUpdate(
            medical_profiles=MedicalProfileUpdate(current_medications="New meds")
        )
        result = patient_service.update_patient_by_tables(
            db=db_session, patient_id=created_full_patient.patient_id, data=patch
        )
        assert result.medical_profile.current_medications == "New meds"

    def test_patch_preferences(self, db_session, created_full_patient):
        patch = PatientPatchUpdate(
            patient_preferences=PatientPreferencesUpdate(system_updates=True)
        )
        result = patient_service.update_patient_by_tables(
            db=db_session, patient_id=created_full_patient.patient_id, data=patch
        )
        assert result.preferences.system_updates is True

    def test_patch_emergency_contacts_replace(self, db_session, created_full_patient):
        assert len(created_full_patient.emergency_contacts) == 1
        patch = PatientPatchUpdate(
            emergency_contacts=[
                EmergencyContactCreate(
                    name="New EC 1",
                    relationship="Friend",
                    contact_number="+919876543211",
                ),
                EmergencyContactCreate(
                    name="New EC 2",
                    relationship="Sibling",
                    contact_number="+919876543212",
                ),
            ]
        )
        result = patient_service.update_patient_by_tables(
            db=db_session, patient_id=created_full_patient.patient_id, data=patch
        )
        assert len(result.emergency_contacts) == 2
        names = {ec.name for ec in result.emergency_contacts}
        assert names == {"New EC 1", "New EC 2"}

    def test_patch_media(self, db_session, created_full_patient):
        patch = PatientPatchUpdate(
            patient_media=PatientMediaUpdate(photo_s3_key="patients/patched.jpg")
        )
        result = patient_service.update_patient_by_tables(
            db=db_session, patient_id=created_full_patient.patient_id, data=patch
        )
        assert result.media.photo_s3_key == "patients/patched.jpg"

    def test_patch_multiple_tables(self, db_session, created_full_patient):
        patch = PatientPatchUpdate(
            patients=PatientTableUpdate(first_name="Multi"),
            patient_contacts=PatientContactUpdate(email="multi@test.com"),
            insurance=InsuranceUpdate(provider="Multi Insurance"),
        )
        result = patient_service.update_patient_by_tables(
            db=db_session, patient_id=created_full_patient.patient_id, data=patch
        )
        assert result.first_name == "Multi"
        assert result.contact.email == "multi@test.com"
        assert result.insurance.provider == "Multi Insurance"

    def test_patch_nonexistent_patient(self, db_session):
        patch = PatientPatchUpdate(patients=PatientTableUpdate(first_name="Ghost"))
        with pytest.raises(HTTPException) as exc:
            patient_service.update_patient_by_tables(
                db=db_session, patient_id=uuid4(), data=patch
            )
        assert exc.value.status_code == 404


# ═══════════════════════════════════════════════════════════════════════════════
# 14. STANDALONE .update() METHODS
# ═══════════════════════════════════════════════════════════════════════════════


class TestContactUpdate:
    def test_update_contact(self, db_session, created_full_patient):
        update = PatientContactUpdate(email="updated@contact.com")
        result = patient_contact_service.update(
            db=db_session, patient_id=created_full_patient.patient_id, data=update
        )
        assert result.email == "updated@contact.com"
        assert result.aadhar_number == "XXXXXXXX3333"  # masked at validator


class TestAddressGetAndUpdate:
    def test_get_address_success(self, db_session, created_full_patient):
        result = patient_address_service.get(
            db=db_session, patient_id=created_full_patient.patient_id
        )
        assert result.city == "Bangalore"

    def test_get_address_not_found(self, db_session, created_patient):
        with pytest.raises(HTTPException) as exc:
            patient_address_service.get(
                db=db_session, patient_id=created_patient.patient_id
            )
        assert exc.value.status_code == 404

    def test_update_address(self, db_session, created_full_patient):
        update = PatientAddressUpdate(city="Updated City", pincode="999999")
        result = patient_address_service.update(
            db=db_session, patient_id=created_full_patient.patient_id, data=update
        )
        assert result.city == "Updated City"
        assert result.pincode == "999999"


class TestEmergencyContactUpdate:
    def test_update_emergency_contact(self, db_session, created_full_patient):
        ec = created_full_patient.emergency_contacts[0]
        update = EmergencyContactUpdate(name="Updated Name", relationship="Mother")
        result = emergency_contact_service.update(
            db=db_session,
            patient_id=created_full_patient.patient_id,
            ec_id=ec.emergency_contact_id,
            data=update,
        )
        assert result.name == "Updated Name"
        assert result.relationship_ == "Mother"


class TestInsuranceGetAndUpdate:
    def test_get_insurance_not_found(self, db_session, created_patient):
        with pytest.raises(HTTPException) as exc:
            insurance_service.get(db=db_session, patient_id=created_patient.patient_id)
        assert exc.value.status_code == 404

    def test_update_insurance(self, db_session, created_full_patient):
        update = InsuranceUpdate(provider="Updated Provider", coverage_amount=999999.0)
        result = insurance_service.update(
            db=db_session, patient_id=created_full_patient.patient_id, data=update
        )
        assert result.provider == "Updated Provider"
        assert result.coverage_amount == 999999.0


class TestMedicalProfileGetAndUpdate:
    def test_get_medical_profile_not_found(self, db_session, created_patient):
        with pytest.raises(HTTPException) as exc:
            medical_profile_service.get(
                db=db_session, patient_id=created_patient.patient_id
            )
        assert exc.value.status_code == 404

    def test_update_medical_profile(self, db_session, created_full_patient):
        update = MedicalProfileUpdate(
            current_medications="Updated meds",
            previous_surgeries="Knee replacement",
        )
        result = medical_profile_service.update(
            db=db_session, patient_id=created_full_patient.patient_id, data=update
        )
        assert result.current_medications == "Updated meds"
        assert result.previous_surgeries == "Knee replacement"


class TestPreferencesGetAndUpdate:
    def test_get_preferences_not_found(self, db_session, created_patient):
        with pytest.raises(HTTPException) as exc:
            patient_preferences_service.get(
                db=db_session, patient_id=created_patient.patient_id
            )
        assert exc.value.status_code == 404

    def test_update_preferences(self, db_session, created_full_patient):
        update = PatientPreferencesUpdate(
            system_updates=True, quiet_hours="23:00-07:00"
        )
        result = patient_preferences_service.update(
            db=db_session, patient_id=created_full_patient.patient_id, data=update
        )
        assert result.system_updates is True
        assert result.quiet_hours == "23:00-07:00"


class TestMediaUpsertUpdate:
    def test_upsert_updates_existing_media(self, db_session, created_full_patient):
        update = PatientMediaCreate(photo_s3_key="patients/updated.jpg")
        result = patient_media_service.upsert(
            db=db_session, patient_id=created_full_patient.patient_id, data=update
        )
        assert result.photo_s3_key == "patients/updated.jpg"


# ═══════════════════════════════════════════════════════════════════════════════
# 15. update_patient_full — insurance/medical/preferences/media branches
# ═══════════════════════════════════════════════════════════════════════════════


class TestUpdateFullPatientRemainingBranches:
    def test_update_full_patient_insurance(self, db_session, created_full_patient):
        update = PatientFullUpdate(
            insurance=InsuranceCreate(provider="Updated Ins", policy_number="UP-999")
        )
        result = patient_service.update_patient_full(
            db=db_session, patient_id=created_full_patient.patient_id, data=update
        )
        assert result.insurance.provider == "Updated Ins"
        assert result.insurance.policy_number == "UP-999"

    def test_update_full_patient_medical_profile(
        self, db_session, created_full_patient
    ):
        update = PatientFullUpdate(
            medical_profile=MedicalProfileCreate(
                current_medications="Updated meds",
                medical_conditions=["Updated condition"],
            )
        )
        result = patient_service.update_patient_full(
            db=db_session, patient_id=created_full_patient.patient_id, data=update
        )
        assert result.medical_profile.current_medications == "Updated meds"
        assert result.medical_profile.medical_conditions == ["Updated condition"]

    def test_update_full_patient_preferences(self, db_session, created_full_patient):
        update = PatientFullUpdate(
            preferences=PatientPreferencesCreate(
                system_updates=True, quiet_hours="22:00-06:00"
            )
        )
        result = patient_service.update_patient_full(
            db=db_session, patient_id=created_full_patient.patient_id, data=update
        )
        assert result.preferences.system_updates is True
        assert result.preferences.quiet_hours == "22:00-06:00"

    def test_update_full_patient_media(self, db_session, created_full_patient):
        update = PatientFullUpdate(
            media=PatientMediaCreate(photo_s3_key="patients/updated-full.jpg")
        )
        result = patient_service.update_patient_full(
            db=db_session, patient_id=created_full_patient.patient_id, data=update
        )
        assert result.media.photo_s3_key == "patients/updated-full.jpg"


# ═══════════════════════════════════════════════════════════════════════════════
# 16. get_patients — contact_number mapping
# ═══════════════════════════════════════════════════════════════════════════════


class TestGetPatientsContactMapping:
    def test_get_patients_has_contact_number(
        self, db_session, patient_full_create_data
    ):
        patient_service.create_patient_full(
            db=db_session, data=patient_full_create_data, created_by=MOCK_USER_ID
        )
        patients = patient_service.get_patients(db=db_session)
        assert len(patients) == 1
        assert patients[0].contact_number == "+919876543210"

    def test_get_patients_contact_number_from_core(
        self, db_session, patient_create_data
    ):
        patient_service.create_patient(
            db=db_session, patient_in=patient_create_data, created_by=MOCK_USER_ID
        )
        patients = patient_service.get_patients(db=db_session)
        assert len(patients) == 1
        assert patients[0].contact_number == "+919876543210"
