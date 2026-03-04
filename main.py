#!/usr/bin/env python3
"""
W-7 ITIN Application Assistant — Main Entry Point
Helps B visa holders prepare Form W-7 ITIN applications.
"""

import argparse
import json
import sys
from pathlib import Path
from datetime import datetime


def _bold(t): return f"\033[1m{t}\033[0m"
def _green(t): return f"\033[32m{t}\033[0m"
def _yellow(t): return f"\033[33m{t}\033[0m"
def _cyan(t): return f"\033[36m{t}\033[0m"
def _dim(t): return f"\033[2m{t}\033[0m"
def _red(t): return f"\033[31m{t}\033[0m"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="w7-assistant",
        description="W-7 ITIN Application Assistant for B Visa Holders",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                          # Interactive mode
  python main.py --from-json data.json   # Load applicant data from JSON
  python main.py --output-dir ~/itin/    # Specify output directory
  python main.py --save-json             # Save collected data to JSON for reuse
  python main.py --no-pdf                # Skip PDF generation
        """,
    )
    parser.add_argument(
        "--from-json",
        metavar="FILE",
        help="Load applicant data from a JSON file instead of running the questionnaire",
    )
    parser.add_argument(
        "--output-dir",
        metavar="DIR",
        default=str(Path(__file__).parent / "output"),
        help="Directory where generated files will be saved (default: ./output)",
    )
    parser.add_argument(
        "--save-json",
        action="store_true",
        help="Save the collected applicant data to a JSON file in the output directory",
    )
    parser.add_argument(
        "--no-pdf",
        action="store_true",
        help="Skip PDF generation (only generate cover letter and checklist)",
    )
    parser.add_argument(
        "--checklist-only",
        action="store_true",
        help="Only print the checklist (no file generation)",
    )
    return parser.parse_args()


def print_banner():
    print(f"\n{_bold(_cyan('╔' + '═' * 58 + '╗'))}")
    print(f"{_bold(_cyan('║'))}  {'IRS Form W-7 — ITIN Application Assistant':^56}  {_bold(_cyan('║'))}")
    print(f"{_bold(_cyan('║'))}  {'For B Visa Holders (Nonresident Aliens)':^56}  {_bold(_cyan('║'))}")
    print(f"{_bold(_cyan('╚' + '═' * 58 + '╝'))}")
    print(f"  {_dim('This tool prepares Form W-7 documents for informational purposes.')}")
    print(f"  {_yellow('⚠  Consult a tax professional or Certifying Acceptance Agent (CAA)')}")
    print(f"  {_yellow('   for advice specific to your situation.')}")


def print_summary(generated_files: dict, output_dir: Path):
    print(f"\n{_bold(_green('═' * 60))}")
    print(f"  {_bold(_green('✓ Generation Complete'))}")
    print(f"{_bold(_green('═' * 60))}")
    print(f"\n  {_bold('Generated files in:')} {output_dir}\n")
    for name, path in generated_files.items():
        if path and Path(path).exists():
            size = Path(path).stat().st_size
            print(f"  {_green('✓')} {_bold(name)}")
            print(f"    {_dim(str(path))} ({size:,} bytes)")
        else:
            print(f"  {_yellow('⚠')} {name} — not generated")
    print()


def print_mailing_instructions():
    from config import IRS_ITIN_ADDRESS_FORMATTED, IRS_ITIN_PRIVATE_DELIVERY_ADDRESS
    print(f"\n{_bold('─' * 60)}")
    print(f"  {_bold('NEXT STEPS')}")
    print(f"{_bold('─' * 60)}")
    print(f"""
  1. {_bold('Review all generated files')} in the output directory.
     Ensure the W-7 data is accurate before proceeding.

  2. {_bold('Print and sign Form W-7')} in black ink.
     Sign where indicated at the bottom of Page 1.

  3. {_bold('Gather your documents')} per the checklist.
     Passport: original or certified copy required.

  4. {_bold('Consider a Certifying Acceptance Agent (CAA)')}
     A CAA can verify your original documents and certify copies,
     so you don't have to mail your original passport.
     Find a CAA at: https://www.irs.gov/individuals/international-taxpayers/
                    acceptance-agents-individuals-and-taxpayers

  5. {_bold('Mail your complete package')} to:

""")
    for line in IRS_ITIN_ADDRESS_FORMATTED.split("\n"):
        print(f"     {line}")
    print(f"""
     Or via FedEx/UPS/DHL:

""")
    for line in IRS_ITIN_PRIVATE_DELIVERY_ADDRESS.split("\n"):
        print(f"     {line}")
    print(f"""
  6. {_bold('Processing time:')} 7–11 weeks (longer during tax season).
     You can check application status by calling 1-800-829-1040.
""")


def main():
    args = parse_args()
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    print_banner()

    # ── Load or collect applicant data ────────────────────────────────────────
    from models import ApplicantInfo

    if args.from_json:
        json_path = Path(args.from_json)
        if not json_path.exists():
            print(f"\n  {_red('Error:')} JSON file not found: {json_path}")
            sys.exit(1)
        print(f"\n  Loading applicant data from: {json_path}")
        try:
            info = ApplicantInfo.from_json_file(str(json_path))
            print(f"  {_green('✓')} Loaded data for: {_bold(info.full_name)}")
        except (json.JSONDecodeError, TypeError, KeyError) as e:
            print(f"\n  {_red('Error reading JSON file:')} {e}")
            sys.exit(1)
    else:
        from questionnaire import run_questionnaire
        info = run_questionnaire()

    # ── Checklist-only mode ───────────────────────────────────────────────────
    if args.checklist_only:
        from checklist import print_checklist
        print_checklist(info)
        return

    # ── Save JSON if requested ────────────────────────────────────────────────
    generated_files = {}
    if args.save_json or args.from_json:
        json_path = output_dir / "applicant_data.json"
        info.save_json(str(json_path))
        generated_files["Applicant data (JSON)"] = json_path
        print(f"\n  {_green('✓')} Applicant data saved: {json_path}")

    # ── Generate cover letter ─────────────────────────────────────────────────
    print(f"\n  Generating cover letter…")
    from cover_letter import generate_cover_letter
    letter_path = generate_cover_letter(info, output_dir)
    generated_files["Cover letter"] = letter_path
    print(f"  {_green('✓')} Cover letter: {letter_path}")

    # ── Generate checklist ────────────────────────────────────────────────────
    print(f"  Generating document checklist…")
    from checklist import generate_checklist_file, print_checklist
    checklist_path = generate_checklist_file(info, output_dir)
    generated_files["Document checklist"] = checklist_path
    print(f"  {_green('✓')} Checklist: {checklist_path}")

    # ── Fill W-7 PDF ──────────────────────────────────────────────────────────
    if not args.no_pdf:
        print(f"\n  Generating filled W-7 PDF…")
        from w7_filler import fill_w7
        w7_path = fill_w7(info, output_dir)
        generated_files["Filled W-7 PDF"] = w7_path

    # ── Display checklist in terminal ─────────────────────────────────────────
    print_checklist(info)

    # ── Summary ───────────────────────────────────────────────────────────────
    print_summary(generated_files, output_dir)
    print_mailing_instructions()


if __name__ == "__main__":
    main()
