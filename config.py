"""Constants and configuration for W-7 ITIN Assistant."""

# IRS W-7 PDF URL (Rev. December 2024)
W7_PDF_URL = "https://www.irs.gov/pub/irs-pdf/fw7.pdf"

# IRS mailing address for W-7 applications
IRS_ITIN_ADDRESS = {
    "name": "Internal Revenue Service",
    "unit": "ITIN Operation",
    "address": "P.O. Box 149342",
    "city": "Austin",
    "state": "TX",
    "zip": "78714-9342",
}

IRS_ITIN_ADDRESS_FORMATTED = (
    "Internal Revenue Service\n"
    "ITIN Operation\n"
    "P.O. Box 149342\n"
    "Austin, TX 78714-9342"
)

# Private delivery service address (FedEx/UPS/DHL)
IRS_ITIN_PRIVATE_DELIVERY_ADDRESS = (
    "Internal Revenue Service\n"
    "ITIN Operation\n"
    "Mail Stop 6090-AUSC\n"
    "3651 S. Interregional Hwy 35\n"
    "Austin, TX 78741"
)

# W-7 Reason for Applying boxes
REASON_BOXES = {
    "a": "Nonresident alien required to get ITIN to claim tax treaty benefit",
    "b": "Nonresident alien filing a U.S. federal tax return",
    "c": "U.S. resident alien (based on days present) filing a U.S. federal tax return",
    "d": "Dependent of U.S. citizen/resident alien",
    "e": "Spouse of U.S. citizen/resident alien",
    "f": "Nonresident alien student, professor, or researcher filing a U.S. federal tax return or claiming an exception",
    "g": "Dependent/spouse of a nonresident alien holding a U.S. visa",
    "h": "Other (see instructions)",
}

# W-7 Exception categories (for box h and other situations)
EXCEPTIONS = {
    1: {
        "name": "Passive Income",
        "description": (
            "Third-party withholding on passive income — applies when a financial "
            "institution or withholding agent requires an ITIN for reporting/withholding "
            "on interest, dividends, or other passive income."
        ),
    },
    2: {
        "name": "Treaty Benefits",
        "sub": {
            "a": "Wages, salary, compensation, and honoraria — claim treaty benefits on payments for personal services",
            "b": "Scholarships, fellowships, and grants — claim treaty benefits on educational payments",
            "c": "Pensions and annuities — claim treaty benefits on pension payments",
            "d": "Gambling winnings — claim treaty benefits on gambling income",
        },
    },
    3: {
        "name": "Mortgage Interest",
        "description": "Third-party reporting of mortgage interest",
    },
    4: {
        "name": "Dispositions by Foreign Persons",
        "description": "Dispositions by a foreign person of U.S. real property interest",
    },
    5: {
        "name": "Treasury Decision 9363",
        "description": "Treasury Decision (Regulations) 9363",
    },
}

# Common tax treaty countries with relevant articles
# Article references are for common scenarios (honoraria, independent services)
TREATY_COUNTRIES = {
    "Australia": {"article": "14"},
    "Austria": {"article": "14"},
    "Bangladesh": {"article": "15"},
    "Belgium": {"article": "14"},
    "Brazil": {"article": "15, 22"},
    "Bulgaria": {"article": "14"},
    "Canada": {"article": "14"},
    "China": {"article": "14, 22"},
    "Czech Republic": {"article": "14"},
    "Denmark": {"article": "14"},
    "Egypt": {"article": "14"},
    "Estonia": {"article": "14"},
    "Finland": {"article": "14"},
    "France": {"article": "14"},
    "Germany": {"article": "14"},
    "Greece": {"article": "14"},
    "Hungary": {"article": "14"},
    "Iceland": {"article": "15"},
    "India": {"article": "15"},
    "Indonesia": {"article": "15"},
    "Ireland": {"article": "14"},
    "Israel": {"article": "14"},
    "Italy": {"article": "14"},
    "Jamaica": {"article": "14"},
    "Japan": {"article": "14"},
    "Kazakhstan": {"article": "14"},
    "Korea, South": {"article": "14"},
    "Latvia": {"article": "14"},
    "Lithuania": {"article": "14"},
    "Luxembourg": {"article": "14"},
    "Mexico": {"article": "14"},
    "Morocco": {"article": "14"},
    "Netherlands": {"article": "14"},
    "New Zealand": {"article": "14"},
    "Norway": {"article": "14"},
    "Pakistan": {"article": "14"},
    "Philippines": {"article": "14"},
    "Poland": {"article": "14"},
    "Portugal": {"article": "14"},
    "Romania": {"article": "14"},
    "Russia": {"article": "14"},
    "Slovakia": {"article": "14"},
    "Slovenia": {"article": "14"},
    "South Africa": {"article": "14"},
    "Spain": {"article": "14"},
    "Sri Lanka": {"article": "14"},
    "Sweden": {"article": "14"},
    "Switzerland": {"article": "14"},
    "Thailand": {"article": "14"},
    "Trinidad and Tobago": {"article": "14"},
    "Tunisia": {"article": "14"},
    "Turkey": {"article": "14"},
    "Ukraine": {"article": "14"},
    "United Kingdom": {"article": "14"},
    "Venezuela": {"article": "14"},
    "Vietnam": {"article": "14"},
}

# US states and territories for address validation
US_STATES = {
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "DC", "FL",
    "GA", "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME",
    "MD", "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH",
    "NJ", "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI",
    "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI",
    "WY", "AS", "GU", "MP", "PR", "VI",
}

# Gender options for W-7
GENDER_OPTIONS = {"Male", "Female"}

# ID document types accepted for W-7
ID_DOCUMENT_TYPES = [
    "Passport (recommended - standalone document)",
    "USCIS photo ID",
    "Visa issued by U.S. Department of State",
    "U.S. driver's license",
    "U.S. state ID",
    "Foreign driver's license",
    "Foreign military ID",
    "National ID card",
    "U.S. military ID",
    "Civil birth certificate",
    "Medical records (dependents under 6 only)",
    "School records (dependents under 14, under 18 for students)",
]

# W-7 PDF form field names — mapped from actual field discovery of IRS fw7.pdf (Rev. Dec 2024).
# Field positions were verified by inspecting annotation Rect coordinates.
#
# Layout (y measured from top of page, 792pt total):
#   y~97:   c1_1[0/1]    → application type (original / renewal)
#   y~146-254: c1_2..c1_9 → reason boxes (a)-(h)
#   y~252:  f1_04        → exception number (box h sub-field)
#   y~264:  f1_05/f1_06  → treaty country / treaty article
#   y~286:  f1_07-09     → Line 1a: last, first, middle name
#   y~310:  f1_10-12     → Line 2:  birth last, first, middle
#   y~334:  f1_13        → Line 3:  date of birth
#   y~358:  f1_14        → Line 3:  city of birth
#   y~382:  f1_15        → Line 3:  country of birth
#   y~406:  f1_16        → Line 4:  country of citizenship
#   y~422:  c1_10[0/1]   → Line 4:  gender (Male / Female)
#   y~432:  f1_17-19     → Line 4b: (citizenship parts / foreign tax ID)
#   y~454:  f1_20-22     → Line 5:  US address (street, city, state/ZIP)
#   y~480:  f1_23        → Line 6a: US apt/suite
#   y~482:  c1_11[0-3]   → identification document type checkboxes
#   y~492:  f1_24        → Line 6b: US city
#   y~504:  f1_25-27     → Line 6c: foreign address parts
#   y~529:  c1_12[0/1]   → previous ITIN checkboxes
#   y~552:  f1_28-33     → ITIN number digit groups
#   y~565:  f1_34-36     → IRSN number digit groups
#   y~588:  f1_37        → entry date
#   y~600:  f1_38-39     → visa type / visa number
#   y~658:  f1_40        → visa expiration / other field
#   y~684:  f1_41        → ID document details
#   y~696:  f1_42        → ID number
#   y~708:  f1_43        → ID expiration
#   y~720:  f1_46-47     → additional ID fields
#   y~732:  f1_44-48     → signature / phone / date fields
W7_FIELD_MAP = {
    # Application type (top of form)
    "application_original": "c1_1[0]",
    "application_renewal": "c1_1[1]",

    # Reason boxes (a) through (h)
    "reason_a": "c1_2[0]",
    "reason_b": "c1_3[0]",
    "reason_c": "c1_4[0]",
    "reason_d": "c1_5[0]",
    "reason_e": "c1_6[0]",
    "reason_f": "c1_7[0]",
    "reason_g": "c1_8[0]",
    "reason_h": "c1_9[0]",

    # Exception number and treaty info
    "exception_number": "f1_04[0]",
    "treaty_country": "f1_05[0]",
    "treaty_article": "f1_06[0]",

    # Line 1a — Name
    "last_name": "f1_07[0]",
    "first_name": "f1_08[0]",
    "middle_name": "f1_09[0]",

    # Line 2 — Birth name
    "birth_last_name": "f1_10[0]",
    "birth_first_name": "f1_11[0]",
    "birth_middle_name": "f1_12[0]",

    # Line 3 — Birth info
    "dob": "f1_13[0]",
    "birth_city": "f1_14[0]",
    "birth_country": "f1_15[0]",

    # Line 4 — Citizenship and gender
    "citizenship": "f1_16[0]",
    "gender_male": "c1_10[0]",
    "gender_female": "c1_10[1]",

    # Line 5 — Foreign tax ID
    "foreign_tax_id": "f1_17[0]",

    # Line 6a — US mailing address
    "us_address_street": "f1_20[0]",
    "us_address_apt": "f1_23[0]",
    "us_address_city": "f1_21[0]",
    "us_address_state": "f1_22[0]",
    "us_address_zip": "f1_18[0]",

    # Line 7 — Foreign address
    "foreign_address_street": "f1_25[0]",
    "foreign_address_city": "f1_26[0]",
    "foreign_address_state": "f1_19[0]",
    "foreign_address_country": "f1_24[0]",
    "foreign_address_zip": "f1_27[0]",

    # Entry date and visa info
    "entry_date": "f1_37[0]",
    "visa_type": "f1_38[0]",
    "visa_number": "f1_39[0]",
    "visa_expiration": "f1_40[0]",

    # ID document
    "id_type": "f1_41[0]",
    "id_number": "f1_42[0]",
    "id_expiration": "f1_43[0]",
    "id_country": "f1_34[0]",

    # Signature / contact
    "phone": "f1_44[0]",
    "signature_date": "f1_48[0]",
}
