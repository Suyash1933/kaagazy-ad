"""Exhaustive unit tests for patient schema validation."""

from datetime import date, datetime
from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.core.validators import validate_aadhar, validate_phone_number
from app.modules.patient.schemas import (
    AllergyCreate,
    AllergySeverity,
    EmergencyContactCreate,
    Gender,
    InsuranceCreate,
    MedicalProfileCreate,
    PatientAddressCreate,
    PatientContactCreate,
    PatientCreate,
    PatientFullCreate,
    PatientFullResponse,
    PatientFullUpdate,
    PatientMediaCreate,
    PatientPreferencesCreate,
    PatientResponse,
    PatientUpdate,
)


# ═══════════════════════════════════════════════════════════════════════════════
# PHONE NUMBER VALIDATION
# ═══════════════════════════════════════════════════════════════════════════════


class TestPhoneNumberValidation:
    def test_valid_phone_with_country_code(self):
        result = validate_phone_number("+919876543210")
        assert result == "+919876543210"

    def test_valid_phone_without_country_code(self):
        result = validate_phone_number("9876543210")
        assert result == "+919876543210"

    def test_empty_phone_returns_empty(self):
        assert validate_phone_number("") == ""
        assert validate_phone_number(None) is None

    def test_invalid_phone_short(self):
        with pytest.raises(ValueError, match="Invalid phone number"):
            validate_phone_number("12345")

    def test_phone_with_letters_converts_to_keypad_digits(self):
        # Phonenumbers library converts letters to phone keypad digits (A-C=2, D-F=3, etc)
        result = validate_phone_number("98765ABCDE")
        assert result == "+919876522233"


# ═══════════════════════════════════════════════════════════════════════════════
# AADHAR VALIDATION
# ═══════════════════════════════════════════════════════════════════════════════


class TestAadharValidation:
    def test_valid_aadhar(self):
        result = validate_aadhar("123456789012")
        assert result == "XXXXXXXX9012"  # masked: only last 4 digits retained

    def test_aadhar_too_short(self):
        with pytest.raises(ValueError, match="12-digit"):
            validate_aadhar("12345678901")

    def test_aadhar_too_long(self):
        with pytest.raises(ValueError, match="12-digit"):
            validate_aadhar("1234567890123")

    def test_aadhar_with_letters(self):
        with pytest.raises(ValueError, match="12-digit"):
            validate_aadhar("12345678901A")


# ═══════════════════════════════════════════════════════════════════════════════
# GENDER ENUM
# ═══════════════════════════════════════════════════════════════════════════════


class TestGenderEnum:
    def test_valid_genders(self):
        assert Gender.MALE.value == "Male"
        assert Gender.FEMALE.value == "Female"
        assert Gender.OTHER.value == "Other"

    def test_invalid_gender(self):
        with pytest.raises(ValueError):
            Gender("Unknown")


# ═══════════════════════════════════════════════════════════════════════════════
# PATIENT CREATE SCHEMA
# ═══════════════════════════════════════════════════════════════════════════════


class TestPatientCreateSchema:
    def test_valid_minimal_patient(self):
        patient = PatientCreate(
            clinic_id=uuid4(),
            first_name="John",
            last_name="Doe",
            date_of_birth=date(1990, 1, 1),
            gender=Gender.MALE,
            contact_number="+919876543210",
        )
        assert patient.first_name == "John"
        assert patient.contact_number == "+919876543210"

    def test_valid_full_patient(self):
        patient = PatientCreate(
            clinic_id=uuid4(),
            first_name="John",
            last_name="Doe",
            date_of_birth=date(1990, 1, 1),
            gender=Gender.MALE,
            contact_number="+919876543210",
            title="Mr",
            blood_group="O+",
            marital_status="Single",
            occupation="Engineer",
            company="Tech Corp",
            photo_s3_key="patients/photos/john.jpg",
        )
        assert patient.title == "Mr"
        assert patient.photo_s3_key == "patients/photos/john.jpg"

    def test_missing_required_field_clinic_id(self):
        with pytest.raises(ValidationError) as exc:
            PatientCreate(
                first_name="John",
                last_name="Doe",
                date_of_birth=date(1990, 1, 1),
                gender=Gender.MALE,
                contact_number="+919876543210",
            )
        assert "clinic_id" in str(exc.value)

    def test_missing_required_field_first_name(self):
        with pytest.raises(ValidationError) as exc:
            PatientCreate(
                clinic_id=uuid4(),
                last_name="Doe",
                date_of_birth=date(1990, 1, 1),
                gender=Gender.MALE,
                contact_number="+919876543210",
            )
        assert "first_name" in str(exc.value)

    def test_missing_required_field_contact_number(self):
        with pytest.raises(ValidationError) as exc:
            PatientCreate(
                clinic_id=uuid4(),
                first_name="John",
                last_name="Doe",
                date_of_birth=date(1990, 1, 1),
                gender=Gender.MALE,
            )
        assert "contact_number" in str(exc.value)

    def test_first_name_max_length(self):
        with pytest.raises(ValidationError):
            PatientCreate(
                clinic_id=uuid4(),
                first_name="A" * 51,
                last_name="Doe",
                date_of_birth=date(1990, 1, 1),
                gender=Gender.MALE,
                contact_number="+919876543210",
            )

    def test_title_max_length(self):
        with pytest.raises(ValidationError):
            PatientCreate(
                clinic_id=uuid4(),
                first_name="John",
                last_name="Doe",
                date_of_birth=date(1990, 1, 1),
                gender=Gender.MALE,
                contact_number="+919876543210",
                title="A" * 11,
            )


# ═══════════════════════════════════════════════════════════════════════════════
# PATIENT UPDATE SCHEMA
# ═══════════════════════════════════════════════════════════════════════════════


class TestPatientUpdateSchema:
    def test_empty_update(self):
        update = PatientUpdate()
        assert update.first_name is None

    def test_partial_update(self):
        update = PatientUpdate(first_name="Updated", blood_group="B+")
        assert update.first_name == "Updated"
        assert update.last_name is None

    def test_update_is_active(self):
        update = PatientUpdate(is_active=False)
        assert update.is_active is False


# ═══════════════════════════════════════════════════════════════════════════════
# PATIENT CONTACT SCHEMA
# ═══════════════════════════════════════════════════════════════════════════════


class TestPatientContactSchema:
    def test_valid_contact_minimal(self):
        contact = PatientContactCreate(
            contact_number="+919876543210",
            aadhar_number="123456789012",
        )
        assert contact.contact_number == "+919876543210"

    def test_valid_contact_full(self):
        contact = PatientContactCreate(
            contact_number="+919876543210",
            alternate_contact_number="+919999999999",
            email="test@test.com",
            aadhar_number="123456789012",
            abha_id="ABHA123456",
        )
        assert contact.email == "test@test.com"

    def test_invalid_email(self):
        with pytest.raises(ValidationError):
            PatientContactCreate(
                contact_number="+919876543210",
                aadhar_number="123456789012",
                email="not-an-email",
            )

    def test_phone_normalization(self):
        contact = PatientContactCreate(
            contact_number="9876543210",
            aadhar_number="123456789012",
        )
        assert contact.contact_number == "+919876543210"

    def test_missing_aadhar(self):
        with pytest.raises(ValidationError):
            PatientContactCreate(contact_number="+919876543210")


# ═══════════════════════════════════════════════════════════════════════════════
# PATIENT ADDRESS SCHEMA
# ═══════════════════════════════════════════════════════════════════════════════


class TestPatientAddressSchema:
    def test_valid_address_minimal(self):
        address = PatientAddressCreate(
            address="123 Main St",
            city="Mumbai",
            state="Maharashtra",
            pincode="400001",
        )
        assert address.address_type == "residential"
        assert address.is_primary is True

    def test_valid_address_full(self):
        address = PatientAddressCreate(
            address_type="office",
            address="123 Main St",
            city="Mumbai",
            state="Maharashtra",
            pincode="400001",
            is_primary=False,
        )
        assert address.address_type == "office"
        assert address.is_primary is False

    def test_missing_required_fields(self):
        with pytest.raises(ValidationError):
            PatientAddressCreate(address="123 Main St")

    def test_missing_address_field(self):
        with pytest.raises(ValidationError):
            PatientAddressCreate(city="Mumbai", state="Maharashtra", pincode="400001")


# ═══════════════════════════════════════════════════════════════════════════════
# EMERGENCY CONTACT SCHEMA
# ═══════════════════════════════════════════════════════════════════════════════


class TestEmergencyContactSchema:
    def test_valid_emergency_contact_minimal(self):
        ec = EmergencyContactCreate(
            name="Jane Doe",
            relationship="Spouse",
            contact_number="+919876543210",
        )
        assert ec.contact_priority == 1

    def test_valid_emergency_contact_full(self):
        ec = EmergencyContactCreate(
            contact_priority=2,
            name="Jane Doe",
            relationship="Spouse",
            contact_number="+919876543210",
            alternate_number="+919876543211",
            email="jane@test.com",
        )
        assert ec.contact_priority == 2
        assert ec.alternate_number == "+919876543211"

    def test_missing_name(self):
        with pytest.raises(ValidationError):
            EmergencyContactCreate(
                relationship="Spouse", contact_number="+919876543210"
            )

    def test_missing_contact_number(self):
        with pytest.raises(ValidationError):
            EmergencyContactCreate(name="Jane Doe", relationship="Spouse")

    def test_missing_relationship(self):
        with pytest.raises(ValidationError):
            EmergencyContactCreate(name="Jane Doe", contact_number="+919876543210")


# ═══════════════════════════════════════════════════════════════════════════════
# INSURANCE SCHEMA
# ═══════════════════════════════════════════════════════════════════════════════


class TestInsuranceSchema:
    def test_valid_insurance_minimal(self):
        insurance = InsuranceCreate(
            provider="HealthCare Plus",
            policy_number="HC-12345",
        )
        assert insurance.is_primary is True
        assert insurance.is_active is True

    def test_valid_insurance_full(self):
        insurance = InsuranceCreate(
            provider="HealthCare Plus",
            policy_number="HC-12345",
            policy_holder_relationship="Self",
            coverage_amount=Decimal("1000000.00"),
            is_primary=False,
        )
        assert insurance.coverage_amount == Decimal("1000000.00")
        assert insurance.policy_holder_relationship == "Self"

    def test_missing_provider(self):
        with pytest.raises(ValidationError):
            InsuranceCreate(policy_number="HC-12345")

    def test_missing_policy_number(self):
        with pytest.raises(ValidationError):
            InsuranceCreate(provider="HealthCare Plus")


# ═══════════════════════════════════════════════════════════════════════════════
# MEDICAL PROFILE SCHEMA
# ═══════════════════════════════════════════════════════════════════════════════


class TestMedicalProfileSchema:
    def test_valid_profile_all_optional(self):
        profile = MedicalProfileCreate()
        assert profile.medical_conditions is None

    def test_valid_profile_with_json_fields(self):
        profile = MedicalProfileCreate(
            medical_conditions=["Diabetes", "Hypertension"],
            current_medications="Metformin 500mg",
        )
        assert profile.medical_conditions == ["Diabetes", "Hypertension"]


# ═══════════════════════════════════════════════════════════════════════════════
# PATIENT PREFERENCES SCHEMA
# ═══════════════════════════════════════════════════════════════════════════════


class TestPatientPreferencesSchema:
    def test_default_preferences(self):
        prefs = PatientPreferencesCreate()
        assert prefs.appointment_confirmations is True
        assert prefs.payment_received is False
        assert prefs.system_updates is False

    def test_custom_preferences(self):
        prefs = PatientPreferencesCreate(
            system_updates=True,
            email_frequency="weekly",
        )
        assert prefs.system_updates is True


# ═══════════════════════════════════════════════════════════════════════════════
# PATIENT MEDIA SCHEMA
# ═══════════════════════════════════════════════════════════════════════════════


class TestPatientMediaSchema:
    def test_valid_media_all_optional(self):
        media = PatientMediaCreate()
        assert media.photo_s3_key is None

    def test_valid_media_with_s3_key(self):
        media = PatientMediaCreate(photo_s3_key="patients/photos/test.jpg")
        assert media.photo_s3_key == "patients/photos/test.jpg"

    def test_s3_key_max_length(self):
        with pytest.raises(ValidationError):
            PatientMediaCreate(photo_s3_key="A" * 256)


# ═══════════════════════════════════════════════════════════════════════════════
# ALLERGY SCHEMA
# ═══════════════════════════════════════════════════════════════════════════════


class TestAllergySchema:
    def test_valid_allergy_minimal(self):
        allergy = AllergyCreate(
            allergen="Peanuts",
            severity=AllergySeverity.SEVERE,
        )
        assert allergy.allergen == "Peanuts"
        assert allergy.severity == AllergySeverity.SEVERE
        assert allergy.reaction is None
        assert allergy.verified_date is None
        assert allergy.notes is None

    def test_valid_allergy_full(self):
        allergy = AllergyCreate(
            allergen="Penicillin",
            severity=AllergySeverity.MODERATE,
            reaction="Rash and swelling",
            verified_date=date(2025, 6, 15),
            notes="Confirmed by allergist",
        )
        assert allergy.reaction == "Rash and swelling"
        assert allergy.verified_date == date(2025, 6, 15)
        assert allergy.notes == "Confirmed by allergist"

    def test_missing_allergen(self):
        with pytest.raises(ValidationError) as exc:
            AllergyCreate(severity=AllergySeverity.MILD)
        assert "allergen" in str(exc.value)

    def test_missing_severity(self):
        with pytest.raises(ValidationError) as exc:
            AllergyCreate(allergen="Dust")
        assert "severity" in str(exc.value)

    def test_invalid_severity(self):
        with pytest.raises(ValidationError):
            AllergyCreate(allergen="Dust", severity="Critical")

    def test_allergen_max_length(self):
        with pytest.raises(ValidationError):
            AllergyCreate(allergen="A" * 101, severity=AllergySeverity.MILD)

    def test_severity_enum_values(self):
        assert AllergySeverity.MILD.value == "Mild"
        assert AllergySeverity.MODERATE.value == "Moderate"
        assert AllergySeverity.SEVERE.value == "Severe"


# ═══════════════════════════════════════════════════════════════════════════════
# PATIENT FULL CREATE/UPDATE/RESPONSE SCHEMAS
# ═══════════════════════════════════════════════════════════════════════════════


class TestPatientFullSchemas:
    def test_full_create_minimal(self):
        patient = PatientFullCreate(
            clinic_id=uuid4(),
            first_name="John",
            last_name="Doe",
            date_of_birth=date(1990, 1, 1),
            gender=Gender.MALE,
            contact_number="+919876543210",
        )
        assert patient.contact is None
        assert patient.contact_number == "+919876543210"

    def test_full_create_with_nested(self):
        patient = PatientFullCreate(
            clinic_id=uuid4(),
            first_name="John",
            last_name="Doe",
            date_of_birth=date(1990, 1, 1),
            gender=Gender.MALE,
            contact_number="+919876543210",
            contact=PatientContactCreate(
                contact_number="+919876543210",
                aadhar_number="123456789012",
            ),
        )
        assert patient.contact.aadhar_number == "XXXXXXXX9012"  # masked at validator

    def test_full_update_empty(self):
        update = PatientFullUpdate()
        assert update.first_name is None

    def test_response_computed_name(self):
        response = PatientResponse(
            patient_id=uuid4(),
            clinic_id=uuid4(),
            first_name="John",
            last_name="Doe",
            date_of_birth=date(1990, 1, 1),
            gender=Gender.MALE,
            contact_number="+919876543210",
            is_active=True,
            created_at=datetime.now(),
            updated_at=datetime.now(),
        )
        assert response.name == "John Doe"
        assert response.version == 1


# ═══════════════════════════════════════════════════════════════════════════════
# EDGE CASES
# ═══════════════════════════════════════════════════════════════════════════════


class TestEdgeCases:
    def test_first_name_exactly_max_length(self):
        patient = PatientCreate(
            clinic_id=uuid4(),
            first_name="A" * 50,
            last_name="Doe",
            date_of_birth=date(1990, 1, 1),
            gender=Gender.MALE,
            contact_number="+919876543210",
        )
        assert len(patient.first_name) == 50

    def test_unicode_names(self):
        patient = PatientCreate(
            clinic_id=uuid4(),
            first_name="राहुल",
            last_name="शर्मा",
            date_of_birth=date(1990, 1, 1),
            gender=Gender.MALE,
            contact_number="+919876543210",
        )
        assert patient.first_name == "राहुल"

    def test_medical_conditions_nested_json(self):
        profile = MedicalProfileCreate(
            medical_conditions={
                "chronic": ["diabetes"],
                "allergies": {"food": ["peanuts"]},
            }
        )
        assert profile.medical_conditions["allergies"]["food"] == ["peanuts"]
