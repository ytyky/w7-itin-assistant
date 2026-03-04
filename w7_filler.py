"""W-7 PDF form filling logic.

Strategy:
1. Try to download and fill the IRS fillable PDF using pypdf.
2. If the PDF fields aren't writable/accessible, fall back to a reportlab
   text-overlay approach: generate an overlay PDF with the applicant's text
   positioned over the form, then merge it with the blank W-7.
"""

import os
import sys
from pathlib import Path
from typing import Optional

import requests

from models import ApplicantInfo, FilingScenario
from config import W7_PDF_URL, W7_FIELD_MAP


FORMS_DIR = Path(__file__).parent / "forms"
OUTPUT_DIR = Path(__file__).parent / "output"
W7_FILENAME = "fw7.pdf"


# ── PDF download ──────────────────────────────────────────────────────────────

def download_w7_pdf(force: bool = False) -> Path:
    """Download the W-7 PDF from the IRS website if not already cached."""
    dest = FORMS_DIR / W7_FILENAME
    if dest.exists() and not force:
        print(f"  Using cached W-7 PDF: {dest}")
        return dest

    print(f"  Downloading W-7 PDF from IRS website…")
    try:
        resp = requests.get(W7_PDF_URL, timeout=30, stream=True)
        resp.raise_for_status()
        FORMS_DIR.mkdir(parents=True, exist_ok=True)
        with open(dest, "wb") as f:
            for chunk in resp.iter_content(chunk_size=8192):
                f.write(chunk)
        print(f"  Downloaded to: {dest}")
        return dest
    except requests.RequestException as e:
        print(f"  Warning: Could not download W-7 PDF: {e}")
        print(f"  Will generate a standalone filled form instead.")
        return dest if dest.exists() else None


# ── Data → field value mapping ────────────────────────────────────────────────

def build_field_values(info: ApplicantInfo) -> dict:
    """Convert ApplicantInfo into a flat dict of form-field-name → value."""
    values = {}

    # Reason boxes — mark only the selected one
    for letter in "abcdefgh":
        values[f"reason_{letter}"] = "Yes" if info.reason_box == letter else "Off"

    values["exception_number"] = info.exception_number
    values["treaty_country"] = info.treaty_country
    values["treaty_article"] = info.treaty_article

    # Name
    values["first_name"] = info.first_name
    values["middle_name"] = info.middle_name
    values["last_name"] = info.last_name

    # Birth name
    values["birth_first_name"] = info.birth_first_name
    values["birth_middle_name"] = info.birth_middle_name
    values["birth_last_name"] = info.birth_last_name

    # Birth info
    values["dob"] = info.dob
    values["birth_city"] = info.birth_city
    values["birth_country"] = info.birth_country

    # Gender
    values["gender_male"] = "Yes" if info.gender == "Male" else "Off"
    values["gender_female"] = "Yes" if info.gender == "Female" else "Off"

    values["citizenship"] = info.citizenship
    values["foreign_tax_id"] = info.foreign_tax_id

    # US address
    values["us_address_street"] = info.us_address.street
    values["us_address_apt"] = info.us_address.apt
    values["us_address_city"] = info.us_address.city
    values["us_address_state"] = info.us_address.state
    values["us_address_zip"] = info.us_address.zip_code

    # Foreign address
    values["foreign_address_street"] = info.foreign_address.street
    values["foreign_address_city"] = info.foreign_address.city
    values["foreign_address_state"] = info.foreign_address.state
    values["foreign_address_country"] = info.foreign_address.country
    values["foreign_address_zip"] = info.foreign_address.zip_code

    # Visa
    values["visa_type"] = info.visa_type
    values["visa_number"] = info.visa_number
    values["visa_expiration"] = info.visa_expiration
    values["entry_date"] = info.entry_date

    # ID document
    values["id_type"] = info.id_type
    values["id_number"] = info.id_number
    values["id_expiration"] = info.id_expiration
    values["id_country"] = info.id_issuing_country

    # Previous ITIN
    values["previous_itin"] = info.previous_itin if info.has_previous_itin else ""

    # Signature
    values["signature_date"] = info.signature_date
    values["phone"] = info.phone

    return values


# ── pypdf filling ─────────────────────────────────────────────────────────────

def fill_with_pypdf(pdf_path: Path, field_values: dict, output_path: Path) -> bool:
    """Try to fill the PDF using pypdf. Returns True on success."""
    try:
        from pypdf import PdfReader, PdfWriter
        from pypdf.generic import NameObject, BooleanObject

        reader = PdfReader(str(pdf_path))
        all_fields = reader.get_fields() or {}

        if not all_fields:
            print("  Note: No fillable fields detected in PDF — will use overlay method.")
            return False

        # Build short-name → full-path lookup (the PDF stores fields by full dotted path,
        # but our W7_FIELD_MAP uses the short local names like "f1_07[0]")
        short_to_full = {}
        for full_name in all_fields:
            short = full_name.rsplit(".", 1)[-1]  # e.g. "f1_07[0]"
            short_to_full[short] = full_name

        # Translate our logical keys → full PDF field paths
        fill_data = {}
        for our_key, our_value in field_values.items():
            short_name = W7_FIELD_MAP.get(our_key)
            if not short_name:
                continue
            full_name = short_to_full.get(short_name) or (short_name if short_name in all_fields else None)
            if full_name:
                fill_data[full_name] = our_value

        if not fill_data:
            print("  Note: Field mapping produced no matches — will use overlay method.")
            return False

        print(f"  Filling {len(fill_data)} PDF fields via pypdf…")
        writer = PdfWriter()
        writer.append(reader)
        writer.update_page_form_field_values(writer.pages[0], fill_data)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "wb") as f:
            writer.write(f)

        return True

    except ImportError:
        print("  pypdf not installed — falling back to overlay method.")
        return False
    except Exception as e:
        print(f"  pypdf fill failed ({e}) — falling back to overlay method.")
        return False


# ── reportlab overlay filling ─────────────────────────────────────────────────

def generate_overlay_pdf(field_values: dict, output_path: Path) -> Path:
    """
    Generate a PDF overlay with the applicant's data positioned over the W-7 form.
    This is a best-effort approach when fillable-field access fails.
    """
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.units import inch
    from reportlab.pdfgen import canvas
    from reportlab.lib import colors

    overlay_path = output_path.parent / "w7_overlay.pdf"
    c = canvas.Canvas(str(overlay_path), pagesize=letter)
    w, h = letter  # 612 x 792 points

    # Helper: draw text at (x, y) from bottom-left, y measured from top for readability
    def t(x_in, y_from_top_in, text, font_size=9):
        if not text:
            return
        c.setFont("Helvetica", font_size)
        c.setFillColor(colors.black)
        c.drawString(x_in * inch, h - y_from_top_in * inch, str(text))

    def checkbox(x_in, y_from_top_in):
        """Draw an X in a checkbox position."""
        c.setFont("Helvetica-Bold", 10)
        c.drawString(x_in * inch, h - y_from_top_in * inch, "X")

    # ── Page 1 — Form W-7 ───────────────────────────────────────────────────
    # These coordinates are approximate for the IRS W-7 (Rev. Dec 2024).
    # They were calibrated to a standard 8.5×11 inch form.

    # Reason boxes (top section) — approx y=1.85 from top
    box_y = 1.85
    box_x_map = {"a": 0.85, "b": 1.65, "c": 2.55, "d": 3.40,
                  "e": 4.15, "f": 4.95, "g": 5.75, "h": 6.45}
    for letter_key, x_pos in box_x_map.items():
        if field_values.get(f"reason_{letter_key}") == "Yes":
            checkbox(x_pos, box_y)

    # Exception number
    if field_values.get("exception_number"):
        t(5.5, 1.85, field_values["exception_number"])

    # Treaty country and article
    t(0.85, 2.10, field_values.get("treaty_country", ""))
    t(4.5, 2.10, field_values.get("treaty_article", ""))

    # Line 1a — Name
    t(0.85, 2.55, field_values.get("last_name", ""))
    t(3.30, 2.55, field_values.get("first_name", ""))
    t(5.70, 2.55, field_values.get("middle_name", ""))

    # Line 2 — Birth name (if different)
    t(0.85, 3.05, field_values.get("birth_last_name", ""))
    t(3.30, 3.05, field_values.get("birth_first_name", ""))
    t(5.70, 3.05, field_values.get("birth_middle_name", ""))

    # Line 3 — DOB and birth place
    t(0.85, 3.55, field_values.get("dob", ""))
    t(2.50, 3.55, field_values.get("birth_city", ""))
    t(5.10, 3.55, field_values.get("birth_country", ""))

    # Line 4 — Gender and citizenship
    gender = field_values.get("gender_male", "Off")
    if gender == "Yes":
        checkbox(0.85, 4.05)
    else:
        checkbox(1.35, 4.05)
    t(2.50, 4.05, field_values.get("citizenship", ""))

    # Line 5 — Foreign tax ID
    t(0.85, 4.55, field_values.get("foreign_tax_id", ""))

    # Line 6a — US street address
    t(0.85, 5.05, field_values.get("us_address_street", ""))
    t(5.20, 5.05, field_values.get("us_address_apt", ""))

    # Line 6b — US city, state, ZIP
    t(0.85, 5.40, field_values.get("us_address_city", ""))
    t(4.20, 5.40, field_values.get("us_address_state", ""))
    t(5.20, 5.40, field_values.get("us_address_zip", ""))

    # Line 7 — Foreign address
    t(0.85, 5.90, field_values.get("foreign_address_street", ""))
    t(0.85, 6.25, field_values.get("foreign_address_city", ""))
    t(3.50, 6.25, field_values.get("foreign_address_state", ""))
    t(5.10, 6.25, field_values.get("foreign_address_country", ""))
    t(7.00, 6.25, field_values.get("foreign_address_zip", ""))

    # Visa / entry info
    t(0.85, 6.80, field_values.get("visa_type", ""))
    t(1.80, 6.80, field_values.get("visa_number", ""))
    t(3.70, 6.80, field_values.get("entry_date", ""))
    t(5.50, 6.80, field_values.get("visa_expiration", ""))

    # ID document
    t(0.85, 7.30, field_values.get("id_type", ""))
    t(3.00, 7.30, field_values.get("id_country", ""))
    t(5.10, 7.30, field_values.get("id_number", ""))
    t(6.80, 7.30, field_values.get("id_expiration", ""))

    # Previous ITIN
    if field_values.get("previous_itin"):
        t(0.85, 7.80, field_values["previous_itin"])

    # Signature date and phone
    t(4.50, 8.70, field_values.get("signature_date", ""))
    t(0.85, 8.70, field_values.get("phone", ""))

    c.save()
    return overlay_path


def merge_overlay_with_blank(blank_pdf: Path, overlay_pdf: Path, output_path: Path) -> None:
    """Merge the overlay PDF onto the blank W-7 form."""
    from pypdf import PdfReader, PdfWriter

    reader_blank = PdfReader(str(blank_pdf))
    reader_overlay = PdfReader(str(overlay_pdf))

    writer = PdfWriter()
    for i, page in enumerate(reader_blank.pages):
        if i < len(reader_overlay.pages):
            page.merge_page(reader_overlay.pages[i])
        writer.add_page(page)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "wb") as f:
        writer.write(f)


def generate_standalone_filled_pdf(info: ApplicantInfo, output_path: Path) -> None:
    """
    Generate a standalone, human-readable filled form (no blank W-7 base needed).
    Used as last resort when the IRS PDF cannot be downloaded or processed.
    """
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.units import inch
    from reportlab.pdfgen import canvas
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer

    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(str(output_path), pagesize=letter,
                             leftMargin=0.75*inch, rightMargin=0.75*inch,
                             topMargin=0.75*inch, bottomMargin=0.75*inch)
    styles = getSampleStyleSheet()
    story = []

    def field_row(label, value):
        return [label, value or "—"]

    story.append(Paragraph("<b>Form W-7 — Application for IRS Individual Taxpayer Identification Number</b>",
                            styles["Heading1"]))
    story.append(Paragraph(
        "Rev. December 2024 | <i>This is a pre-filled data sheet for reference only. "
        "Transcribe this information onto the official IRS Form W-7 before submitting.</i>",
        styles["Normal"]))
    story.append(Spacer(1, 0.2*inch))

    # Reason for applying
    reason_text = f"Box ({info.reason_box})"
    if info.exception_number:
        reason_text += f", Exception {info.exception_number}"
    data = [
        ["Field", "Value"],
        ["Reason for Applying", reason_text],
        ["Treaty Country", info.treaty_country],
        ["Treaty Article", info.treaty_article],
        ["", ""],
        ["Last Name", info.last_name],
        ["First Name", info.first_name],
        ["Middle Name", info.middle_name],
        ["Birth Last Name", info.birth_last_name or "(same as above)"],
        ["Birth First Name", info.birth_first_name or "(same as above)"],
        ["Date of Birth", info.dob],
        ["City of Birth", info.birth_city],
        ["Country of Birth", info.birth_country],
        ["Gender", info.gender],
        ["Country of Citizenship", info.citizenship],
        ["Foreign Tax ID", info.foreign_tax_id or "(none)"],
        ["", ""],
        ["US Street Address", info.us_address.street + (" Apt " + info.us_address.apt if info.us_address.apt else "")],
        ["US City/State/ZIP", f"{info.us_address.city}, {info.us_address.state} {info.us_address.zip_code}"],
        ["Foreign Street Address", info.foreign_address.street],
        ["Foreign City/Country", f"{info.foreign_address.city}, {info.foreign_address.country}"],
        ["", ""],
        ["Visa Type", info.visa_type],
        ["Visa Number", info.visa_number],
        ["Visa Expiration", info.visa_expiration],
        ["US Entry Date", info.entry_date],
        ["", ""],
        ["ID Document Type", info.id_type],
        ["ID Issuing Country", info.id_issuing_country],
        ["ID Number", info.id_number],
        ["ID Expiration", info.id_expiration],
        ["Previous ITIN", info.previous_itin or "(none)"],
        ["", ""],
        ["Phone", info.phone or "(none)"],
        ["Signature Date", info.signature_date],
    ]

    table = Table(data, colWidths=[2.5*inch, 4.5*inch])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.darkblue),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 10),
        ("BACKGROUND", (0, 1), (-1, -1), colors.white),
        ("FONTNAME", (0, 1), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 1), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.Color(0.95, 0.95, 1.0)]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(table)
    doc.build(story)


# ── Public API ────────────────────────────────────────────────────────────────

def fill_w7(info: ApplicantInfo, output_dir: Optional[Path] = None) -> Path:
    """
    Fill the W-7 form with applicant data.
    Returns the path to the output PDF.
    """
    if output_dir is None:
        output_dir = OUTPUT_DIR
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / "w7_filled.pdf"
    field_values = build_field_values(info)

    # Step 1: Get the blank W-7 PDF
    blank_pdf = download_w7_pdf()

    if blank_pdf and blank_pdf.exists():
        # Step 2: Try fillable-field approach first
        print("  Attempting fillable-field PDF approach…")
        if fill_with_pypdf(blank_pdf, field_values, output_path):
            print(f"  {_green('✓')} Filled W-7 saved: {output_path}")
            return output_path

        # Step 3: Fall back to overlay approach
        print("  Using reportlab overlay approach…")
        try:
            overlay = generate_overlay_pdf(field_values, output_dir)
            merge_overlay_with_blank(blank_pdf, overlay, output_path)
            overlay.unlink(missing_ok=True)
            print(f"  {_green('✓')} Filled W-7 saved: {output_path}")
            return output_path
        except Exception as e:
            print(f"  Overlay merge failed ({e}) — generating standalone data sheet.")

    # Step 4: Last resort — standalone filled PDF
    print("  Generating standalone filled data sheet…")
    generate_standalone_filled_pdf(info, output_path)
    print(f"  {_green('✓')} Filled W-7 data sheet saved: {output_path}")
    return output_path


def _green(text: str) -> str:
    return f"\033[32m{text}\033[0m"
