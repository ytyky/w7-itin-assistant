"""Input validation utilities for W-7 ITIN application data."""

import re
from datetime import datetime
from typing import Optional, Tuple

from config import US_STATES, TREATY_COUNTRIES


def validate_date(date_str: str, field_name: str = "Date") -> Tuple[bool, str]:
    """Validate date in MM/DD/YYYY format. Returns (is_valid, error_message)."""
    if not date_str:
        return False, f"{field_name} is required."
    pattern = r"^\d{2}/\d{2}/\d{4}$"
    if not re.match(pattern, date_str):
        return False, f"{field_name} must be in MM/DD/YYYY format (e.g., 01/15/2024)."
    try:
        parsed = datetime.strptime(date_str, "%m/%d/%Y")
        if parsed.year < 1900 or parsed.year > 2100:
            return False, f"{field_name} year must be between 1900 and 2100."
        return True, ""
    except ValueError:
        return False, f"{field_name} is not a valid date."


def validate_name(name: str, field_name: str = "Name", required: bool = True) -> Tuple[bool, str]:
    """Validate a name field. Returns (is_valid, error_message)."""
    if not name:
        if required:
            return False, f"{field_name} is required."
        return True, ""
    if len(name) < 1:
        return False, f"{field_name} must be at least 1 character."
    if len(name) > 50:
        return False, f"{field_name} must be 50 characters or less."
    if not re.match(r"^[A-Za-z\s\-\.']+$", name):
        return False, f"{field_name} may only contain letters, spaces, hyphens, apostrophes, and periods."
    return True, ""


def validate_visa_type(visa_type: str) -> Tuple[bool, str]:
    """Validate B visa type. Returns (is_valid, error_message)."""
    if not visa_type:
        return False, "Visa type is required."
    normalized = visa_type.upper().strip()
    if normalized in ("B-1", "B1", "B-2", "B2", "B-1/B-2", "B1/B2"):
        return True, ""
    return False, "Visa type must be B-1 or B-2 (or B-1/B-2)."


def normalize_visa_type(visa_type: str) -> str:
    """Normalize visa type to standard format."""
    normalized = visa_type.upper().strip()
    if normalized in ("B1", "B-1"):
        return "B-1"
    if normalized in ("B2", "B-2"):
        return "B-2"
    if normalized in ("B1/B2", "B-1/B-2"):
        return "B-1/B-2"
    return visa_type


def validate_address_us(street: str, city: str, state: str, zip_code: str) -> Tuple[bool, str]:
    """Validate US address fields. Returns (is_valid, error_message)."""
    if not street:
        return False, "Street address is required."
    if not city:
        return False, "City is required."
    if not state:
        return False, "State is required."
    if state.upper() not in US_STATES:
        return False, f"'{state}' is not a valid US state abbreviation."
    if not zip_code:
        return False, "ZIP code is required."
    if not re.match(r"^\d{5}(-\d{4})?$", zip_code):
        return False, "ZIP code must be in 12345 or 12345-6789 format."
    return True, ""


def validate_address_foreign(street: str, city: str, country: str) -> Tuple[bool, str]:
    """Validate foreign address fields. Returns (is_valid, error_message)."""
    if not street:
        return False, "Street address is required."
    if not city:
        return False, "City is required."
    if not country:
        return False, "Country is required."
    return True, ""


def validate_phone(phone: str) -> Tuple[bool, str]:
    """Validate phone number. Returns (is_valid, error_message)."""
    if not phone:
        return True, ""  # Phone is optional
    cleaned = re.sub(r"[\s\-\(\)\.]", "", phone)
    if not re.match(r"^\+?\d{7,15}$", cleaned):
        return False, "Phone number format is invalid. Use digits, optionally with country code."
    return True, ""


def validate_passport_number(number: str) -> Tuple[bool, str]:
    """Validate passport number. Returns (is_valid, error_message)."""
    if not number:
        return False, "Passport/ID number is required."
    if len(number) < 4:
        return False, "Passport/ID number seems too short."
    if len(number) > 20:
        return False, "Passport/ID number seems too long."
    if not re.match(r"^[A-Za-z0-9]+$", number):
        return False, "Passport/ID number should contain only letters and digits."
    return True, ""


def validate_country(country: str, field_name: str = "Country") -> Tuple[bool, str]:
    """Validate country name. Returns (is_valid, error_message)."""
    if not country:
        return False, f"{field_name} is required."
    if len(country) < 2:
        return False, f"{field_name} name is too short."
    if not re.match(r"^[A-Za-z\s\-\,\.\']+$", country):
        return False, f"{field_name} should contain only letters and common punctuation."
    return True, ""


def is_treaty_country(country: str) -> bool:
    """Check if a country has a tax treaty with the US."""
    return country.strip().title() in TREATY_COUNTRIES or country.strip() in TREATY_COUNTRIES


def get_treaty_article(country: str) -> Optional[str]:
    """Get the default treaty article for a country."""
    normalized = country.strip().title()
    if normalized in TREATY_COUNTRIES:
        return TREATY_COUNTRIES[normalized].get("article")
    if country.strip() in TREATY_COUNTRIES:
        return TREATY_COUNTRIES[country.strip()].get("article")
    return None


def validate_itin(itin: str) -> Tuple[bool, str]:
    """Validate ITIN format (9XX-XX-XXXX). Returns (is_valid, error_message)."""
    if not itin:
        return True, ""  # Optional field
    cleaned = itin.replace("-", "").replace(" ", "")
    if not re.match(r"^9\d{8}$", cleaned):
        return False, "ITIN must start with 9 and be 9 digits (format: 9XX-XX-XXXX)."
    return True, ""


def validate_gender(gender: str) -> Tuple[bool, str]:
    """Validate gender field. Returns (is_valid, error_message)."""
    if not gender:
        return False, "Gender is required for the W-7 form."
    if gender.capitalize() not in ("Male", "Female"):
        return False, "Gender must be 'Male' or 'Female' (as required by IRS Form W-7)."
    return True, ""
