"""Data models for W-7 ITIN application."""

from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Optional
import json


class FilingScenario(Enum):
    """Common filing scenarios for B visa holders applying for ITIN."""
    HONORARIUM_TREATY = "honorarium_treaty"
    BANK_INTEREST = "bank_interest"
    PASSIVE_INCOME = "passive_income"
    TAX_RETURN_FILING = "tax_return_filing"
    OTHER = "other"

    @property
    def description(self) -> str:
        descriptions = {
            self.HONORARIUM_TREATY: "Received honorarium/compensation and claiming tax treaty benefits",
            self.BANK_INTEREST: "Bank requires ITIN for interest reporting on US bank account",
            self.PASSIVE_INCOME: "Third-party withholding/reporting on passive income",
            self.TAX_RETURN_FILING: "Filing a US federal tax return (Form 1040-NR)",
            self.OTHER: "Other reason for ITIN application",
        }
        return descriptions[self]


@dataclass
class Address:
    """Mailing address."""
    street: str = ""
    apt: str = ""
    city: str = ""
    state: str = ""
    zip_code: str = ""
    country: str = ""

    def is_complete(self) -> bool:
        return bool(self.street and self.city)

    def format_oneline(self) -> str:
        parts = [self.street]
        if self.apt:
            parts.append(f"Apt {self.apt}")
        parts.append(f"{self.city}, {self.state} {self.zip_code}".strip())
        if self.country and self.country.upper() not in ("US", "USA", "UNITED STATES"):
            parts.append(self.country)
        return ", ".join(parts)

    def format_multiline(self) -> str:
        lines = [self.street]
        if self.apt:
            lines[0] += f", Apt {self.apt}"
        city_line = self.city
        if self.state:
            city_line += f", {self.state}"
        if self.zip_code:
            city_line += f" {self.zip_code}"
        lines.append(city_line)
        if self.country and self.country.upper() not in ("US", "USA", "UNITED STATES"):
            lines.append(self.country)
        return "\n".join(lines)


@dataclass
class ApplicantInfo:
    """All information needed for a W-7 ITIN application."""

    # Personal information (Line 1a)
    first_name: str = ""
    middle_name: str = ""
    last_name: str = ""

    # Birth name if different (Line 2)
    birth_first_name: str = ""
    birth_middle_name: str = ""
    birth_last_name: str = ""

    # Birth information (Line 3)
    dob: str = ""  # MM/DD/YYYY
    birth_city: str = ""
    birth_country: str = ""

    # Gender and citizenship (Line 4)
    gender: str = ""  # Male or Female
    citizenship: str = ""

    # Foreign tax ID (Line 5)
    foreign_tax_id: str = ""

    # US address (Line 6)
    us_address: Address = field(default_factory=Address)

    # Foreign address (Line 7)
    foreign_address: Address = field(default_factory=Address)

    # Visa information
    visa_type: str = ""  # B-1 or B-2
    visa_number: str = ""
    visa_expiration: str = ""  # MM/DD/YYYY
    entry_date: str = ""  # MM/DD/YYYY

    # ID document information
    id_type: str = "Passport"
    id_number: str = ""
    id_issuing_country: str = ""
    id_expiration: str = ""  # MM/DD/YYYY

    # Previous ITIN
    has_previous_itin: bool = False
    previous_itin: str = ""

    # Filing reason
    reason_box: str = ""  # a through h
    exception_number: str = ""  # 1-5, with optional sub (e.g., "2a")
    treaty_country: str = ""
    treaty_article: str = ""

    # Filing scenario (our internal classification)
    scenario: Optional[FilingScenario] = None

    # Contact and signature
    phone: str = ""
    signature_date: str = ""

    @property
    def full_name(self) -> str:
        parts = [self.first_name, self.middle_name, self.last_name]
        return " ".join(p for p in parts if p)

    def to_dict(self) -> dict:
        data = asdict(self)
        if self.scenario:
            data["scenario"] = self.scenario.value
        return data

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent)

    @classmethod
    def from_dict(cls, data: dict) -> "ApplicantInfo":
        # Handle nested Address objects
        if "us_address" in data and isinstance(data["us_address"], dict):
            data["us_address"] = Address(**data["us_address"])
        if "foreign_address" in data and isinstance(data["foreign_address"], dict):
            data["foreign_address"] = Address(**data["foreign_address"])
        # Handle scenario enum
        if "scenario" in data and data["scenario"]:
            if isinstance(data["scenario"], str):
                data["scenario"] = FilingScenario(data["scenario"])
        return cls(**data)

    @classmethod
    def from_json(cls, json_str: str) -> "ApplicantInfo":
        return cls.from_dict(json.loads(json_str))

    @classmethod
    def from_json_file(cls, filepath: str) -> "ApplicantInfo":
        with open(filepath, "r") as f:
            return cls.from_dict(json.load(f))

    def save_json(self, filepath: str) -> None:
        with open(filepath, "w") as f:
            json.dump(self.to_dict(), f, indent=2)
