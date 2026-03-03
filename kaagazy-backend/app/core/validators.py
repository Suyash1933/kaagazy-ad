"""Shared validators and annotated types used across modules."""

from typing import Annotated, Optional

import phonenumbers
from phonenumbers.phonenumberutil import NumberParseException
from pydantic import AfterValidator


def validate_phone_number(v: Optional[str]) -> Optional[str]:
    """Parse and normalise a phone number to E.164 format. Defaults to India (IN)."""
    if not v:
        return v
    try:
        parsed_number = phonenumbers.parse(v, "IN")
        if not phonenumbers.is_valid_number(parsed_number):
            raise ValueError("Invalid phone number")
        return phonenumbers.format_number(
            parsed_number, phonenumbers.PhoneNumberFormat.E164
        )
    except NumberParseException:
        raise ValueError("Invalid phone number format")


def validate_aadhar(v: str) -> str:
    """Validate that the value is exactly 12 numeric digits, then mask to protect PII.
    Only the last 4 digits are retained; the rest are replaced with X.
    """
    if not v.isdigit() or len(v) != 12:
        raise ValueError("Aadhar number must be a 12-digit numeric string")
    return "XXXXXXXX" + v[-4:]


PhoneNumber = Annotated[str, AfterValidator(validate_phone_number)]
AadharNumber = Annotated[str, AfterValidator(validate_aadhar)]
