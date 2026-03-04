"""Interactive CLI questionnaire for collecting W-7 applicant data."""

import sys
from typing import Optional, Callable
from datetime import datetime

from models import ApplicantInfo, Address, FilingScenario
from validators import (
    validate_date, validate_name, validate_visa_type, normalize_visa_type,
    validate_address_us, validate_address_foreign, validate_phone,
    validate_passport_number, validate_country, validate_itin,
    validate_gender, is_treaty_country, get_treaty_article,
)
from config import TREATY_COUNTRIES, EXCEPTIONS, REASON_BOXES


# ── Terminal helpers ──────────────────────────────────────────────────────────

def _color(text: str, code: str) -> str:
    return f"\033[{code}m{text}\033[0m"

def bold(text: str) -> str: return _color(text, "1")
def cyan(text: str) -> str: return _color(text, "36")
def green(text: str) -> str: return _color(text, "32")
def yellow(text: str) -> str: return _color(text, "33")
def red(text: str) -> str: return _color(text, "31")
def dim(text: str) -> str: return _color(text, "2")


def section_header(title: str) -> None:
    print(f"\n{bold(cyan('─' * 60))}")
    print(f"  {bold(title)}")
    print(f"{bold(cyan('─' * 60))}")


def prompt(
    question: str,
    default: str = "",
    validator: Optional[Callable[[str], tuple[bool, str]]] = None,
    hint: str = "",
    required: bool = True,
) -> str:
    """Prompt the user for input with optional validation and default value."""
    display_default = f" [{dim(default)}]" if default else ""
    display_hint = f"\n  {dim(hint)}" if hint else ""
    while True:
        print(f"\n{question}{display_default}{display_hint}")
        try:
            raw = input("  > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nAborted.")
            sys.exit(0)

        value = raw if raw else default

        if not value and required:
            print(f"  {red('This field is required.')}")
            continue

        if not value and not required:
            return ""

        if validator:
            ok, msg = validator(value)
            if not ok:
                print(f"  {red(msg)}")
                continue

        return value


def choose(question: str, options: list[str], default_index: int = 0) -> str:
    """Present a numbered menu and return the selected option string."""
    print(f"\n{question}")
    for i, opt in enumerate(options, 1):
        marker = green("▶") if i - 1 == default_index else " "
        print(f"  {marker} {bold(str(i))}) {opt}")
    while True:
        try:
            raw = input("  Enter number > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nAborted.")
            sys.exit(0)
        if not raw:
            return options[default_index]
        try:
            idx = int(raw) - 1
            if 0 <= idx < len(options):
                return options[idx]
        except ValueError:
            pass
        print(f"  {red(f'Please enter a number between 1 and {len(options)}.')}")


def yes_no(question: str, default: bool = False) -> bool:
    """Ask a yes/no question."""
    hint = "[Y/n]" if default else "[y/N]"
    print(f"\n{question} {dim(hint)}")
    try:
        raw = input("  > ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print("\nAborted.")
        sys.exit(0)
    if not raw:
        return default
    return raw in ("y", "yes")


# ── Section collectors ────────────────────────────────────────────────────────

def collect_scenario(info: ApplicantInfo) -> None:
    """Determine why the applicant needs an ITIN (drives box/exception selection)."""
    section_header("Why Do You Need an ITIN?")
    print(dim("  Your answer determines which boxes to check on Form W-7."))

    options = [
        "Received honorarium or compensation for services and want to claim a tax treaty benefit",
        "US bank requires ITIN for interest reporting on my bank account",
        "Have other passive income (dividends, royalties) with US reporting/withholding",
        "Need to file a US federal tax return (Form 1040-NR)",
        "Other reason",
    ]
    choice = choose("What is the primary reason you need an ITIN?", options)

    if choice == options[0]:
        info.scenario = FilingScenario.HONORARIUM_TREATY
        info.reason_box = "a"  # Nonresident alien claiming treaty benefit
        info.exception_number = "2a"  # Exception 2(a): wages/honoraria
        print(f"\n  {green('→')} W-7 Box checked: {bold('(a)')} — Treaty benefit claim")
        print(f"  {green('→')} Exception: {bold('2(a)')} — Wages, salary, compensation, honoraria")

    elif choice == options[1]:
        info.scenario = FilingScenario.BANK_INTEREST
        info.reason_box = "h"
        info.exception_number = "1"
        print(f"\n  {green('→')} W-7 Box checked: {bold('(h)')} — Other (Exception 1)")
        print(f"  {green('→')} Exception: {bold('1')} — Third-party withholding on passive income")
        print(f"  {dim('    Note: Bank deposit interest is generally tax-exempt for nonresident aliens')}")
        print(f"  {dim('    under IRC §871(i), but banks may still require an ITIN for reporting.')}")

    elif choice == options[2]:
        info.scenario = FilingScenario.PASSIVE_INCOME
        info.reason_box = "h"
        info.exception_number = "1"
        print(f"\n  {green('→')} W-7 Box checked: {bold('(h)')} — Other (Exception 1)")
        print(f"  {green('→')} Exception: {bold('1')} — Third-party withholding on passive income")

    elif choice == options[3]:
        info.scenario = FilingScenario.TAX_RETURN_FILING
        info.reason_box = "b"
        print(f"\n  {green('→')} W-7 Box checked: {bold('(b)')} — Nonresident alien filing US tax return")
        print(f"  {yellow('  Note:')} You must attach a completed Form 1040-NR with your W-7.")

    else:
        info.scenario = FilingScenario.OTHER
        info.reason_box = "h"
        boxes_display = [f"({k}) {v}" for k, v in REASON_BOXES.items()]
        box_choice = choose("Which W-7 box best describes your situation?", boxes_display)
        info.reason_box = box_choice[1]  # Extract the letter


def collect_treaty_info(info: ApplicantInfo) -> None:
    """Collect treaty country and article if applicable."""
    if info.scenario not in (FilingScenario.HONORARIUM_TREATY,):
        return

    section_header("Tax Treaty Information")
    print(dim("  The US has tax treaties with many countries. If your country has a treaty,\n"
              "  you may be able to reduce or eliminate US tax on your income."))

    treaty_countries_sorted = sorted(TREATY_COUNTRIES.keys())
    print(f"\n  {dim('Common treaty countries:')} {', '.join(treaty_countries_sorted[:10])}, ...")

    country = prompt(
        "What is your country of citizenship/residence for treaty purposes?",
        validator=lambda c: validate_country(c, "Treaty country"),
        hint="Enter the full country name (e.g., 'Germany', 'Japan', 'India')",
    )
    info.treaty_country = country

    if is_treaty_country(country):
        default_article = get_treaty_article(country)
        print(f"  {green('✓')} {country} has a US tax treaty.")
        if default_article:
            print(f"  {dim(f'Typical treaty article for services/honoraria: Article {default_article}')}")
        info.treaty_article = prompt(
            "Which treaty article covers your income?",
            default=default_article or "",
            hint="Usually Article 14 (Independent Personal Services) or Article 15 (Dependent Services)",
            required=False,
        ) or default_article or ""
    else:
        print(f"  {yellow('⚠')} {country} may not have a comprehensive US tax treaty.")
        print(f"  {dim('    Please verify at: https://www.irs.gov/businesses/international-businesses/united-states-income-tax-treaties-a-to-z')}")
        info.treaty_article = prompt(
            "Treaty article number (if applicable):",
            required=False,
            hint="Leave blank if unsure",
        )


def collect_personal_info(info: ApplicantInfo) -> None:
    """Collect personal name and birth information."""
    section_header("Personal Information")

    info.first_name = prompt(
        "First (given) name:",
        validator=lambda n: validate_name(n, "First name"),
    )
    info.middle_name = prompt(
        "Middle name:",
        validator=lambda n: validate_name(n, "Middle name", required=False),
        required=False,
    )
    info.last_name = prompt(
        "Last (family/surname) name:",
        validator=lambda n: validate_name(n, "Last name"),
    )

    print(f"\n  {dim('If your name has changed since birth (e.g., due to marriage), enter your birth name below.')}")
    if yes_no("Do you have a different birth name (maiden name, previous legal name)?", default=False):
        info.birth_first_name = prompt(
            "Birth first name:",
            validator=lambda n: validate_name(n, "Birth first name"),
        )
        info.birth_middle_name = prompt(
            "Birth middle name:",
            validator=lambda n: validate_name(n, "Birth middle name", required=False),
            required=False,
        )
        info.birth_last_name = prompt(
            "Birth last name:",
            validator=lambda n: validate_name(n, "Birth last name"),
        )

    info.dob = prompt(
        "Date of birth:",
        hint="Format: MM/DD/YYYY (e.g., 03/15/1985)",
        validator=lambda d: validate_date(d, "Date of birth"),
    )
    info.birth_city = prompt(
        "City and state/province of birth:",
        hint="e.g., 'London' or 'Tokyo, Kanto'",
        validator=lambda c: validate_name(c, "Birth city", required=True),
    )
    info.birth_country = prompt(
        "Country of birth:",
        validator=lambda c: validate_country(c, "Country of birth"),
    )

    gender_choice = choose(
        "Gender (as required by IRS Form W-7):",
        ["Male", "Female"],
    )
    info.gender = gender_choice

    info.citizenship = prompt(
        "Country of citizenship:",
        default=info.birth_country,
        validator=lambda c: validate_country(c, "Country of citizenship"),
    )

    info.foreign_tax_id = prompt(
        "Foreign tax identification number (TIN) from your home country:",
        required=False,
        hint="Leave blank if your country does not issue TINs or you don't have one",
    )


def collect_visa_info(info: ApplicantInfo) -> None:
    """Collect B visa details."""
    section_header("US Visa Information")

    info.visa_type = normalize_visa_type(prompt(
        "Visa type:",
        default="B-2",
        hint="Enter B-1, B-2, or B-1/B-2",
        validator=validate_visa_type,
    ))
    info.visa_number = prompt(
        "Visa number (foil number):",
        hint="8-character alphanumeric code printed on the visa (e.g., 'A0012345')",
        validator=lambda n: validate_passport_number(n),
        required=False,
    )
    info.visa_expiration = prompt(
        "Visa expiration date:",
        hint="MM/DD/YYYY",
        validator=lambda d: validate_date(d, "Visa expiration date"),
        required=False,
    )
    info.entry_date = prompt(
        "Most recent US entry date:",
        hint="MM/DD/YYYY — date you last entered the US on this visa",
        validator=lambda d: validate_date(d, "Entry date"),
    )


def collect_id_document(info: ApplicantInfo) -> None:
    """Collect identification document information."""
    section_header("Identification Document")
    print(dim("  A valid passport is the only document that can serve as a standalone ID\n"
              "  for ITIN applications. If submitting by mail, send a certified copy or\n"
              "  work with a Certifying Acceptance Agent (CAA) to avoid mailing the original."))

    doc_options = [
        "Passport (recommended — only standalone document accepted)",
        "Other government-issued photo ID",
    ]
    doc_choice = choose("Primary identification document:", doc_options)

    if "Passport" in doc_choice:
        info.id_type = "Passport"
    else:
        info.id_type = prompt(
            "Document type:",
            hint="e.g., National ID Card, Driver's License",
        )

    info.id_issuing_country = prompt(
        "Country that issued the document:",
        default=info.citizenship or info.birth_country,
        validator=lambda c: validate_country(c, "Issuing country"),
    )
    info.id_number = prompt(
        f"{'Passport' if info.id_type == 'Passport' else 'Document'} number:",
        validator=validate_passport_number,
    )
    info.id_expiration = prompt(
        f"{'Passport' if info.id_type == 'Passport' else 'Document'} expiration date:",
        hint="MM/DD/YYYY",
        validator=lambda d: validate_date(d, "Document expiration date"),
    )


def collect_addresses(info: ApplicantInfo) -> None:
    """Collect US and foreign address information."""
    section_header("Address Information")

    # US address
    print(f"\n  {bold('US Address')} {dim('(where you are currently staying in the US)')}")
    us_street = prompt("Street address:", hint="e.g., 123 Main St")
    us_apt = prompt("Apt/Suite/Room number:", required=False)
    us_city = prompt("City:")
    us_state = prompt(
        "State:",
        hint="2-letter abbreviation (e.g., NY, CA)",
        validator=lambda s: (True, "") if s.upper() in __import__("config").US_STATES
                             else (False, f"'{s}' is not a valid US state abbreviation."),
    )
    us_zip = prompt(
        "ZIP code:",
        hint="5-digit ZIP (e.g., 10001)",
        validator=lambda z: (True, "") if __import__("re").match(r"^\d{5}(-\d{4})?$", z)
                             else (False, "ZIP code must be in 12345 or 12345-6789 format."),
    )
    info.us_address = Address(
        street=us_street, apt=us_apt, city=us_city,
        state=us_state.upper(), zip_code=us_zip, country="US",
    )

    # Foreign address
    print(f"\n  {bold('Foreign Address')} {dim('(your permanent address outside the US)')}")
    fo_street = prompt("Street address:", hint="e.g., 10 Downing Street")
    fo_city = prompt("City:")
    fo_state = prompt("State/Province:", required=False)
    fo_zip = prompt("Postal code:", required=False)
    fo_country = prompt(
        "Country:",
        default=info.citizenship or info.birth_country,
        validator=lambda c: validate_country(c, "Country"),
    )
    info.foreign_address = Address(
        street=fo_street, city=fo_city, state=fo_state,
        zip_code=fo_zip, country=fo_country,
    )


def collect_previous_itin(info: ApplicantInfo) -> None:
    """Ask about previous ITIN."""
    section_header("Previous ITIN")
    if yes_no("Have you previously applied for or received an ITIN?", default=False):
        info.has_previous_itin = True
        info.previous_itin = prompt(
            "Previous ITIN (if received):",
            hint="Format: 9XX-XX-XXXX",
            validator=validate_itin,
            required=False,
        )


def collect_contact_info(info: ApplicantInfo) -> None:
    """Collect phone number and signature date."""
    section_header("Contact & Signature")

    info.phone = prompt(
        "Phone number (optional):",
        required=False,
        hint="Include country code for non-US numbers (e.g., +1-555-123-4567)",
        validator=validate_phone,
    )
    today = datetime.today().strftime("%m/%d/%Y")
    info.signature_date = prompt(
        "Signature date:",
        default=today,
        hint="MM/DD/YYYY — typically today's date",
        validator=lambda d: validate_date(d, "Signature date"),
    )


def review_and_confirm(info: ApplicantInfo) -> bool:
    """Show a summary and ask for confirmation."""
    section_header("Review Your Information")

    rows = [
        ("Name", info.full_name),
        ("Date of Birth", info.dob),
        ("Birth City/Country", f"{info.birth_city}, {info.birth_country}"),
        ("Gender", info.gender),
        ("Citizenship", info.citizenship),
        ("Visa Type", info.visa_type),
        ("Entry Date", info.entry_date),
        ("ID Document", f"{info.id_type} #{info.id_number} (expires {info.id_expiration})"),
        ("US Address", info.us_address.format_oneline()),
        ("Foreign Address", info.foreign_address.format_multiline().replace("\n", " | ")),
        ("Scenario", info.scenario.description if info.scenario else "Not set"),
        ("W-7 Box", f"({info.reason_box})" if info.reason_box else "Not set"),
    ]
    if info.exception_number:
        rows.append(("Exception", info.exception_number))
    if info.treaty_country:
        rows.append(("Treaty Country", info.treaty_country))
    if info.treaty_article:
        rows.append(("Treaty Article", info.treaty_article))
    if info.previous_itin:
        rows.append(("Previous ITIN", info.previous_itin))
    rows.append(("Signature Date", info.signature_date))

    col_width = max(len(r[0]) for r in rows) + 2
    for label, value in rows:
        print(f"  {bold(label.ljust(col_width))} {value}")

    print()
    return yes_no("Does everything look correct? Proceed with generating documents?", default=True)


# ── Main questionnaire runner ─────────────────────────────────────────────────

def run_questionnaire() -> ApplicantInfo:
    """Run the full interactive questionnaire and return completed ApplicantInfo."""
    print(f"\n{bold(cyan('═' * 60))}")
    print(f"  {bold('IRS Form W-7 — ITIN Application Assistant')}")
    print(f"  {dim('For B Visa Holders (Nonresident Aliens)')}")
    print(f"{bold(cyan('═' * 60))}")
    print(f"\n  {dim('This tool helps you prepare Form W-7 (Application for IRS')}")
    print(f"  {dim('Individual Taxpayer Identification Number).')}")
    print(f"  {dim('Answer each question carefully. Press Enter to accept a default value.')}")
    print(f"  {yellow('  ⚠  This tool is for informational purposes only.')}")
    print(f"  {yellow('     Consult a tax professional or Certifying Acceptance Agent')}")
    print(f"  {yellow('     (CAA) for advice specific to your situation.')}")

    info = ApplicantInfo()

    # Collect data in logical order
    collect_scenario(info)
    collect_treaty_info(info)
    collect_personal_info(info)
    collect_visa_info(info)
    collect_id_document(info)
    collect_addresses(info)
    collect_previous_itin(info)
    collect_contact_info(info)

    # Review loop
    while True:
        confirmed = review_and_confirm(info)
        if confirmed:
            break
        # Allow editing
        edit_options = [
            "Personal information (name, DOB, birth place, gender)",
            "Visa and entry information",
            "ID document",
            "Addresses",
            "Filing scenario and treaty info",
            "Contact info and signature date",
            "Quit without saving",
        ]
        section = choose("Which section would you like to edit?", edit_options)
        if "Personal" in section:
            collect_personal_info(info)
        elif "Visa" in section:
            collect_visa_info(info)
        elif "ID" in section:
            collect_id_document(info)
        elif "Address" in section:
            collect_addresses(info)
        elif "Filing" in section:
            collect_scenario(info)
            collect_treaty_info(info)
        elif "Contact" in section:
            collect_contact_info(info)
        else:
            print("\nExiting without saving.")
            sys.exit(0)

    print(f"\n  {green('✓')} Information collected successfully.")
    return info
