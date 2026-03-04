"""Cover letter generator for W-7 ITIN application."""

from datetime import datetime
from pathlib import Path
from typing import Optional

from models import ApplicantInfo, FilingScenario
from config import IRS_ITIN_ADDRESS_FORMATTED, EXCEPTIONS


OUTPUT_DIR = Path(__file__).parent / "output"


def _exception_description(exception_number: str) -> str:
    """Return a human-readable description of the exception."""
    if not exception_number:
        return ""
    base = exception_number.rstrip("abcd")
    sub = exception_number[len(base):]
    try:
        exc = EXCEPTIONS[int(base)]
    except (KeyError, ValueError):
        return f"Exception {exception_number}"

    if "sub" in exc and sub:
        sub_desc = exc["sub"].get(sub, "")
        return f"Exception {exception_number} — {sub_desc}"
    return f"Exception {exception_number} — {exc.get('name', '')}: {exc.get('description', '')}"


def build_cover_letter_text(info: ApplicantInfo) -> str:
    """Build the full text of the cover letter."""
    today = datetime.strptime(info.signature_date, "%m/%d/%Y").strftime("%B %d, %Y") \
        if info.signature_date else datetime.today().strftime("%B %d, %Y")

    applicant_address = info.us_address.format_multiline() \
        if info.us_address.is_complete() else info.foreign_address.format_multiline()

    # Reason description
    scenario_desc = info.scenario.description if info.scenario else "obtain an Individual Taxpayer Identification Number"

    # Exception clause
    exception_clause = ""
    if info.exception_number:
        exc_desc = _exception_description(info.exception_number)
        exception_clause = f"\n\nThis application is submitted under {exc_desc}."

    # Treaty clause
    treaty_clause = ""
    if info.treaty_country and info.treaty_article:
        treaty_clause = (
            f"\n\nAs a citizen of {info.treaty_country}, I am eligible to claim benefits "
            f"under the US–{info.treaty_country} Income Tax Treaty, Article {info.treaty_article}."
        )
    elif info.treaty_country:
        treaty_clause = (
            f"\n\nAs a citizen of {info.treaty_country}, I am claiming applicable "
            f"tax treaty benefits with the United States."
        )

    # Attachments
    attachments = _build_attachments_list(info)
    attachments_text = "\n".join(f"  {i+1}. {item}" for i, item in enumerate(attachments))

    # Tax return note
    tax_return_note = ""
    if info.scenario == FilingScenario.TAX_RETURN_FILING:
        tax_return_note = (
            "\n\nEnclosed with this package is a completed Form 1040-NR "
            "(US Nonresident Alien Income Tax Return), as required when "
            "submitting Form W-7 under reason box (b)."
        )

    letter = f"""{applicant_address}

{today}

{IRS_ITIN_ADDRESS_FORMATTED}

Re: Application for Individual Taxpayer Identification Number (ITIN)
    Form W-7, Reason Box ({info.reason_box or 'h'})

Dear IRS ITIN Operations Officer,

I am writing to submit my application for an Individual Taxpayer Identification Number (ITIN) pursuant to Internal Revenue Code Section 6109 and the accompanying IRS Form W-7 (Application for IRS Individual Taxpayer Identification Number, Rev. December 2024).

APPLICANT INFORMATION

  Full Name:          {info.full_name}
  Date of Birth:      {info.dob}
  Country of Birth:   {info.birth_country}
  Citizenship:        {info.citizenship}
  Visa Type:          {info.visa_type}
  US Entry Date:      {info.entry_date}

PURPOSE OF APPLICATION

I am a nonresident alien currently present in the United States on a {info.visa_type} visa. I am applying for an ITIN in order to {scenario_desc}.{exception_clause}{treaty_clause}{tax_return_note}

As a nonresident alien on a {info.visa_type} (visitor) visa, I am subject to the applicable provisions of the Internal Revenue Code governing nonresident aliens and hereby certify that the information provided in the enclosed Form W-7 is true, correct, and complete.

ENCLOSED DOCUMENTS

{attachments_text}

Please contact me at {info.phone or 'the address above'} if any additional information or documentation is required to process this application.

Thank you for your attention to this matter.

Respectfully,


_________________________________
{info.full_name}
{info.visa_type} Visa Holder
Date: {today}


Note: If you need to return documents or correspond about this application, please use the address shown at the top of this letter.
"""
    return letter


def _build_attachments_list(info: ApplicantInfo) -> list:
    """Build the list of enclosed documents for the cover letter."""
    attachments = [
        "IRS Form W-7 (Application for IRS Individual Taxpayer Identification Number), completed and signed",
    ]

    # ID document
    if info.id_type == "Passport":
        attachments.append(
            f"Passport — certified copy or original "
            f"(Country: {info.id_issuing_country}, Number: {info.id_number}, "
            f"Expires: {info.id_expiration})"
        )
    else:
        attachments.append(
            f"Government-issued photo ID — {info.id_type} "
            f"(Country: {info.id_issuing_country}, Number: {info.id_number})"
        )

    # Scenario-specific attachments
    if info.scenario == FilingScenario.TAX_RETURN_FILING:
        attachments.append("Form 1040-NR (US Nonresident Alien Income Tax Return), completed")

    if info.scenario == FilingScenario.HONORARIUM_TREATY:
        attachments.append("Form 8233 (Exemption from Withholding on Compensation for Independent Personal Services), if applicable")
        attachments.append(
            f"Copy of payment documentation (letter from payer confirming amount and character of payment)"
        )

    if info.scenario == FilingScenario.BANK_INTEREST:
        attachments.append("Letter from financial institution on official letterhead confirming ITIN requirement for account reporting")

    if info.scenario in (FilingScenario.PASSIVE_INCOME,):
        attachments.append("Documentation from withholding agent confirming nature of passive income")

    if info.treaty_country:
        attachments.append(f"Reference to US–{info.treaty_country} Income Tax Treaty, Article {info.treaty_article or '(see treaty)'}")

    return attachments


def generate_cover_letter(info: ApplicantInfo, output_dir: Optional[Path] = None) -> Path:
    """Generate the cover letter and save as a text file. Returns the output path."""
    if output_dir is None:
        output_dir = OUTPUT_DIR
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    text = build_cover_letter_text(info)
    output_path = output_dir / "cover_letter.txt"

    with open(output_path, "w") as f:
        f.write(text)

    return output_path
