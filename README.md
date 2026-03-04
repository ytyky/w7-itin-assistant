# W-7 ITIN Application Assistant

A Python CLI tool that helps **B visa holders (nonresident aliens)** prepare an IRS Form W-7 application package for obtaining an Individual Taxpayer Identification Number (ITIN).

> **Disclaimer:** This tool is for informational purposes only and does not constitute legal or tax advice. Consult a tax professional or [Certifying Acceptance Agent (CAA)](https://www.irs.gov/individuals/international-taxpayers/acceptance-agents-individuals-and-taxpayers) for advice specific to your situation.

---

## What It Generates

1. **Filled Form W-7 PDF** — IRS form (Rev. December 2024) with all applicable fields populated
2. **Cover letter** — Professional letter addressed to IRS ITIN Operation
3. **Document checklist** — Tailored to your specific scenario (printed to terminal + saved as text file)
4. **Applicant data JSON** — Reusable data file for future reference

---

## Supported Scenarios

| Scenario | W-7 Box | Exception |
|---|---|---|
| Bank requires ITIN for interest reporting | (h) | Exception 1 |
| Honorarium / compensation + treaty benefit | (a) | Exception 2(a) |
| Passive income (dividends, royalties) | (h) | Exception 1 |
| Filing Form 1040-NR tax return | (b) | — |
| Other | (h) | — |

---

## Setup

### Requirements

- Python 3.11+
- Internet connection (to download IRS W-7 PDF on first run)

### Install dependencies

```bash
cd ~/w7-itin-assistant
python3 -m venv .venv
source .venv/bin/activate
pip install pypdf reportlab requests
```

---

## Usage

### Interactive mode (recommended for first-time users)

```bash
python main.py
```

The tool will walk you through each section of the W-7 form step by step.

### Load from a saved JSON file

```bash
python main.py --from-json applicant_data.json
```

### Specify output directory

```bash
python main.py --output-dir ~/Desktop/itin-package/
```

### Save applicant data to JSON for reuse

```bash
python main.py --save-json
```

### Print checklist only (no file generation)

```bash
python main.py --from-json data.json --checklist-only
```

### Skip PDF generation

```bash
python main.py --from-json data.json --no-pdf
```

---

## Command-Line Options

| Option | Description |
|---|---|
| `--from-json FILE` | Load applicant data from JSON instead of running the questionnaire |
| `--output-dir DIR` | Output directory (default: `./output`) |
| `--save-json` | Save collected data to `applicant_data.json` in the output directory |
| `--no-pdf` | Skip PDF generation |
| `--checklist-only` | Print checklist to terminal only, no file generation |

---

## Output Files

All files are written to the output directory (default `./output`):

| File | Description |
|---|---|
| `w7_filled.pdf` | Filled IRS Form W-7 |
| `cover_letter.txt` | Cover letter for the IRS ITIN Operation |
| `document_checklist.txt` | Required and recommended documents |
| `applicant_data.json` | Saved applicant data (with `--save-json`) |

---

## Project Structure

```
w7-itin-assistant/
├── main.py             # Entry point — CLI argument parsing and orchestration
├── questionnaire.py    # Interactive step-by-step data collection
├── models.py           # ApplicantInfo dataclass, FilingScenario enum
├── validators.py       # Input validation (dates, names, addresses, etc.)
├── w7_filler.py        # PDF form filling (pypdf + reportlab overlay fallback)
├── cover_letter.py     # Cover letter generator
├── checklist.py        # Document checklist generator
├── config.py           # Constants: IRS addresses, PDF field map, treaty countries
├── requirements.txt    # Python dependencies
├── forms/              # Cached IRS PDF (auto-downloaded)
└── output/             # Generated files
```

---

## Key B Visa Notes

- **B visa holders are nonresident aliens** — use Form 1040-NR if filing a tax return, not Form 1040.
- **Bank deposit interest** is generally tax-exempt for nonresident aliens under IRC §871(i), but banks may still require an ITIN for reporting purposes.
- **Passport** is the only document that serves as a standalone ID for W-7. No other single document is sufficient.
- **Do not mail your original passport** if you can avoid it. A [Certifying Acceptance Agent (CAA)](https://www.irs.gov/individuals/international-taxpayers/acceptance-agents-individuals-and-taxpayers) can verify and certify your documents in person.

---

## Mailing Instructions

Send your complete package to:

```
Internal Revenue Service
ITIN Operation
P.O. Box 149342
Austin, TX 78714-9342
```

Or via FedEx/UPS/DHL:

```
Internal Revenue Service
ITIN Operation
Mail Stop 6090-AUSC
3651 S. Interregional Hwy 35
Austin, TX 78741
```

**Processing time:** 7–11 weeks (longer during peak tax season, January–April).

---

## PDF Filling Strategy

1. **pypdf (primary):** Fills the IRS fillable PDF fields directly. This is attempted first and works with the actual IRS form.
2. **reportlab overlay (fallback):** If the fillable fields can't be mapped, generates a text overlay and merges it with the blank form.
3. **Standalone data sheet (last resort):** If the IRS PDF cannot be downloaded or processed, generates a formatted PDF data sheet for manual transcription.
