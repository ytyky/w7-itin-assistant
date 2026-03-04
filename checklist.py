"""Document checklist generator for W-7 ITIN application."""

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from models import ApplicantInfo, FilingScenario
from config import IRS_ITIN_ADDRESS_FORMATTED, IRS_ITIN_PRIVATE_DELIVERY_ADDRESS


OUTPUT_DIR = Path(__file__).parent / "output"


@dataclass
class ChecklistItem:
    description: str
    required: bool
    note: str = ""
    checked: bool = False

    @property
    def status_mark(self) -> str:
        if self.checked:
            return "[X]"
        return "[R]" if self.required else "[ ]"

    @property
    def status_label(self) -> str:
        return "REQUIRED" if self.required else "Recommended"


def build_checklist(info: ApplicantInfo) -> list[ChecklistItem]:
    """Build the document checklist based on the applicant's scenario."""
    items: list[ChecklistItem] = []

    # Always required
    items.append(ChecklistItem(
        description="IRS Form W-7 — completed, dated, and signed",
        required=True,
        note="Use the December 2024 revision. Sign in black ink.",
    ))

    # Identification
    if info.id_type == "Passport":
        items.append(ChecklistItem(
            description=(
                f"Passport — {info.id_issuing_country}, "
                f"No. {info.id_number}, Expires {info.id_expiration}"
            ),
            required=True,
            note=(
                "Original OR a notarized/certified copy issued by the passport agency. "
                "A photocopy is NOT acceptable unless certified. Working with a Certifying "
                "Acceptance Agent (CAA) allows you to avoid mailing the original."
            ),
        ))
    else:
        items.append(ChecklistItem(
            description=f"{info.id_type} — {info.id_issuing_country}, No. {info.id_number}",
            required=True,
            note=(
                "A non-passport ID alone is usually not sufficient. Consider including "
                "your passport as well, or consult a Certifying Acceptance Agent."
            ),
        ))
        items.append(ChecklistItem(
            description="Passport (strongly recommended as a second ID document)",
            required=False,
            note="Adding a passport alongside another ID strengthens your application.",
        ))

    # Tax return filing
    if info.scenario == FilingScenario.TAX_RETURN_FILING:
        items.append(ChecklistItem(
            description="Form 1040-NR (US Nonresident Alien Income Tax Return)",
            required=True,
            note=(
                "Must be attached to Form W-7 when applying under Box (b). "
                "Do not file the tax return separately."
            ),
        ))

    # Honorarium / treaty benefits
    if info.scenario == FilingScenario.HONORARIUM_TREATY:
        items.append(ChecklistItem(
            description="Form 8233 — Exemption from Withholding on Compensation for Independent Personal Services",
            required=True,
            note=(
                "Submit Form 8233 to the withholding agent (the payor), not the IRS directly, "
                "before payment. Include a copy with the W-7 application if the withholding agent "
                "has already withheld tax."
            ),
        ))
        items.append(ChecklistItem(
            description="Letter from payor/employer on official letterhead",
            required=True,
            note=(
                "Must state: your name, amount of compensation, date(s) of payment, "
                "and that the income qualifies for treaty benefits."
            ),
        ))
        if info.treaty_country:
            items.append(ChecklistItem(
                description=(
                    f"Reference to US–{info.treaty_country} Income Tax Treaty, "
                    f"Article {info.treaty_article or '(confirm article)'}"
                ),
                required=True,
                note="Cite the specific treaty article on Form W-7 in the box next to reason (a).",
            ))

    # Bank interest reporting (Exception 1)
    if info.scenario == FilingScenario.BANK_INTEREST:
        items.append(ChecklistItem(
            description="Letter from the financial institution (bank) on official letterhead",
            required=True,
            note=(
                "The letter must: (1) be on the bank's official letterhead, "
                "(2) state that an ITIN is required for US tax reporting purposes, "
                "(3) include your name and account information."
            ),
        ))

    # Passive income withholding (Exception 1 — other)
    if info.scenario == FilingScenario.PASSIVE_INCOME:
        items.append(ChecklistItem(
            description="Documentation from withholding agent confirming passive income and ITIN requirement",
            required=True,
            note=(
                "A letter from the withholding agent on official letterhead, identifying "
                "the nature of the income and why an ITIN is required."
            ),
        ))

    # Always recommended
    items.append(ChecklistItem(
        description="Cover letter addressed to IRS ITIN Operation",
        required=False,
        note="Not required but strongly recommended. Explains the purpose and lists enclosed documents.",
    ))
    items.append(ChecklistItem(
        description="Copy of your Form W-8BEN (if provided to a withholding agent)",
        required=False,
        note="Keep for your records; the withholding agent retains the original.",
    ))
    items.append(ChecklistItem(
        description="Prepaid self-addressed return envelope",
        required=False,
        note=(
            "Not required but helps ensure your original documents are returned quickly. "
            "IRS processing may take 7–11 weeks."
        ),
    ))

    return items


def _bold(text: str) -> str:
    return f"\033[1m{text}\033[0m"

def _green(text: str) -> str:
    return f"\033[32m{text}\033[0m"

def _yellow(text: str) -> str:
    return f"\033[33m{text}\033[0m"

def _dim(text: str) -> str:
    return f"\033[2m{text}\033[0m"


def print_checklist(info: ApplicantInfo) -> None:
    """Print the checklist to the terminal."""
    items = build_checklist(info)
    required = [i for i in items if i.required]
    recommended = [i for i in items if not i.required]

    print(f"\n{_bold('═' * 62)}")
    print(f"  {_bold('Document Checklist — W-7 ITIN Application')}")
    print(f"  Applicant: {info.full_name}  |  Scenario: {info.scenario.description if info.scenario else 'N/A'}")
    print(f"{_bold('═' * 62)}")

    print(f"\n  {_bold(_green('REQUIRED DOCUMENTS'))}")
    for i, item in enumerate(required, 1):
        print(f"\n  {_green('[R]')} {_bold(f'{i}. {item.description}')}")
        if item.note:
            for line in item.note.split(". "):
                if line:
                    print(f"      {_dim(line.strip() + ('.' if not line.strip().endswith('.') else ''))}")

    print(f"\n  {_bold(_yellow('RECOMMENDED (NOT REQUIRED)'))}")
    for i, item in enumerate(recommended, 1):
        print(f"\n  {_yellow('[ ]')} {f'{i}. {item.description}'}")
        if item.note:
            for line in item.note.split(". "):
                if line:
                    print(f"      {_dim(line.strip() + ('.' if not line.strip().endswith('.') else ''))}")

    print(f"\n{_bold('─' * 62)}")
    print(f"  {_bold('MAILING INSTRUCTIONS')}")
    print(f"\n  Send everything in a single envelope to:\n")
    for line in IRS_ITIN_ADDRESS_FORMATTED.split("\n"):
        print(f"    {line}")
    print(f"\n  {_dim('Or via private delivery service (FedEx/UPS/DHL):')}")
    for line in IRS_ITIN_PRIVATE_DELIVERY_ADDRESS.split("\n"):
        print(f"    {_dim(line)}")
    print(f"\n  {_dim('Processing time: 7–11 weeks (longer during peak filing season)')}")
    print(f"  {_dim('Expedited if submitting in person at an IRS Taxpayer Assistance Center (TAC)')}")
    print(f"{_bold('═' * 62)}\n")


def generate_checklist_file(info: ApplicantInfo, output_dir: Optional[Path] = None) -> Path:
    """Generate the checklist and save as a text file. Returns output path."""
    if output_dir is None:
        output_dir = OUTPUT_DIR
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    items = build_checklist(info)
    required = [i for i in items if i.required]
    recommended = [i for i in items if not i.required]

    lines = [
        "DOCUMENT CHECKLIST — IRS FORM W-7 ITIN APPLICATION",
        "=" * 60,
        f"Applicant: {info.full_name}",
        f"Scenario:  {info.scenario.description if info.scenario else 'N/A'}",
        f"W-7 Box:   ({info.reason_box})" + (f", Exception {info.exception_number}" if info.exception_number else ""),
        "",
        "REQUIRED DOCUMENTS",
        "-" * 60,
    ]

    for i, item in enumerate(required, 1):
        lines.append(f"\n[R] {i}. {item.description}")
        if item.note:
            lines.append(f"    Note: {item.note}")

    lines += [
        "",
        "RECOMMENDED (NOT REQUIRED)",
        "-" * 60,
    ]
    for i, item in enumerate(recommended, 1):
        lines.append(f"\n[ ] {i}. {item.description}")
        if item.note:
            lines.append(f"    Note: {item.note}")

    lines += [
        "",
        "=" * 60,
        "MAILING INSTRUCTIONS",
        "-" * 60,
        "",
        "Send all documents in one envelope to:",
        "",
    ]
    lines += ["  " + l for l in IRS_ITIN_ADDRESS_FORMATTED.split("\n")]
    lines += [
        "",
        "OR via private delivery service (FedEx/UPS/DHL):",
        "",
    ]
    lines += ["  " + l for l in IRS_ITIN_PRIVATE_DELIVERY_ADDRESS.split("\n")]
    lines += [
        "",
        "Processing time: 7-11 weeks.",
        "Do NOT mail your original passport unless you are willing to wait.",
        "Consider using a Certifying Acceptance Agent (CAA) to verify documents in person.",
        "",
        "=" * 60,
    ]

    output_path = output_dir / "document_checklist.txt"
    with open(output_path, "w") as f:
        f.write("\n".join(lines))

    return output_path
