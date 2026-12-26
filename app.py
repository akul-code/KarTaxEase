"""
app.py
------
Main Python backend server for KarTaxEase Prototype.
Uses ONLY Python standard library modules (no pip install needed!).

Run:
    python app.py
Then open:
    http://localhost:8000
"""

import json
import mimetypes
import os
import random
import secrets
import sys
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from ai_agent import generate_agent_response
from database import dict_from_row, get_conn, init_db
from karnataka_db import (
    BBMP_ZONES,
    KARNATAKA_ULBS,
    OFFICIAL_DIRECTORY_LINKS,
    search_wards_and_subareas,
)
from sms_service import get_active_provider, send_otp_sms
from tax_calculator import (
    LOCALITY_DIRECTORY,
    UAV_RATES,
    calculate_property_tax,
    detect_zone_from_coords,
    get_rebate_deadline_status,
    lookup_locality_by_text,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")

OFFICIAL_PORTALS = [
    {
        "id": "bbmp",
        "name_en": "BBMP Property Tax Portal",
        "name_kn": "BBMP ಆಸ್ತಿ ತೆರಿಗೆ ಪೋರ್ಟಲ್",
        "desc_en": "Official Bengaluru urban Self-Assessment Scheme (SAS) tax payment, receipt download & status check.",
        "desc_kn": "ಬೆಂಗಳೂರು ನಗರ ಆಸ್ತಿ ತೆರಿಗೆ (SAS) ಪಾವತಿ, ರಸೀದಿ ಡೌನ್‌ಲೋಡ್ ಮತ್ತು ಸ್ಥಿತಿ ಪರಿಶೀಲನೆಗೆ ಅಧಿಕೃತ ಪೋರ್ಟಲ್.",
        "url": "https://bbmptax.karnataka.gov.in",
        "badge_en": "Urban / Bengaluru",
        "badge_kn": "ನಗರ / ಬೆಂಗಳೂರು",
        "docs_en": "Phone-linked Property ID (PID) / Application Number, SAS Year",
        "docs_kn": "ಫೋನ್‌ಗೆ ಲಿಂಕ್ ಆದ PID / ಅರ್ಜಿ ಸಂಖ್ಯೆ, SAS ವರ್ಷ",
    },
    {
        "id": "eswathu",
        "name_en": "e-Swathu Karnataka",
        "name_kn": "ಇ-ಸ್ವತ್ತು ಕರ್ನಾಟಕ",
        "desc_en": "Gram Panchayat / rural property ownership records, Form 9 & Form 11B (e-Khata).",
        "desc_kn": "ಗ್ರಾಮ ಪಂಚಾಯತ್ / ಗ್ರಾಮೀಣ ಆಸ್ತಿ ದಾಖಲೆಗಳು, ನಮೂನೆ 9 ಮತ್ತು 11B (ಇ-ಖಾತಾ).",
        "url": "https://eswathu.karnataka.gov.in",
        "badge_en": "Rural / Gram Panchayat",
        "badge_kn": "ಗ್ರಾಮೀಣ / ಗ್ರಾಮ ಪಂಚಾಯತ್",
        "docs_en": "Property ID, Village / Gram Panchayat name, Owner name",
        "docs_kn": "ಆಸ್ತಿ ಸಂಖ್ಯೆ, ಗ್ರಾಮ / ಪಂಚಾಯತ್ ಹೆಸರು, ಮಾಲೀಕರ ಹೆಸರು",
    },
    {
        "id": "panchatantra",
        "name_en": "Panchatantra 2.0",
        "name_kn": "ಪಂಚತಂತ್ರ 2.0",
        "desc_en": "Unified rural governance platform for Gram Panchayat taxes, receipts & citizen services.",
        "desc_kn": "ಗ್ರಾಮ ಪಂಚಾಯತ್ ತೆರಿಗೆಗಳು, ರಸೀದಿಗಳು ಮತ್ತು ನಾಗರಿಕ ಸೇವೆಗಳ ಏಕೀಕೃತ ವೇದಿಕೆ.",
        "url": "https://panchatantra.karnataka.gov.in",
        "badge_en": "Rural Governance",
        "badge_kn": "ಗ್ರಾಮೀಣ ಆಡಳಿತ",
        "docs_en": "District, Taluk, Gram Panchayat, Registered Mobile",
        "docs_kn": "ಜಿಲ್ಲೆ, ತಾಲ್ಲೂಕು, ಗ್ರಾಮ ಪಂಚಾಯತ್, ನೋಂದಾಯಿತ ಮೊಬೈಲ್",
    },
    {
        "id": "karnatakaone",
        "name_en": "KarnatakaOne Citizen Portal",
        "name_kn": "ಕರ್ನಾಟಕ ಒನ್ ನಾಗರಿಕ ಪೋರ್ಟಲ್",
        "desc_en": "One-stop portal for property tax, electricity, water bills, and municipal services across Karnataka.",
        "desc_kn": "ಆಸ್ತಿ ತೆರಿಗೆ, ವಿದ್ಯುತ್, ನೀರಿನ ಬಿಲ್‌ಗಳು ಮತ್ತು ನಾಗರಿಕ ಸೇವೆಗಳ ಒಂದೇ ವೇದಿಕೆ.",
        "url": "https://www.karnatakaone.gov.in",
        "badge_en": "Statewide Services",
        "badge_kn": "ರಾಜ್ಯವ್ಯಾಪಿ ಸೇವೆಗಳು",
        "docs_en": "Registered Phone, City / ULB, Assessment Number",
        "docs_kn": "ನೋಂದಾಯಿತ ಫೋನ್, ನಗರ / ULB, ಅಸೆಸ್‌ಮೆಂಟ್ ಸಂಖ್ಯೆ",
    },
    {
        "id": "eaasthi",
        "name_en": "e-Aasthi (Municipal / ULBs)",
        "name_kn": "ಇ-ಆಸ್ತಿ (ನಗರ ಸ್ಥಳೀಯ ಸಂಸ್ಥೆಗಳು)",
        "desc_en": "Directorate of Municipal Administration (DMA) portal for CMC, TMC & Town Panchayat properties outside Bengaluru.",
        "desc_kn": "ಬೆಂಗಳೂರು ಹೊರಗಿನ ನಗರಸಭೆ, ಪುರಸಭೆ ಮತ್ತು ಪಟ್ಟಣ ಪಂಚಾಯತ್ ಆಸ್ತಿ ದಾಖಲೆ ಹಾಗೂ ಇ-ಖಾತಾ ಪೋರ್ಟಲ್.",
        "url": "https://eaasthi.karnataka.gov.in",
        "badge_en": "Urban Outside Bengaluru",
        "badge_kn": "ಇತರೆ ನಗರ ಪ್ರದೇಶಗಳು",
        "docs_en": "PID / Property No, ULB Name, Registered Mobile & Khata details",
        "docs_kn": "PID / ಆಸ್ತಿ ಸಂಖ್ಯೆ, ನಗರಸಭೆ ಹೆಸರು, ನೋಂದಾಯಿತ ಮೊಬೈಲ್ ಮತ್ತು ಖಾತಾ ವಿವರ",
    },
    {
        "id": "ptax",
        "name_en": "e-Prerana (Professional Tax)",
        "name_kn": "ಇ-ಪ್ರೇರಣಾ (ವೃತ್ತಿ ತೆರಿಗೆ)",
        "desc_en": "Karnataka Commercial Taxes portal for Professional Tax registration, PTRC/PTEC returns, and payments.",
        "desc_kn": "ವೃತ್ತಿ ತೆರಿಗೆ ನೋಂದಣಿ, PTRC/PTEC ರಿಟರ್ನ್ಸ್ ಮತ್ತು ಪಾವತಿಗೆ ಕರ್ನಾಟಕ ವಾಣಿಜ್ಯ ತೆರಿಗೆ ಪೋರ್ಟಲ್.",
        "url": "https://ptax.karnataka.gov.in",
        "badge_en": "Professionals / Employers",
        "badge_kn": "ವೃತ್ತಿಪರರು / ಉದ್ಯೋಗದಾತರು",
        "docs_en": "PT Registration / Enrollment Certificate (PTRC / PTEC), Login ID",
        "docs_kn": "ವೃತ್ತಿ ತೆರಿಗೆ ನೋಂದಣಿ ಸಂಖ್ಯೆ (PTRC / PTEC), ಲಾಗಿನ್ ID",
    },
]

# Key statutory & recurring dates across Karnataka tax-paying portals
TAX_DATES_CALENDAR = [
    {
        "id": "bbmp_fy_open",
        "portal_id": "bbmp",
        "portal_name_en": "BBMP Property Tax",
        "portal_name_kn": "BBMP ಆಸ್ತಿ ತೆರಿಗೆ",
        "portal_url": "https://bbmptax.karnataka.gov.in",
        "month": 4,
        "day": 1,
        "recurring": "yearly",
        "category": "window",
        "date_label_en": "April 1 (Yearly)",
        "date_label_kn": "ಏಪ್ರಿಲ್ 1 (ಪ್ರತಿ ವರ್ಷ)",
        "title_en": "New Financial Year Tax Window Opens",
        "title_kn": "ಹೊಸ ಆರ್ಥಿಕ ವರ್ಷದ ತೆರಿಗೆ ಪಾವತಿ ಆರಂಭ",
        "desc_en": "SAS property tax assessment opens for the new FY. Lump-sum payments qualify for the 5% early rebate.",
        "desc_kn": "ಹೊಸ ಆರ್ಥಿಕ ವರ್ಷದ SAS ಆಸ್ತಿ ತೆರಿಗೆ ಪಾವತಿ ಆರಂಭವಾಗುತ್ತದೆ. ಒಮ್ಮೆಲೆ ಪಾವತಿಗೆ 5% ರಿಯಾಯಿತಿ ಲಭ್ಯ.",
        "note_en": "Standard yearly cycle",
        "note_kn": "ಸಾಮಾನ್ಯ ವಾರ್ಷಿಕ ಚಕ್ರ",
    },
    {
        "id": "bbmp_rebate_std",
        "portal_id": "bbmp",
        "portal_name_en": "BBMP Property Tax",
        "portal_name_kn": "BBMP ಆಸ್ತಿ ತೆರಿಗೆ",
        "portal_url": "https://bbmptax.karnataka.gov.in",
        "month": 4,
        "day": 30,
        "recurring": "yearly",
        "category": "rebate",
        "date_label_en": "April 30 (Yearly)",
        "date_label_kn": "ಏಪ್ರಿಲ್ 30 (ಪ್ರತಿ ವರ್ಷ)",
        "title_en": "Standard 5% Early Rebate Deadline",
        "title_kn": "ಸಾಮಾನ್ಯ 5% ಮುಂಚಿತ ರಿಯಾಯಿತಿ ಕೊನೆಯ ದಿನ",
        "desc_en": "Customary baseline deadline to claim the 5% discount on full annual property tax payment.",
        "desc_kn": "ಪೂರ್ಣ ವಾರ್ಷಿಕ ಆಸ್ತಿ ತೆರಿಗೆ ಮೇಲೆ 5% ರಿಯಾಯಿತಿ ಪಡೆಯುವ ಸಾಮಾನ್ಯ ಕೊನೆಯ ದಿನಾಂಕ.",
        "note_en": "Often extended to May 31 by govt order",
        "note_kn": "ಹಲವು ವರ್ಷಗಳಲ್ಲಿ ಮೇ 31 ರವರೆಗೆ ವಿಸ್ತರಿಸಲ್ಪಡುತ್ತದೆ",
    },
    {
        "id": "bbmp_rebate_ext",
        "portal_id": "bbmp",
        "portal_name_en": "BBMP Property Tax",
        "portal_name_kn": "BBMP ಆಸ್ತಿ ತೆರಿಗೆ",
        "portal_url": "https://bbmptax.karnataka.gov.in",
        "month": 5,
        "day": 31,
        "recurring": "yearly",
        "category": "rebate",
        "date_label_en": "May 31 (Yearly)",
        "date_label_kn": "ಮೇ 31 (ಪ್ರತಿ ವರ್ಷ)",
        "title_en": "Extended 5% Rebate Last Date (FY 2025–26 & 2026–27)",
        "title_kn": "ವಿಸ್ತರಿತ 5% ರಿಯಾಯಿತಿ ಕೊನೆಯ ದಿನ (FY 2025–26 & 2026–27)",
        "desc_en": "Final extended window granted in FY 2025–26 & FY 2026–27 to clear annual tax in one lump sum with 5% off.",
        "desc_kn": "5% ರಿಯಾಯಿತಿಯೊಂದಿಗೆ ವಾರ್ಷಿಕ ತೆರಿಗೆಯನ್ನು ಒಮ್ಮೆಲೆ ಪಾವತಿಸಲು ನೀಡಲಾದ ವಿಸ್ತರಿತ ಕೊನೆಯ ದಿನಾಂಕ.",
        "note_en": "Always confirm extension on bbmptax.karnataka.gov.in",
        "note_kn": "bbmptax.karnataka.gov.in ನಲ್ಲಿ ವಿಸ್ತರಣೆಯನ್ನು ಖಚಿತಪಡಿಸಿ",
    },
    {
        "id": "bbmp_interest_h1",
        "portal_id": "bbmp",
        "portal_name_en": "BBMP Property Tax",
        "portal_name_kn": "BBMP ಆಸ್ತಿ ತೆರಿಗೆ",
        "portal_url": "https://bbmptax.karnataka.gov.in",
        "month": 6,
        "day": 1,
        "recurring": "yearly",
        "category": "penalty",
        "date_label_en": "June 1 (Yearly)",
        "date_label_kn": "ಜೂನ್ 1 (ಪ್ರತಿ ವರ್ಷ)",
        "title_en": "Interest Starts on Unpaid 1st-Half Dues",
        "title_kn": "ಪಾವತಿಸದ ಮೊದಲ ಅರ್ಧವರ್ಷದ ತೆರಿಗೆಗೆ ಬಡ್ಡಿ ಆರಂಭ",
        "desc_en": "Monthly interest begins accruing on unpaid first-half property tax installments after the rebate window ends.",
        "desc_kn": "ರಿಯಾಯಿತಿ ಅವಧಿ ಮುಗಿದ ನಂತರ ಪಾವತಿಸದ ಮೊದಲ ಅರ್ಧವರ್ಷದ ತೆರಿಗೆಯ ಮೇಲೆ ಮಾಸಿಕ ಬಡ್ಡಿ ಆರಂಭವಾಗುತ್ತದೆ.",
        "note_en": "Verify exact interest rate on live portal",
        "note_kn": "ಅಧಿಕೃತ ಪೋರ್ಟಲ್‌ನಲ್ಲಿ ನಿಖರ ಬಡ್ಡಿ ದರ ಪರಿಶೀಲಿಸಿ",
    },
    {
        "id": "bbmp_penalty_nov",
        "portal_id": "bbmp",
        "portal_name_en": "BBMP Property Tax",
        "portal_name_kn": "BBMP ಆಸ್ತಿ ತೆರಿಗೆ",
        "portal_url": "https://bbmptax.karnataka.gov.in",
        "month": 11,
        "day": 29,
        "recurring": "yearly",
        "category": "penalty",
        "date_label_en": "November 29 (Yearly)",
        "date_label_kn": "ನವೆಂಬರ್ 29 (ಪ್ರತಿ ವರ್ಷ)",
        "title_en": "Default Penalty / Late-Chunk Activation",
        "title_kn": "ವಿಳಂಬ ದಂಡ / ಬಾಕಿ ತೆರಿಗೆ ದಂಡ ಸಕ್ರಿಯ",
        "desc_en": "Enforcement checkpoint before the final second-half interest window activates for overdue balances.",
        "desc_kn": "ಬಾಕಿ ಉಳಿದಿರುವ ತೆರಿಗೆಗೆ ಎರಡನೇ ಅರ್ಧವರ್ಷದ ಬಡ್ಡಿ ಆರಂಭವಾಗುವ ಮುನ್ನದ ದಂಡದ ದಿನಾಂಕ.",
        "note_en": "Observed in FY 2026–27 schedule",
        "note_kn": "FY 2026–27 ವೇಳಾಪಟ್ಟಿಯ ಪ್ರಕಾರ",
    },
    {
        "id": "bbmp_interest_h2",
        "portal_id": "bbmp",
        "portal_name_en": "BBMP Property Tax",
        "portal_name_kn": "BBMP ಆಸ್ತಿ ತೆರಿಗೆ",
        "portal_url": "https://bbmptax.karnataka.gov.in",
        "month": 12,
        "day": 1,
        "recurring": "yearly",
        "category": "penalty",
        "date_label_en": "December 1 (Yearly)",
        "date_label_kn": "ಡಿಸೆಂಬರ್ 1 (ಪ್ರತಿ ವರ್ಷ)",
        "title_en": "2nd-Half Year Interest Applicability",
        "title_kn": "ಎರಡನೇ ಅರ್ಧವರ್ಷದ ಬಡ್ಡಿ ಅನ್ವಯ",
        "desc_en": "Interest applies on unpaid second-half property tax dues until full clearance.",
        "desc_kn": "ಬಾಕಿ ಇರುವ ಎರಡನೇ ಅರ್ಧವರ್ಷದ ತೆರಿಗೆಯ ಮೇಲೆ ಪೂರ್ಣ ಪಾವತಿ ಮಾಡುವವರೆಗೆ ಬಡ್ಡಿ ಅನ್ವಯಿಸುತ್ತದೆ.",
        "note_en": "Standard half-yearly checkpoint",
        "note_kn": "ಸಾಮಾನ್ಯ ಅರ್ಧವಾರ್ಷಿಕ ಹಂತ",
    },
    {
        "id": "eaasthi_ulb_rebate",
        "portal_id": "eaasthi",
        "portal_name_en": "e-Aasthi (DMA / ULBs)",
        "portal_name_kn": "ಇ-ಆಸ್ತಿ (ನಗರ ಸ್ಥಳೀಯ ಸಂಸ್ಥೆಗಳು)",
        "portal_url": "https://eaasthi.karnataka.gov.in",
        "month": 5,
        "day": 31,
        "recurring": "yearly",
        "category": "rebate",
        "date_label_en": "April 1 – May 31 (Yearly)",
        "date_label_kn": "ಏಪ್ರಿಲ್ 1 – ಮೇ 31 (ಪ್ರತಿ ವರ್ಷ)",
        "title_en": "ULB 5% Early Property Tax Rebate Window",
        "title_kn": "ನಗರಸಭೆ / ಪುರಸಭೆ 5% ಮುಂಚಿತ ತೆರಿಗೆ ರಿಯಾಯಿತಿ",
        "desc_en": "Early lump-sum payment discount across Karnataka CMCs, TMCs & Town Panchayats (subject to annual DMA order).",
        "desc_kn": "ಕರ್ನಾಟಕದ ನಗರಸಭೆ, ಪುರಸಭೆ ಮತ್ತು ಪಟ್ಟಣ ಪಂಚಾಯತ್‌ಗಳಲ್ಲಿ ಒಮ್ಮೆಲೆ ಪಾವತಿಗೆ 5% ರಿಯಾಯಿತಿ (DMA ಆದೇಶದ ಪ್ರಕಾರ).",
        "note_en": "Check your specific ULB notice",
        "note_kn": "ನಿಮ್ಮ ನಗರಸಭೆ/ಪುರಸಭೆಯ ಸೂಚನೆ ಪರಿಶೀಲಿಸಿ",
    },
    {
        "id": "panchatantra_q1",
        "portal_id": "panchatantra",
        "portal_name_en": "e-Swathu & Panchatantra 2.0",
        "portal_name_kn": "ಇ-ಸ್ವತ್ತು ಮತ್ತು ಪಂಚತಂತ್ರ 2.0",
        "portal_url": "https://panchatantra.karnataka.gov.in",
        "month": 6,
        "day": 30,
        "recurring": "yearly",
        "category": "rebate",
        "date_label_en": "April 1 – June 30 (Q1)",
        "date_label_kn": "ಏಪ್ರಿಲ್ 1 – ಜೂನ್ 30 (Q1)",
        "title_en": "Gram Panchayat Annual Tax Rebate Window",
        "title_kn": "ಗ್ರಾಮ ಪಂಚಾಯತ್ ವಾರ್ಷಿಕ ತೆರಿಗೆ ರಿಯಾಯಿತಿ ಅವಧಿ",
        "desc_en": "RDPR typically offers a 5% discount for full annual Gram Panchayat tax paid early in Q1 via Panchatantra / Bapuji Seva Kendra.",
        "desc_kn": "ಮೊದಲ ತ್ರೈಮಾಸಿಕದಲ್ಲಿ ಪಂಚತಂತ್ರ / ಬಾಪೂಜಿ ಸೇವಾ ಕೇಂದ್ರದ ಮೂಲಕ ಪೂರ್ಣ ಗ್ರಾಮ ಪಂಚಾಯತ್ ತೆರಿಗೆ ಪಾವತಿಸಿದರೆ 5% ರಿಯಾಯಿತಿ.",
        "note_en": "Verify annual RDPR extension circular",
        "note_kn": "RDPR ವಾರ್ಷಿಕ ಸುತ್ತೋಲೆ ಪರಿಶೀಲಿಸಿ",
    },
    {
        "id": "karnatakaone_rebate",
        "portal_id": "karnatakaone",
        "portal_name_en": "KarnatakaOne",
        "portal_name_kn": "ಕರ್ನಾಟಕ ಒನ್",
        "portal_url": "https://www.karnatakaone.gov.in",
        "month": 5,
        "day": 31,
        "recurring": "yearly",
        "category": "window",
        "date_label_en": "Before May 31 (Yearly)",
        "date_label_kn": "ಮೇ 31 ರ ಒಳಗೆ (ಪ್ರತಿ ವರ್ಷ)",
        "title_en": "Pay Urban Property Tax Early at KarnatakaOne",
        "title_kn": "ಕರ್ನಾಟಕ ಒನ್ ಕೇಂದ್ರಗಳಲ್ಲಿ ಮುಂಚಿತ ತೆರಿಗೆ ಪಾವತಿ",
        "desc_en": "Pay BBMP or municipal property tax online or at citizen centers before the May 31 window to capture the 5% rebate.",
        "desc_kn": "5% ರಿಯಾಯಿತಿ ಪಡೆಯಲು ಮೇ 31 ರ ಒಳಗೆ ಆನ್‌ಲೈನ್ ಅಥವಾ ಕರ್ನಾಟಕ ಒನ್ ಕೇಂದ್ರಗಳಲ್ಲಿ ತೆರಿಗೆ ಪಾವತಿಸಿ.",
        "note_en": "Carry last year's receipt or PID",
        "note_kn": "ಕಳೆದ ವರ್ಷದ ರಸೀದಿ ಅಥವಾ PID ಜೊತೆಗಿರಲಿ",
    },
    {
        "id": "ptax_annual",
        "portal_id": "ptax",
        "portal_name_en": "e-Prerana (Professional Tax)",
        "portal_name_kn": "ಇ-ಪ್ರೇರಣಾ (ವೃತ್ತಿ ತೆರಿಗೆ)",
        "portal_url": "https://ptax.karnataka.gov.in",
        "month": 4,
        "day": 30,
        "recurring": "yearly",
        "category": "filing",
        "date_label_en": "April 30 (Yearly)",
        "date_label_kn": "ಏಪ್ರಿಲ್ 30 (ಪ್ರತಿ ವರ್ಷ)",
        "title_en": "Annual Enrollment / Compliance Checkpoint (PTEC)",
        "title_kn": "ವಾರ್ಷಿಕ ನೋಂದಣಿ / ಅನುಸರಣೆ ದಿನಾಂಕ (PTEC)",
        "desc_en": "Annual compliance deadline checkpoint for eligible registered professionals & self-employed PTEC holders.",
        "desc_kn": "ನೋಂದಾಯಿತ ವೃತ್ತಿಪರರು ಮತ್ತು PTEC ಹೊಂದಿರುವವರಿಗೆ ವಾರ್ಷಿಕ ತೆರಿಗೆ ಅನುಸರಣೆ ದಿನಾಂಕ.",
        "note_en": "Verify category rules on ptax.karnataka.gov.in",
        "note_kn": "ptax.karnataka.gov.in ನಲ್ಲಿ ವರ್ಗದ ನಿಯಮಗಳನ್ನು ಪರಿಶೀಲಿಸಿ",
    },
    {
        "id": "ptax_monthly",
        "portal_id": "ptax",
        "portal_name_en": "e-Prerana (Professional Tax)",
        "portal_name_kn": "ಇ-ಪ್ರೇರಣಾ (ವೃತ್ತಿ ತೆರಿಗೆ)",
        "portal_url": "https://ptax.karnataka.gov.in",
        "month": 0,
        "day": 20,
        "recurring": "monthly",
        "category": "filing",
        "date_label_en": "20th of Every Month",
        "date_label_kn": "ಪ್ರತಿ ತಿಂಗಳ 20 ರಂದು",
        "title_en": "Monthly Professional Tax Return & Payment (PTRC)",
        "title_kn": "ಮಾಸಿಕ ವೃತ್ತಿ ತೆರಿಗೆ ರಿಟರ್ನ್ ಮತ್ತು ಪಾವತಿ (PTRC)",
        "desc_en": "Employers must file the monthly return and remit employee salary PT deductions by the 20th of the following month.",
        "desc_kn": "ಉದ್ಯೋಗಿಗಳ ವೇತನದಿಂದ ಕಡಿತಗೊಳಿಸಿದ ವೃತ್ತಿ ತೆರಿಗೆಯನ್ನು ಮುಂದಿನ ತಿಂಗಳ 20 ರ ಒಳಗೆ ಪಾವತಿಸಿ ರಿಟರ್ನ್ ಸಲ್ಲಿಸಬೇಕು.",
        "note_en": "Recurring every month",
        "note_kn": "ಪ್ರತಿ ತಿಂಗಳು ಮರುಕಳಿಸುತ್ತದೆ",
    },
]


def enrich_important_dates():
    """Adds live next_date and days_away relative to today for every tax date."""
    from datetime import date as _date
    today = _date.today()
    items = []
    for d in TAX_DATES_CALENDAR:
        entry = dict(d)
        if d["recurring"] == "monthly":
            y, m, day = today.year, today.month, d["day"]
            try:
                nxt = _date(y, m, day)
            except ValueError:
                nxt = _date(y, m, 20)
            if nxt < today:
                if m == 12:
                    nxt = _date(y + 1, 1, day)
                else:
                    nxt = _date(y, m + 1, day)
        else:
            nxt = _date(today.year, d["month"], d["day"])
            if nxt < today:
                nxt = _date(today.year + 1, d["month"], d["day"])
        entry["next_date"] = nxt.isoformat()
        entry["days_away"] = (nxt - today).days
        items.append(entry)
    items.sort(key=lambda x: x["days_away"])
    return items


class KarTaxHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        # Clean concise request logs
        print(f"[{datetime.now().strftime('%H:%M:%S')}] {args[0]}")

    def _send_json(self, payload, status=200):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        length = int(self.headers.get("Content-Length", 0))
        if length == 0:
            return {}
        raw = self.rfile.read(length).decode("utf-8")
        return json.loads(raw) if raw else {}

    def _get_auth_user(self):
        auth_header = self.headers.get("Authorization", "")
        token = auth_header.replace("Bearer ", "").strip()
        if not token:
            return None
        conn = get_conn()
        row = conn.execute(
            """
            SELECT u.* FROM sessions s
            JOIN users u ON u.phone = s.phone
            WHERE s.token = ?
            """,
            (token,),
        ).fetchone()
        conn.close()
        return dict_from_row(row)

    def _require_user(self):
        user = self._get_auth_user()
        if not user:
            self._send_json({"error": "Authentication required. Please login with Phone + OTP."}, 401)
            return None
        return user

    def _serve_static(self, rel_path):
        if rel_path == "" or rel_path == "/":
            rel_path = "index.html"
        safe_path = os.path.normpath(rel_path).lstrip("\\/")
        full_path = os.path.join(STATIC_DIR, safe_path)
        if not full_path.startswith(STATIC_DIR) or not os.path.isfile(full_path):
            full_path = os.path.join(STATIC_DIR, "index.html")
        mime, _ = mimetypes.guess_type(full_path)
        if full_path.endswith(".js"):
            mime = "application/javascript; charset=utf-8"
        elif full_path.endswith(".css"):
            mime = "text/css; charset=utf-8"
        elif full_path.endswith(".html"):
            mime = "text/html; charset=utf-8"
        with open(full_path, "rb") as f:
            data = f.read()
        self.send_response(200)
        self.send_header("Content-Type", mime or "application/octet-stream")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _build_bootstrap(self, user):
        conn = get_conn()
        phone = user["phone"]
        props = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM properties WHERE phone = ? ORDER BY id ASC", (phone,)
            ).fetchall()
        ]
        payments = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM payments WHERE phone = ? ORDER BY id DESC LIMIT 30", (phone,)
            ).fetchall()
        ]
        notifications = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM notifications WHERE phone = ? ORDER BY id DESC LIMIT 30", (phone,)
            ).fetchall()
        ]
        chats = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM chat_messages WHERE phone = ? ORDER BY id ASC LIMIT 60", (phone,)
            ).fetchall()
        ]
        conn.close()

        deadline = get_rebate_deadline_status(user.get("custom_deadline"))
        # Compute default tax estimates for each property
        for p in props:
            p["tax_estimate"] = calculate_property_tax(
                zone=p["zone"],
                usage=p["usage"],
                built_up_area=p["built_up_area"],
                parking_area=p["parking_area"],
                building_age=p["building_age"],
                payment_timing="early" if deadline["in_rebate_period"] else "standard",
            )

        return {
            "user": user,
            "properties": props,
            "payments": payments,
            "notifications": notifications,
            "chats": chats,
            "portals": OFFICIAL_PORTALS,
            "important_dates": enrich_important_dates(),
            "localities": LOCALITY_DIRECTORY,
            "bbmp_zones": BBMP_ZONES,
            "karnataka_ulbs": KARNATAKA_ULBS,
            "directory_links": OFFICIAL_DIRECTORY_LINKS,
            "zones": UAV_RATES,
            "deadline": deadline,
        }

    # ----------------- GET ROUTES -----------------
    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/api/health":
            return self._send_json({"ok": True, "service": "KarTaxEase", "sms_provider": get_active_provider()})

        if path == "/api/portals":
            return self._send_json({
                "portals": OFFICIAL_PORTALS,
                "important_dates": enrich_important_dates(),
                "zones": UAV_RATES,
            })

        if path == "/api/bootstrap":
            user = self._require_user()
            if not user:
                return
            return self._send_json(self._build_bootstrap(user))

        if path == "/api/geo/detect":
            qs = parse_qs(parsed.query)
            try:
                lat = float(qs.get("lat", ["12.9719"])[0])
                lng = float(qs.get("lng", ["77.6412"])[0])
            except ValueError:
                return self._send_json({"error": "Invalid coordinates"}, 400)
            return self._send_json(detect_zone_from_coords(lat, lng))

        if path == "/api/geo/lookup":
            qs = parse_qs(parsed.query)
            query = qs.get("q", [""])[0]
            return self._send_json(lookup_locality_by_text(query))

        if path == "/api/directory":
            return self._send_json({
                "bbmp_zones": BBMP_ZONES,
                "karnataka_ulbs": KARNATAKA_ULBS,
                "official_links": OFFICIAL_DIRECTORY_LINKS,
            })

        if path == "/api/directory/search":
            qs = parse_qs(parsed.query)
            query = qs.get("q", [""])[0]
            return self._send_json(search_wards_and_subareas(query))

        # Static frontend assets
        return self._serve_static(path.lstrip("/"))

    # ----------------- POST ROUTES -----------------
    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path
        try:
            data = self._read_json()
        except json.JSONDecodeError:
            return self._send_json({"error": "Invalid JSON body"}, 400)

        # 1. SEND OTP
        if path == "/api/auth/send-otp":
            phone = "".join(c for c in str(data.get("phone", "")) if c.isdigit())
            if len(phone) != 10:
                return self._send_json(
                    {"error": "Please enter a valid 10-digit registered mobile number."}, 400
                )
            otp = f"{random.randint(100000, 999999)}"
            expires_at = (datetime.now() + timedelta(minutes=5)).isoformat()

            conn = get_conn()
            conn.execute(
                "INSERT OR REPLACE INTO otp_codes (phone, otp, expires_at) VALUES (?, ?, ?)",
                (phone, otp, expires_at),
            )
            existing = conn.execute("SELECT name FROM users WHERE phone = ?", (phone,)).fetchone()
            conn.commit()
            conn.close()

            sms_res = send_otp_sms(phone, otp)
            if sms_res["sent_real_sms"]:
                print(f"[OTP SMS] Sent real OTP to +91 {phone} via {sms_res['provider']}")
                return self._send_json({
                    "ok": True,
                    "phone": phone,
                    "mode": "sms",
                    "provider": sms_res["provider"],
                    "message": sms_res["message"],
                    "registered_user": existing["name"] if existing else None,
                    "expires_in_seconds": 300,
                })

            print(f"[OTP DEMO] +91 {phone} -> {otp} ({sms_res['message']})")
            return self._send_json({
                "ok": True,
                "phone": phone,
                "mode": "demo",
                "provider": sms_res["provider"],
                "message": sms_res["message"],
                "demo_otp": otp,  # Shown only in Demo Mode when no SMS gateway is configured
                "registered_user": existing["name"] if existing else None,
                "expires_in_seconds": 300,
            })

        # 2. VERIFY OTP & LOGIN
        if path == "/api/auth/verify-otp":
            phone = "".join(c for c in str(data.get("phone", "")) if c.isdigit())
            otp_input = str(data.get("otp", "")).strip()
            lang = "kn" if data.get("language") == "kn" else "en"

            conn = get_conn()
            row = conn.execute("SELECT otp, expires_at FROM otp_codes WHERE phone = ?", (phone,)).fetchone()
            if not row or row["otp"] != otp_input:
                conn.close()
                return self._send_json({"error": "Invalid OTP. Please check the 6-digit code and try again."}, 400)
            if datetime.fromisoformat(row["expires_at"]) < datetime.now():
                conn.close()
                return self._send_json({"error": "OTP expired. Please request a new OTP."}, 400)

            # Create user + starter property if brand-new phone number
            u = conn.execute("SELECT * FROM users WHERE phone = ?", (phone,)).fetchone()
            if not u:
                name = str(data.get("name", "")).strip() or f"Citizen {phone[-4:]}"
                soon_deadline = (datetime.now().date() + timedelta(days=5)).isoformat()
                conn.execute(
                    "INSERT INTO users (phone, name, language, reminder_days, custom_deadline) VALUES (?, ?, ?, ?, ?)",
                    (phone, name, lang, 5, soon_deadline),
                )
                conn.execute(
                    """
                    INSERT INTO properties (
                        phone, nickname, pid_masked, address, zone, ward, usage,
                        built_up_area, parking_area, building_age, latitude, longitude, geo_verified_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        phone,
                        "My Bengaluru Home",
                        f"•••-••••-{phone[-4:]}",
                        "Sample Address, Bengaluru (Geo-tag to update)",
                        "B",
                        "Ward 112",
                        "self_occupied",
                        1200,
                        120,
                        6,
                        12.9756,
                        77.5946,
                        datetime.now().strftime("%Y-%m-%d %H:%M"),
                    ),
                )
            else:
                conn.execute("UPDATE users SET language = ? WHERE phone = ?", (lang, phone))

            token = secrets.token_hex(24)
            conn.execute("INSERT INTO sessions (token, phone) VALUES (?, ?)", (token, phone))
            conn.execute("DELETE FROM otp_codes WHERE phone = ?", (phone,))
            user = dict_from_row(conn.execute("SELECT * FROM users WHERE phone = ?", (phone,)).fetchone())
            conn.commit()
            conn.close()

            payload = self._build_bootstrap(user)
            payload["token"] = token
            return self._send_json(payload)

        # 3. LOGOUT
        if path == "/api/auth/logout":
            auth_header = self.headers.get("Authorization", "")
            token = auth_header.replace("Bearer ", "").strip()
            if token:
                conn = get_conn()
                conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
                conn.commit()
                conn.close()
            return self._send_json({"ok": True})

        # 4. TAX CALCULATION (public endpoint so anyone can explore)
        if path == "/api/calculate":
            result = calculate_property_tax(
                zone=data.get("zone", "B"),
                usage=data.get("usage", "self_occupied"),
                built_up_area=data.get("built_up_area", 1200),
                parking_area=data.get("parking_area", 0),
                building_age=data.get("building_age", 8),
                payment_timing=data.get("payment_timing", "early"),
                months_late=data.get("months_late", 0),
                assessment_year=data.get("assessment_year", "2026-27"),
            )
            return self._send_json(result)

        # Protected routes below require a valid session token
        user = self._require_user()
        if not user:
            return
        phone = user["phone"]

        # 5. UPDATE PREFERENCES (Language, Reminders, Pre-Reminder Mode)
        if path == "/api/user/preferences":
            conn = get_conn()
            lang = "kn" if data.get("language", user["language"]) == "kn" else "en"
            reminder_days = int(data.get("reminder_days", user["reminder_days"]))
            if reminder_days not in (3, 5, 7):
                reminder_days = 5
            notify_in_app = 1 if data.get("notify_in_app", user["notify_in_app"]) else 0
            notify_sms = 1 if data.get("notify_sms", user["notify_sms"]) else 0
            notify_whatsapp = 1 if data.get("notify_whatsapp", user["notify_whatsapp"]) else 0
            pre_mode = data.get("pre_reminder_mode", user["pre_reminder_mode"])
            if pre_mode not in ("ask_before_pay", "draft_only", "manual_only"):
                pre_mode = "ask_before_pay"
            custom_deadline = data.get("custom_deadline", user.get("custom_deadline"))
            if custom_deadline == "":
                custom_deadline = None

            conn.execute(
                """
                UPDATE users
                SET language = ?, reminder_days = ?, notify_in_app = ?, notify_sms = ?,
                    notify_whatsapp = ?, pre_reminder_mode = ?, custom_deadline = ?
                WHERE phone = ?
                """,
                (lang, reminder_days, notify_in_app, notify_sms, notify_whatsapp, pre_mode, custom_deadline, phone),
            )
            updated = dict_from_row(conn.execute("SELECT * FROM users WHERE phone = ?", (phone,)).fetchone())
            conn.commit()
            conn.close()
            return self._send_json({
                "ok": True,
                "user": updated,
                "deadline": get_rebate_deadline_status(updated.get("custom_deadline")),
            })

        # 6. SAVE GEO-TAGGED PROPERTY
        if path == "/api/properties/geotag":
            prop_id = data.get("id")
            lat = float(data.get("latitude", 12.9719))
            lng = float(data.get("longitude", 77.6412))
            detected = detect_zone_from_coords(lat, lng)
            zone = str(data.get("zone") or detected["zone"]).upper()
            if zone not in UAV_RATES:
                zone = detected["zone"]
            ward = str(data.get("ward") or detected["ward"]).strip()
            nickname = str(data.get("nickname") or "Geo-Tagged Property").strip()
            address = str(data.get("address") or f"Near {detected['sample_areas'].split(',')[0]}, Bengaluru").strip()
            usage = data.get("usage", "self_occupied")
            if usage not in ("self_occupied", "tenanted", "commercial"):
                usage = "self_occupied"
            built_up_area = max(100.0, float(data.get("built_up_area", 1200)))
            parking_area = max(0.0, float(data.get("parking_area", 0)))
            building_age = max(0, int(data.get("building_age", 5)))
            photo_name = str(data.get("photo_name", ""))[:120]
            photo_data = str(data.get("photo_data", ""))[:600000]  # limit ~600KB base64 preview
            verified_at = datetime.now().strftime("%Y-%m-%d %H:%M")

            conn = get_conn()
            if prop_id:
                conn.execute(
                    """
                    UPDATE properties
                    SET nickname=?, address=?, zone=?, ward=?, usage=?, built_up_area=?,
                        parking_area=?, building_age=?, latitude=?, longitude=?,
                        photo_name=CASE WHEN ? != '' THEN ? ELSE photo_name END,
                        photo_data=CASE WHEN ? != '' THEN ? ELSE photo_data END,
                        geo_verified_at=?
                    WHERE id=? AND phone=?
                    """,
                    (
                        nickname, address, zone, ward, usage, built_up_area,
                        parking_area, building_age, lat, lng,
                        photo_name, photo_name, photo_data, photo_data,
                        verified_at, int(prop_id), phone,
                    ),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO properties (
                        phone, nickname, pid_masked, address, zone, ward, usage,
                        built_up_area, parking_area, building_age, latitude, longitude,
                        photo_name, photo_data, geo_verified_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        phone, nickname, f"•••-••••-{random.randint(1000, 9999)}", address,
                        zone, ward, usage, built_up_area, parking_area, building_age,
                        lat, lng, photo_name, photo_data, verified_at,
                    ),
                )
            conn.commit()
            conn.close()
            return self._send_json(self._build_bootstrap(user))

        # 7. AI AGENT CHAT & APPROVAL-GATED PAYMENT
        if path == "/api/agent/chat":
            message = str(data.get("message", "")).strip()
            lang = "kn" if data.get("language", user["language"]) == "kn" else "en"
            prop_id = data.get("property_id")
            custom_calc = data.get("custom_calc")

            if not message:
                return self._send_json({"error": "Message cannot be empty"}, 400)

            conn = get_conn()
            props = [
                dict(r)
                for r in conn.execute("SELECT * FROM properties WHERE phone = ? ORDER BY id ASC", (phone,)).fetchall()
            ]
            active_prop = None
            if prop_id:
                for p in props:
                    if str(p["id"]) == str(prop_id):
                        active_prop = p
                        break
            if not active_prop and props:
                active_prop = props[0]

            # Save user message
            conn.execute(
                "INSERT INTO chat_messages (phone, sender, message, lang) VALUES (?, 'user', ?, ?)",
                (phone, message, lang),
            )

            result = generate_agent_response(
                user_message=message,
                lang=lang,
                user=user,
                properties=props,
                active_property=active_prop,
                custom_calc=custom_calc,
            )

            card_type = ""
            card_id = None

            if result["create_payment_approval"] and result["payment_payload"]:
                pay = result["payment_payload"]
                cur = conn.execute(
                    """
                    INSERT INTO payments (
                        phone, property_id, property_name, amount, base_tax, total_cess,
                        rebate_amount, penalty_amount, payment_method, payer_note, source, status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'ai_agent', 'pending_approval')
                    """,
                    (
                        phone, pay["property_id"], pay["property_name"], pay["amount"],
                        pay["base_tax"], pay["total_cess"], pay["rebate_amount"],
                        pay["penalty_amount"], pay["payment_method"], pay["payer_note"],
                    ),
                )
                card_type = "approval"
                card_id = cur.lastrowid

            conn.execute(
                "INSERT INTO chat_messages (phone, sender, message, lang, card_type, card_id) VALUES (?, 'agent', ?, ?, ?, ?)",
                (phone, result["reply"], lang, card_type, card_id),
            )
            conn.commit()
            conn.close()
            return self._send_json(self._build_bootstrap(user))

        # 8. APPROVE / REJECT AI PAYMENT REQUEST
        if path == "/api/payments/decide":
            payment_id = int(data.get("payment_id", 0))
            decision = data.get("decision", "")  # approve | reject
            method_override = data.get("payment_method")
            lang = user.get("language", "en")

            conn = get_conn()
            pay = conn.execute(
                "SELECT * FROM payments WHERE id = ? AND phone = ?", (payment_id, phone)
            ).fetchone()
            if not pay:
                conn.close()
                return self._send_json({"error": "Payment request not found"}, 404)
            if pay["status"] != "pending_approval":
                conn.close()
                return self._send_json({"error": "This payment request was already processed."}, 400)

            now_str = datetime.now().strftime("%Y-%m-%d %H:%M")

            if decision == "approve":
                receipt = f"KTE-{datetime.now().year}-{random.randint(100000, 999999)}"
                method = method_override or pay["payment_method"]
                conn.execute(
                    "UPDATE payments SET status='paid', receipt_no=?, payment_method=?, decided_at=? WHERE id=?",
                    (receipt, method, now_str, payment_id),
                )
                if pay["property_id"]:
                    conn.execute(
                        "UPDATE properties SET payment_status='paid', last_paid_receipt=?, last_paid_at=? WHERE id=? AND phone=?",
                        (receipt, now_str, pay["property_id"], phone),
                    )
                msg = (
                    f"ಪಾವತಿ ಯಶಸ್ವಿಯಾಗಿದೆ! **₹{pay['amount']:,.2f}** ಮೊತ್ತವನ್ನು **{pay['property_name']}** ಆಸ್ತಿಗೆ ({method}) ಪಾವತಿಸಲಾಗಿದೆ.\nರಸೀದಿ ಸಂಖ್ಯೆ: `{receipt}`"
                    if lang == "kn"
                    else f"Payment approved & completed! **₹{pay['amount']:,.2f}** paid for **{pay['property_name']}** via **{method}**.\nReceipt No: `{receipt}`"
                )
                conn.execute(
                    "INSERT INTO chat_messages (phone, sender, message, lang, card_type, card_id) VALUES (?, 'agent', ?, ?, 'receipt', ?)",
                    (phone, msg, lang, payment_id),
                )
                conn.execute(
                    """
                    INSERT INTO notifications (phone, kind, title_en, title_kn, body_en, body_kn, channel)
                    VALUES (?, 'receipt', ?, ?, ?, ?, ?)
                    """,
                    (
                        phone,
                        f"Receipt Issued: {receipt}",
                        f"ರಸೀದಿ ಬಿಡುಗಡೆ: {receipt}",
                        f"Tax payment of ₹{pay['amount']:,.2f} for {pay['property_name']} was approved by you and completed.",
                        f"{pay['property_name']} ಆಸ್ತಿಗೆ ₹{pay['amount']:,.2f} ತೆರಿಗೆ ಪಾವತಿ ನಿಮ್ಮ ಅನುಮೋದನೆಯೊಂದಿಗೆ ಪೂರ್ಣಗೊಂಡಿದೆ.",
                        "In-App, SMS, WhatsApp",
                    ),
                )
            elif decision == "reject":
                conn.execute(
                    "UPDATE payments SET status='cancelled', decided_at=? WHERE id=?",
                    (now_str, payment_id),
                )
                msg = (
                    f"ಸರಿ! **{pay['property_name']}** ಆಸ್ತಿಯ **₹{pay['amount']:,.2f}** ಪಾವತಿಯನ್ನು ರದ್ದುಗೊಳಿಸಲಾಗಿದೆ. ಯಾವುದೇ ಹಣ ಕಡಿತವಾಗಿಲ್ಲ."
                    if lang == "kn"
                    else f"Cancelled! No money was charged for **{pay['property_name']}** (₹{pay['amount']:,.2f}). Ask anytime when you're ready."
                )
                conn.execute(
                    "INSERT INTO chat_messages (phone, sender, message, lang) VALUES (?, 'agent', ?, ?)",
                    (phone, msg, lang),
                )
            else:
                conn.close()
                return self._send_json({"error": "Invalid decision"}, 400)

            conn.commit()
            conn.close()
            return self._send_json(self._build_bootstrap(user))

        # 9. TRIGGER DEMO REMINDER ALERT (3/5/7 days) + PRE-REMINDER AI CHECK
        if path == "/api/reminders/simulate":
            conn = get_conn()
            days = int(data.get("reminder_days", user["reminder_days"]))
            if days not in (3, 5, 7):
                days = user["reminder_days"]

            channels = []
            if user["notify_in_app"]:
                channels.append("In-App")
            if user["notify_sms"]:
                channels.append("SMS")
            if user["notify_whatsapp"]:
                channels.append("WhatsApp")
            ch_str = ", ".join(channels) if channels else "In-App"

            prop = conn.execute(
                "SELECT * FROM properties WHERE phone = ? ORDER BY id ASC LIMIT 1", (phone,)
            ).fetchone()
            savings = 0.0
            prop_name = "your property"
            if prop:
                calc = calculate_property_tax(
                    zone=prop["zone"],
                    usage=prop["usage"],
                    built_up_area=prop["built_up_area"],
                    parking_area=prop["parking_area"],
                    building_age=prop["building_age"],
                    payment_timing="early",
                )
                savings = calc["potential_rebate"]
                prop_name = prop["nickname"]

            # Create early reminder notification
            conn.execute(
                """
                INSERT INTO notifications (
                    phone, kind, title_en, title_kn, body_en, body_kn, channel, requires_action, action_status
                ) VALUES (?, 'rebate_alert', ?, ?, ?, ?, ?, 1, 'pending')
                """,
                (
                    phone,
                    f"{days}-Day Early Rebate Alert ({prop_name})",
                    f"{days}-ದಿನದ ಮುಂಚಿತ ರಿಯಾಯಿತಿ ಎಚ್ಚರಿಕೆ ({prop_name})",
                    f"Only {days} days left to claim your 5% early payment rebate (save ₹{savings:,.2f}). Would you like our AI Agent to prepare payment for your approval?",
                    f"5% ಮುಂಚಿತ ಪಾವತಿ ರಿಯಾಯಿತಿ ಪಡೆಯಲು ಕೇವಲ {days} ದಿನಗಳು ಬಾಕಿ ಇವೆ (₹{savings:,.2f} ಉಳಿತಾಯ). ನಿಮ್ಮ ಅನುಮೋದನೆಗಾಗಿ AI ಏಜೆಂಟ್ ಪಾವತಿಯನ್ನು ಸಿದ್ಧಪಡಿಸಬೇಕೆ?",
                    ch_str,
                ),
            )
            # Also save a proactive AI message asking for consent
            lang = user.get("language", "en")
            ai_prompt = (
                f"🔔 **{days}-ದಿನದ ಮುಂಚಿತ ರಿಯಾಯಿತಿ ಎಚ್ಚರಿಕೆ!**\n**{prop_name}** ಆಸ್ತಿಯ 5% ರಿಯಾಯಿತಿ (₹{savings:,.2f} ಉಳಿತಾಯ) ಮುಗಿಯಲು {days} ದಿನ ಬಾಕಿ ಇದೆ.\nನಾನು ನಿಮ್ಮ ಅನುಮೋದನೆಗಾಗಿ ಪಾವತಿಯನ್ನು ಸಿದ್ಧಪಡಿಸಬೇಕೆ? ('ತೆರಿಗೆ ಪಾವತಿಸಿ' ಎಂದು ಉತ್ತರಿಸಿ ಅಥವಾ ಪೋರ್ಟಲ್ ಬಳಸಿ.)"
                if lang == "kn"
                else f"🔔 **{days}-Day Early Rebate Alert!**\nOnly **{days} days** remain to save **₹{savings:,.2f}** (5% early rebate) on **{prop_name}**.\nWould you like me to draft the payment for your approval now, or wait until you decide?"
            )
            conn.execute(
                "INSERT INTO chat_messages (phone, sender, message, lang) VALUES (?, 'agent', ?, ?)",
                (phone, ai_prompt, lang),
            )
            conn.commit()
            conn.close()
            return self._send_json(self._build_bootstrap(user))

        # 10. RESPOND TO PRE-REMINDER CONSENT NOTIFICATION
        if path == "/api/notifications/respond":
            notif_id = int(data.get("notification_id", 0))
            action = data.get("action", "dismiss")  # authorize_draft | wait_manual | dismiss
            conn = get_conn()
            notif = conn.execute(
                "SELECT * FROM notifications WHERE id = ? AND phone = ?", (notif_id, phone)
            ).fetchone()
            if not notif:
                conn.close()
                return self._send_json({"error": "Notification not found"}, 404)

            conn.execute(
                "UPDATE notifications SET action_status = ?, requires_action = 0 WHERE id = ?",
                (action, notif_id),
            )

            # If user authorizes draft, create pending_approval card (still asks final approval!)
            if action == "authorize_draft":
                prop = conn.execute(
                    "SELECT * FROM properties WHERE phone = ? ORDER BY id ASC LIMIT 1", (phone,)
                ).fetchone()
                if prop:
                    calc = calculate_property_tax(
                        zone=prop["zone"],
                        usage=prop["usage"],
                        built_up_area=prop["built_up_area"],
                        parking_area=prop["parking_area"],
                        building_age=prop["building_age"],
                        payment_timing="early",
                    )
                    cur = conn.execute(
                        """
                        INSERT INTO payments (
                            phone, property_id, property_name, amount, base_tax, total_cess,
                            rebate_amount, penalty_amount, payment_method, payer_note, source, status
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'UPI (PhonePe / GPay / BHIM)', 'Pre-reminder consent', 'pre_reminder', 'pending_approval')
                        """,
                        (
                            phone, prop["id"], prop["nickname"], calc["final_payable"],
                            calc["base_tax"], calc["total_cess"], calc["rebate_amount"], 0.0,
                        ),
                    )
                    pid = cur.lastrowid
                    lang = user.get("language", "en")
                    msg = (
                        f"ನಿಮ್ಮ ಪೂರ್ವ-ಜ್ಞಾಪನೆ ಅನುಮತಿಯ ಪ್ರಕಾರ **{prop['nickname']}** ಆಸ್ತಿಗೆ ಪಾವತಿ ಕರಡು ಸಿದ್ಧಪಡಿಸಲಾಗಿದೆ. ಅಂತಿಮವಾಗಿ ಪಾವತಿಸಲು ಕೆಳಗಿನ ಕಾರ್ಡ್‌ನಲ್ಲಿ ಅನುಮೋದಿಸಿ."
                        if lang == "kn"
                        else f"As requested from your pre-reminder alert, I drafted payment for **{prop['nickname']}**. Please give final approval below before any charge occurs."
                    )
                    conn.execute(
                        "INSERT INTO chat_messages (phone, sender, message, lang, card_type, card_id) VALUES (?, 'agent', ?, ?, 'approval', ?)",
                        (phone, msg, lang, pid),
                    )

            conn.commit()
            conn.close()
            return self._send_json(self._build_bootstrap(user))

        # 11. CLEAR CHAT
        if path == "/api/agent/clear":
            conn = get_conn()
            conn.execute("DELETE FROM chat_messages WHERE phone = ?", (phone,))
            conn.commit()
            conn.close()
            return self._send_json(self._build_bootstrap(user))

        return self._send_json({"error": "Endpoint not found"}, 404)


def main():
    init_db()
    port = int(os.environ.get("PORT", 8000))
    server = ThreadingHTTPServer(("0.0.0.0", port), KarTaxHandler)
    print("=" * 56)
    print("  KarTaxEase — Karnataka Property Tax App Prototype")
    print("=" * 56)
    print(f"  Server running at: http://localhost:{port}")
    print(f"  SMS OTP Gateway : {get_active_provider().upper()} (run `python setup_sms.py` to configure)")
    print("  Demo phone numbers:")
    print("    • 9876543210 (Rajesh Kumar — English default)")
    print("    • 9845012345 (Kavitha Shetty — Kannada default)")
    print("  Press Ctrl+C to stop.")
    print("=" * 56)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
        server.server_close()
        sys.exit(0)


if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", 8000))
    server = ThreadingHTTPServer(("0.0.0.0", port), YourHandlerClassName)
    print(f"Server running at http://0.0.0.0:{port}")
    server.serve_forever()
