"""
tax_calculator.py
-----------------
Pure Python implementation of the Karnataka / BBMP Property Tax
Unit Area Value (UAV) Self-Assessment Scheme (SAS) formula.

Formula:
    G = (Built-up Area * UAV Rate * 10) + (Parking Area * UAV Rate * 0.5 * 10)
    I = G * Depreciation Rate (based on building age)
    Net Annual Value = G - I
    Base Tax = Net Annual Value * Tax Rate (20% Residential / 25% Commercial)
    Cess = Base Tax * 24% (Health 15% + Library 6% + Beggary 3%)
    Total Before Adjustment = Base Tax + Cess
    Early Payment Rebate = 5% discount (if paid on or before May 31)
    Late Penalty = 2% per month interest (if paid after deadline)

Note: Prototype/educational rates inspired by BBMP zones A-F.
"""

from datetime import date

# Zone-wise illustrative UAV rates (INR per sq. ft. per month)
# Self-Occupied residential rates are lower than Tenanted and Commercial.
UAV_RATES = {
    "A": {
        "name_en": "Zone A (Prime / CBD)",
        "name_kn": "ವಲಯ A (ಪ್ರಮುಖ / ಕೇಂದ್ರ ಪ್ರದೇಶ)",
        "self_occupied": 2.50,
        "tenanted": 5.00,
        "commercial": 10.00,
        "areas": "MG Road, Indiranagar, Koramangala, Sadashivanagar",
    },
    "B": {
        "name_en": "Zone B (Well-Developed Urban)",
        "name_kn": "ವಲಯ B (ಅಭಿವೃದ್ಧಿ ಹೊಂದಿದ ನಗರ)",
        "self_occupied": 2.00,
        "tenanted": 4.00,
        "commercial": 8.00,
        "areas": "Jayanagar, Malleshwaram, HSR Layout, Rajajinagar",
    },
    "C": {
        "name_en": "Zone C (Developing Urban)",
        "name_kn": "ವಲಯ C (ಅಭಿವೃದ್ಧಿಶೀಲ ನಗರ)",
        "self_occupied": 1.60,
        "tenanted": 3.20,
        "commercial": 6.40,
        "areas": "Whitefield, Hebbal, Vijayanagar, Banashankari",
    },
    "D": {
        "name_en": "Zone D (Outer Residential)",
        "name_kn": "ವಲಯ D (ಹೊರವಲಯ ವಸತಿ ಪ್ರದೇಶ)",
        "self_occupied": 1.25,
        "tenanted": 2.50,
        "commercial": 5.00,
        "areas": "Yelahanka, KR Puram, RR Nagar, Electronic City",
    },
    "E": {
        "name_en": "Zone E (Peripheral Layouts)",
        "name_kn": "ವಲಯ E (ಪರಿಧಿಯ ಬಡಾವಣೆಗಳು)",
        "self_occupied": 1.00,
        "tenanted": 2.00,
        "commercial": 4.00,
        "areas": "Kengeri, Devanahalli Outskirts, Bommanahalli East",
    },
    "F": {
        "name_en": "Zone F (Newly Added / Semi-Urban)",
        "name_kn": "ವಲಯ F (ಹೊಸದಾಗಿ ಸೇರ್ಪಡೆಯಾದ / ಅರೆ-ನಗರ)",
        "self_occupied": 0.80,
        "tenanted": 1.60,
        "commercial": 3.20,
        "areas": "Anekal Border, Nelamangala Road, Outer Villages",
    },
}

# Cess breakdown as percentage of Base Tax (total 24%)
HEALTH_CESS_RATE = 0.15
LIBRARY_CESS_RATE = 0.06
BEGGARY_CESS_RATE = 0.03
TOTAL_CESS_RATE = HEALTH_CESS_RATE + LIBRARY_CESS_RATE + BEGGARY_CESS_RATE

# Rebate & penalty rules
EARLY_REBATE_RATE = 0.05       # 5% discount for early full payment
MONTHLY_PENALTY_RATE = 0.02    # 2% per month interest for late payment


def get_depreciation_rate(building_age_years: int) -> float:
    """
    Returns depreciation allowance percentage based on building age.
    """
    age = max(0, int(building_age_years))
    if age < 5:
        return 0.05
    if age < 10:
        return 0.10
    if age < 15:
        return 0.15
    if age < 20:
        return 0.20
    if age < 30:
        return 0.30
    if age < 40:
        return 0.40
    if age < 50:
        return 0.50
    if age < 60:
        return 0.60
    return 0.70


# Bengaluru Locality Directory for instant auto-detection from Property Name / Address
# Includes English & Kannada keywords, realistic BBMP Ward, Zone (A-F), and GPS coordinates.
LOCALITY_DIRECTORY = [
    {"name": "MG Road", "kn": "ಎಂಜಿ ರಸ್ತೆ", "zone": "A", "ward": "Ward 111", "lat": 12.9756, "lng": 77.6066, "aliases": ["mg road", "mahatma gandhi", "brigade", "church street", "ashok nagar", "ఎంజి"]},
    {"name": "Indiranagar", "kn": "ಇಂದಿರಾನಗರ", "zone": "A", "ward": "Ward 80", "lat": 12.9719, "lng": 77.6412, "aliases": ["indiranagar", "indira nagar", "hal 2nd", "hal stage", "cmh road", "100 feet road", "12th main", "ಇಂದಿರಾನಗರ"]},
    {"name": "Koramangala", "kn": "ಕೋರಮಂಗಲ", "zone": "A", "ward": "Ward 151", "lat": 12.9352, "lng": 77.6245, "aliases": ["koramangala", "sony world", "ejipura", "ಕೋರಮಂಗಲ"]},
    {"name": "Sadashivanagar", "kn": "ಸದಾಶಿವನಗರ", "zone": "A", "ward": "Ward 35", "lat": 13.0068, "lng": 77.5813, "aliases": ["sadashivanagar", "sadashiva nagar", "sankey", "ಸದಾಶಿವನಗರ"]},
    {"name": "Shivajinagar", "kn": "ಶಿವಾಜಿನಗರ", "zone": "A", "ward": "Ward 92", "lat": 12.9857, "lng": 77.6057, "aliases": ["shivajinagar", "commercial street", "infantry", "ಶಿವಾಜಿನಗರ"]},
    {"name": "Ulsoor", "kn": "ಹಲಸೂರು", "zone": "A", "ward": "Ward 90", "lat": 12.9817, "lng": 77.6285, "aliases": ["ulsoor", "halasuru", "cambridge layout", "ಹಲಸೂರು"]},
    {"name": "Domlur", "kn": "ದೊಮ್ಮಲೂರು", "zone": "A", "ward": "Ward 112", "lat": 12.9609, "lng": 77.6387, "aliases": ["domlur", "dommalur", "ದೊಮ್ಮಲೂರು"]},
    {"name": "Richmond Town", "kn": "ರಿಚ್ಮಂಡ್ ಟೌನ್", "zone": "A", "ward": "Ward 117", "lat": 12.9660, "lng": 77.5990, "aliases": ["richmond", "langford", "shanthinagar", "shanti nagar", "ರಿಚ್ಮಂಡ್"]},
    {"name": "Jayanagar", "kn": "ಜಯನಗರ", "zone": "B", "ward": "Ward 168", "lat": 12.9250, "lng": 77.5938, "aliases": ["jayanagar", "jaya nagar", "south end", "ಜಯನಗರ"]},
    {"name": "Malleshwaram", "kn": "ಮಲ್ಲೇಶ್ವರಂ", "zone": "B", "ward": "Ward 45", "lat": 13.0031, "lng": 77.5643, "aliases": ["malleshwaram", "malleswaram", "margosa", "sampige", "ಮಲ್ಲೇಶ್ವರಂ", "ಮಲ್ಲೇಶ್ವರ"]},
    {"name": "Rajajinagar", "kn": "ರಾಜಾಜಿನಗರ", "zone": "B", "ward": "Ward 99", "lat": 12.9982, "lng": 77.5530, "aliases": ["rajajinagar", "rajaji nagar", "dr rajkumar", "ರಾಜಾಜಿನಗರ"]},
    {"name": "HSR Layout", "kn": "ಎಚ್‌ಎಸ್‌ಆರ್ ಲೇಔಟ್", "zone": "B", "ward": "Ward 174", "lat": 12.9121, "lng": 77.6446, "aliases": ["hsr", "hsr layout", "agam", "agara", "ಎಚ್‌ಎಸ್‌ಆರ್"]},
    {"name": "Basavanagudi", "kn": "ಬಸವನಗುಡಿ", "zone": "B", "ward": "Ward 154", "lat": 12.9406, "lng": 77.5738, "aliases": ["basavanagudi", "gandhi bazaar", "bull temple", "dvg road", "ಬಸವನಗುಡಿ"]},
    {"name": "BTM Layout", "kn": "ಬಿಟಿಎಂ ಲೇಔಟ್", "zone": "B", "ward": "Ward 176", "lat": 12.9166, "lng": 77.6101, "aliases": ["btm", "btm layout", "madiwala", "ಬಿಟಿಎಂ"]},
    {"name": "JP Nagar", "kn": "ಜೆಪಿ ನಗರ", "zone": "B", "ward": "Ward 178", "lat": 12.9063, "lng": 77.5857, "aliases": ["jp nagar", "jayaprakash", "ಜೆಪಿ ನಗರ"]},
    {"name": "Frazer Town", "kn": "ಫ್ರೇಜರ್ ಟೌನ್", "zone": "B", "ward": "Ward 78", "lat": 12.9968, "lng": 77.6143, "aliases": ["frazer", "pulikeshi", "benson", "cox town", "ಫ್ರೇಜರ್"]},
    {"name": "RT Nagar", "kn": "ಆರ್‌ಟಿ ನಗರ", "zone": "B", "ward": "Ward 33", "lat": 13.0218, "lng": 77.5945, "aliases": ["rt nagar", "ganganagar", "matadahalli", "ಆರ್‌ಟಿ ನಗರ"]},
    {"name": "Yeshwanthpur", "kn": "ಯಶವಂತಪುರ", "zone": "B", "ward": "Ward 37", "lat": 13.0285, "lng": 77.5406, "aliases": ["yeshwanthpur", "yeshwantpur", "mathikere", "ಯಶವಂತಪುರ"]},
    {"name": "Whitefield", "kn": "ವೈಟ್‌ಫೀಲ್ಡ್", "zone": "C", "ward": "Ward 84", "lat": 12.9698, "lng": 77.7499, "aliases": ["whitefield", "itpl", "hope farm", "varthur", "ವೈಟ್‌ಫೀಲ್ಡ್"]},
    {"name": "Brookefield", "kn": "ಬ್ರೂಕ್‌ಫೀಲ್ಡ್", "zone": "C", "ward": "Ward 85", "lat": 12.9652, "lng": 77.7176, "aliases": ["brookefield", "kundalahalli", "aecs layout", "ಬ್ರೂಕ್‌ಫೀಲ್ಡ್"]},
    {"name": "Marathahalli", "kn": "ಮಾರತ್ತಹಳ್ಳಿ", "zone": "C", "ward": "Ward 149", "lat": 12.9591, "lng": 77.6974, "aliases": ["marathahalli", "marathalli", "spice garden", "ಮಾರತ್ತಹಳ್ಳಿ"]},
    {"name": "Bellandur", "kn": "ಬೆಳ್ಳಂದೂರು", "zone": "C", "ward": "Ward 150", "lat": 12.9259, "lng": 77.6762, "aliases": ["bellandur", "ibbalur", "green glen", "ಬೆಳ್ಳಂದೂರು"]},
    {"name": "Hebbal", "kn": "ಹೆಬ್ಬಾಳ", "zone": "C", "ward": "Ward 21", "lat": 13.0358, "lng": 77.5970, "aliases": ["hebbal", "manyata", "nagavara", "ಹೆಬ್ಬಾಳ"]},
    {"name": "Vijayanagar", "kn": "ವಿಜಯನಗರ", "zone": "C", "ward": "Ward 123", "lat": 12.9719, "lng": 77.5300, "aliases": ["vijayanagar", "vijaya nagar", "chandra layout", "ವಿಜಯನಗರ"]},
    {"name": "Banashankari", "kn": "ಬನಶಂಕರಿ", "zone": "C", "ward": "Ward 162", "lat": 12.9255, "lng": 77.5468, "aliases": ["banashankari", "bsk", "katriguppe", "padmanabhanagar", "ಬನಶಂಕರಿ"]},
    {"name": "Banaswadi", "kn": "ಬಾಣಸವಾಡಿ", "zone": "C", "ward": "Ward 27", "lat": 13.0142, "lng": 77.6519, "aliases": ["banaswadi", "kalyan nagar", "hrbr", "kammanahalli", "ಬಾಣಸವಾಡಿ"]},
    {"name": "Yelahanka", "kn": "ಯಲಹಂಕ", "zone": "D", "ward": "Ward 4", "lat": 13.1007, "lng": 77.5963, "aliases": ["yelahanka", "jalahalli", "vidyaranyapura", "ಯಲಹಂಕ"]},
    {"name": "KR Puram", "kn": "ಕೆಆರ್ ಪುರಂ", "zone": "D", "ward": "Ward 52", "lat": 13.0075, "lng": 77.6959, "aliases": ["kr puram", "krishnarajapuram", "tin factory", "ramamurthy", "ಕೆಆರ್ ಪುರಂ"]},
    {"name": "RR Nagar", "kn": "ಆರ್‌ಆರ್ ನಗರ", "zone": "D", "ward": "Ward 160", "lat": 12.9141, "lng": 77.5205, "aliases": ["rr nagar", "rajarajeshwari", "uttarahalli", "ಆರ್‌ಆರ್ ನಗರ"]},
    {"name": "Electronic City", "kn": "ಎಲೆಕ್ಟ್ರಾನಿಕ್ ಸಿಟಿ", "zone": "D", "ward": "Ward 191", "lat": 12.8452, "lng": 77.6602, "aliases": ["electronic city", "e-city", "ecity", "hosur road", "neeladri", "ಎಲೆಕ್ಟ್ರಾನಿಕ್"]},
    {"name": "Sarjapur", "kn": "ಸರ್ಜಾಪುರ", "zone": "D", "ward": "Ward 150", "lat": 12.9105, "lng": 77.6844, "aliases": ["sarjapur", "haralur", "kaikondrahalli", "ಸರ್ಜಾಪುರ"]},
    {"name": "Peenya", "kn": "ಪೀಣ್ಯ", "zone": "D", "ward": "Ward 41", "lat": 13.0285, "lng": 77.5197, "aliases": ["peenya", "dasarahalli", "nagarbhavi", "ಪೀಣ್ಯ"]},
    {"name": "Kengeri", "kn": "ಕೆಂಗೇರಿ", "zone": "E", "ward": "Ward 159", "lat": 12.9177, "lng": 77.4833, "aliases": ["kengeri", "mysore road", "ullal", "ಕೆಂಗೇರಿ"]},
    {"name": "Bommanahalli", "kn": "ಬೊಮ್ಮನಹಳ್ಳಿ", "zone": "E", "ward": "Ward 175", "lat": 12.9010, "lng": 77.6252, "aliases": ["bommanahalli", "begur", "hongasandra", "ಬೊಮ್ಮನಹಳ್ಳಿ"]},
    {"name": "Devanahalli", "kn": "ದೇವನಹಳ್ಳಿ", "zone": "E", "ward": "Ward 1", "lat": 13.1280, "lng": 77.6750, "aliases": ["devanahalli", "airport road", "chikkajala", "ದೇವನಹಳ್ಳಿ"]},
    {"name": "Anekal", "kn": "ಆನೇಕಲ್", "zone": "F", "ward": "Ward 198", "lat": 12.8280, "lng": 77.6980, "aliases": ["anekal", "attibele", "chandapura", "jigani", "ಆನೇಕಲ್"]},
    {"name": "Nelamangala", "kn": "ನೆಲಮಂಗಲ", "zone": "F", "ward": "Ward 195", "lat": 13.0950, "lng": 77.4480, "aliases": ["nelamangala", "tumkur road", "ನೆಲಮಂಗಲ"]},
]


def lookup_locality_by_text(query: str) -> dict:
    """
    Matches property name / address text to:
      1. Exact BBMP sub-areas / wards from karnataka_db.py (returns exact ward_no, ward_name, admin_zone_id, tax_zone, lat/lng)
      2. General locality directory (English & Kannada keywords)
      3. Explicit ward numbers typed by the user (e.g. 'Ward 4' or 'Ward 168')
    """
    import re
    q = (query or "").strip().lower()
    if not q:
        return {"matched": False}

    ward_match = re.search(r"ward\s*(?:no\.?|number|#)?\s*(\d{1,3})", q)
    explicit_ward_num = min(198, max(1, int(ward_match.group(1)))) if ward_match else None
    explicit_ward = f"Ward {explicit_ward_num}" if explicit_ward_num else None

    # 1. Check exact sub-areas & ward names in karnataka_db.BBMP_ZONES
    try:
        from karnataka_db import BBMP_ZONES
        best_sub = None
        best_sub_len = 0
        for z in BBMP_ZONES:
            for w in z["wards"]:
                # Check explicit ward match or ward name
                if explicit_ward_num and w["ward_no"] == explicit_ward_num:
                    z_info = UAV_RATES[w["tax_zone"]]
                    return {
                        "matched": True,
                        "locality": w["ward_name"],
                        "locality_kn": w["ward_name_kn"],
                        "sub_area": w["sub_areas"][0] if w["sub_areas"] else "",
                        "admin_zone_id": z["id"],
                        "admin_zone_en": z["name_en"],
                        "admin_zone_kn": z["name_kn"],
                        "zone": w["tax_zone"],
                        "zone_name_en": z_info["name_en"],
                        "zone_name_kn": z_info["name_kn"],
                        "ward": f"Ward {w['ward_no']}",
                        "ward_name": w["ward_name"],
                        "latitude": w["lat"],
                        "longitude": w["lng"],
                        "uav_self_occupied": z_info["self_occupied"],
                    }
                for sa in w["sub_areas"]:
                    sal = sa.lower()
                    if sal in q and len(sal) > best_sub_len:
                        best_sub = (z, w, sa)
                        best_sub_len = len(sal)
                wnl = w["ward_name"].lower().split("(")[0].strip()
                if wnl and wnl in q and len(wnl) > best_sub_len:
                    best_sub = (z, w, w["ward_name"])
                    best_sub_len = len(wnl)
                if w["ward_name_kn"] and w["ward_name_kn"] in q and len(w["ward_name_kn"]) > best_sub_len:
                    best_sub = (z, w, w["ward_name"])
                    best_sub_len = len(w["ward_name_kn"])
        if best_sub:
            z, w, sa = best_sub
            z_info = UAV_RATES[w["tax_zone"]]
            return {
                "matched": True,
                "locality": sa,
                "locality_kn": w["ward_name_kn"],
                "sub_area": sa,
                "admin_zone_id": z["id"],
                "admin_zone_en": z["name_en"],
                "admin_zone_kn": z["name_kn"],
                "zone": w["tax_zone"],
                "zone_name_en": z_info["name_en"],
                "zone_name_kn": z_info["name_kn"],
                "ward": f"Ward {w['ward_no']}",
                "ward_name": w["ward_name"],
                "latitude": w["lat"],
                "longitude": w["lng"],
                "uav_self_occupied": z_info["self_occupied"],
            }
    except Exception:
        pass

    # 2. Fallback to LOCALITY_DIRECTORY aliases
    best = None
    best_len = 0
    for loc in LOCALITY_DIRECTORY:
        for alias in loc["aliases"]:
            if alias in q and len(alias) > best_len:
                best = loc
                best_len = len(alias)

    if best:
        z_info = UAV_RATES[best["zone"]]
        # Try matching admin zone id from ward number
        admin_zone_id = ""
        try:
            from karnataka_db import BBMP_ZONES
            wnum = int(best["ward"].split()[1])
            for z in BBMP_ZONES:
                if any(w["ward_no"] == wnum for w in z["wards"]):
                    admin_zone_id = z["id"]
                    break
        except Exception:
            pass
        return {
            "matched": True,
            "locality": best["name"],
            "locality_kn": best["kn"],
            "sub_area": best["name"],
            "admin_zone_id": admin_zone_id,
            "zone": best["zone"],
            "zone_name_en": z_info["name_en"],
            "zone_name_kn": z_info["name_kn"],
            "ward": explicit_ward or best["ward"],
            "ward_name": best["name"],
            "latitude": best["lat"],
            "longitude": best["lng"],
            "uav_self_occupied": z_info["self_occupied"],
        }

    if explicit_ward:
        num = explicit_ward_num
        zone = "A" if num <= 35 else "B" if num <= 85 else "C" if num <= 130 else "D" if num <= 165 else "E"
        z_info = UAV_RATES[zone]
        return {
            "matched": True,
            "locality": explicit_ward,
            "locality_kn": explicit_ward,
            "zone": zone,
            "zone_name_en": z_info["name_en"],
            "zone_name_kn": z_info["name_kn"],
            "ward": explicit_ward,
            "latitude": 12.9719,
            "longitude": 77.5946,
            "uav_self_occupied": z_info["self_occupied"],
        }

    return {"matched": False}


def detect_zone_from_coords(lat: float, lng: float) -> dict:
    """
    Finds the nearest known Bengaluru locality for accurate zone + ward detection,
    falling back to distance rings from MG Road (12.9756, 77.5946).
    """
    nearest = None
    nearest_dist = 9999.0
    for loc in LOCALITY_DIRECTORY:
        d_lat = (lat - loc["lat"]) * 111.0
        d_lng = (lng - loc["lng"]) * 108.0
        dist_km = (d_lat ** 2 + d_lng ** 2) ** 0.5
        if dist_km < nearest_dist:
            nearest_dist = dist_km
            nearest = loc

    if nearest and nearest_dist <= 3.5:
        info = UAV_RATES[nearest["zone"]]
        return {
            "zone": nearest["zone"],
            "zone_name_en": info["name_en"],
            "zone_name_kn": info["name_kn"],
            "ward": nearest["ward"],
            "locality": nearest["name"],
            "locality_kn": nearest["kn"],
            "distance_km": round(nearest_dist, 2),
            "sample_areas": info["areas"],
        }

    center_lat, center_lng = 12.9756, 77.5946
    d_lat = (lat - center_lat) * 111.0
    d_lng = (lng - center_lng) * 108.0
    dist_km = (d_lat ** 2 + d_lng ** 2) ** 0.5

    if dist_km <= 4.5:
        zone = "A"
    elif dist_km <= 7.5:
        zone = "B"
    elif dist_km <= 11.0:
        zone = "C"
    elif dist_km <= 15.0:
        zone = "D"
    elif dist_km <= 20.0:
        zone = "E"
    else:
        zone = "F"

    ward_num = nearest["ward"] if nearest else f"Ward {min(198, max(1, int(abs(lat * 100 + lng * 10) % 198) + 1))}"
    info = UAV_RATES[zone]
    return {
        "zone": zone,
        "zone_name_en": info["name_en"],
        "zone_name_kn": info["name_kn"],
        "ward": ward_num,
        "locality": nearest["name"] if nearest else "",
        "locality_kn": nearest["kn"] if nearest else "",
        "distance_km": round(dist_km, 2),
        "sample_areas": info["areas"],
    }


def calculate_property_tax(
    zone: str = "B",
    usage: str = "self_occupied",
    built_up_area: float = 1200.0,
    parking_area: float = 0.0,
    building_age: int = 8,
    payment_timing: str = "early",
    months_late: int = 0,
    assessment_year: str = "2026-27",
) -> dict:
    """
    Calculates property tax with complete line-by-line steps and formulas.
    """
    zone = zone.upper() if zone.upper() in UAV_RATES else "B"
    if usage not in ("self_occupied", "tenanted", "commercial"):
        usage = "self_occupied"

    built_up_area = max(1.0, float(built_up_area))
    parking_area = max(0.0, float(parking_area))
    building_age = max(0, int(building_age))
    months_late = max(0, int(months_late)) if payment_timing == "late" else 0

    zone_info = UAV_RATES[zone]
    uav_rate = zone_info[usage]
    parking_rate = round(uav_rate * 0.5, 2)

    # Step 1: Gross Annual Value (G)
    building_gav = round(built_up_area * uav_rate * 10, 2)
    parking_gav = round(parking_area * parking_rate * 10, 2)
    gross_annual_value = round(building_gav + parking_gav, 2)

    # Step 2: Depreciation Allowance (I)
    dep_rate = get_depreciation_rate(building_age)
    depreciation_amount = round(gross_annual_value * dep_rate, 2)

    # Step 3: Net Annual Value (G - I)
    net_annual_value = round(gross_annual_value - depreciation_amount, 2)

    # Step 4: Base Property Tax
    base_tax_rate = 0.25 if usage == "commercial" else 0.20
    base_tax = round(net_annual_value * base_tax_rate, 2)

    # Step 5: Cesses (24% total of Base Tax)
    health_cess = round(base_tax * HEALTH_CESS_RATE, 2)
    library_cess = round(base_tax * LIBRARY_CESS_RATE, 2)
    beggary_cess = round(base_tax * BEGGARY_CESS_RATE, 2)
    total_cess = round(health_cess + library_cess + beggary_cess, 2)

    # Step 6: Subtotal before rebate or penalty
    subtotal_tax = round(base_tax + total_cess, 2)

    # Step 7: Early Payment Rebate (5%) or Delay Penalty (2% per month)
    rebate_amount = 0.0
    penalty_amount = 0.0

    if payment_timing == "early":
        rebate_amount = round(subtotal_tax * EARLY_REBATE_RATE, 2)
    elif payment_timing == "late" and months_late > 0:
        penalty_amount = round(subtotal_tax * MONTHLY_PENALTY_RATE * months_late, 2)

    final_payable = round(max(0.0, subtotal_tax - rebate_amount + penalty_amount), 2)
    potential_rebate = round(subtotal_tax * EARLY_REBATE_RATE, 2)

    # Transparent step-by-step calculation log (English & Kannada)
    steps = [
        {
            "step": 1,
            "code": "G",
            "title_en": "Gross Annual Value (Building)",
            "title_kn": "ಒಟ್ಟು ವಾರ್ಷಿಕ ಮೌಲ್ಯ (ಕಟ್ಟಡ)",
            "formula": f"{built_up_area:,.0f} sq.ft × ₹{uav_rate:.2f} × 10 months",
            "amount": building_gav,
        },
        {
            "step": 2,
            "code": "Gp",
            "title_en": "Covered Parking Value (50% UAV)",
            "title_kn": "ಪಾರ್ಕಿಂಗ್ ಮೌಲ್ಯ (50% UAV ದರ)",
            "formula": f"{parking_area:,.0f} sq.ft × ₹{parking_rate:.2f} × 10 months",
            "amount": parking_gav,
        },
        {
            "step": 3,
            "code": "G_total",
            "title_en": "Total Gross Annual Value (G)",
            "title_kn": "ಒಟ್ಟು ವಾರ್ಷಿಕ ಮೌಲ್ಯ (G)",
            "formula": f"₹{building_gav:,.2f} + ₹{parking_gav:,.2f}",
            "amount": gross_annual_value,
            "highlight": True,
        },
        {
            "step": 4,
            "code": "I",
            "title_en": f"Less: Depreciation ({int(dep_rate * 100)}% for {building_age} yrs)",
            "title_kn": f"ಕಳೆಯಿರಿ: ಸವಕಳಿ ({building_age} ವರ್ಷಕ್ಕೆ {int(dep_rate * 100)}%)",
            "formula": f"₹{gross_annual_value:,.2f} × {int(dep_rate * 100)}%",
            "amount": -depreciation_amount,
        },
        {
            "step": 5,
            "code": "NAV",
            "title_en": "Net Annual Value (G − I)",
            "title_kn": "ನಿವ್ವಳ ವಾರ್ಷಿಕ ಮೌಲ್ಯ (G − I)",
            "formula": f"₹{gross_annual_value:,.2f} − ₹{depreciation_amount:,.2f}",
            "amount": net_annual_value,
            "highlight": True,
        },
        {
            "step": 6,
            "code": "TAX",
            "title_en": f"Base Property Tax ({int(base_tax_rate * 100)}%)",
            "title_kn": f"ಮೂಲ ಆಸ್ತಿ ತೆರಿಗೆ ({int(base_tax_rate * 100)}%)",
            "formula": f"₹{net_annual_value:,.2f} × {int(base_tax_rate * 100)}%",
            "amount": base_tax,
        },
        {
            "step": 7,
            "code": "CESS",
            "title_en": "Cess (24%: Health 15% + Library 6% + Beggary 3%)",
            "title_kn": "ಸೆಸ್ (24%: ಆರೋಗ್ಯ 15% + ಗ್ರಂಥಾಲಯ 6% + ಭಿಕ್ಷಾಟನೆ 3%)",
            "formula": f"₹{base_tax:,.2f} × 24% (H:₹{health_cess:,.0f} + L:₹{library_cess:,.0f} + B:₹{beggary_cess:,.0f})",
            "amount": total_cess,
        },
    ]

    if payment_timing == "early":
        steps.append({
            "step": 8,
            "code": "REBATE",
            "title_en": "Less: Early Payment Rebate (5%)",
            "title_kn": "ಕಳೆಯಿರಿ: ಮುಂಚಿತ ಪಾವತಿ ರಿಯಾಯಿತಿ (5%)",
            "formula": f"₹{subtotal_tax:,.2f} × 5% (paid on/before May 31)",
            "amount": -rebate_amount,
            "is_discount": True,
        })
    elif payment_timing == "late" and months_late > 0:
        steps.append({
            "step": 8,
            "code": "PENALTY",
            "title_en": f"Add: Delay Penalty (2% × {months_late} months)",
            "title_kn": f"ಸೇರಿಸಿ: ವಿಳಂಬ ದಂಡ (2% × {months_late} ತಿಂಗಳು)",
            "formula": f"₹{subtotal_tax:,.2f} × 2% × {months_late}",
            "amount": penalty_amount,
            "is_penalty": True,
        })

    return {
        "assessment_year": assessment_year,
        "zone": zone,
        "zone_name_en": zone_info["name_en"],
        "zone_name_kn": zone_info["name_kn"],
        "usage": usage,
        "built_up_area": built_up_area,
        "parking_area": parking_area,
        "building_age": building_age,
        "payment_timing": payment_timing,
        "months_late": months_late,
        "uav_rate": uav_rate,
        "parking_rate": parking_rate,
        "building_gav": building_gav,
        "parking_gav": parking_gav,
        "gross_annual_value": gross_annual_value,
        "depreciation_rate_pct": int(dep_rate * 100),
        "depreciation_amount": depreciation_amount,
        "net_annual_value": net_annual_value,
        "base_tax_rate_pct": int(base_tax_rate * 100),
        "base_tax": base_tax,
        "health_cess": health_cess,
        "library_cess": library_cess,
        "beggary_cess": beggary_cess,
        "total_cess": total_cess,
        "subtotal_tax": subtotal_tax,
        "rebate_amount": rebate_amount,
        "potential_rebate": potential_rebate,
        "penalty_amount": penalty_amount,
        "final_payable": final_payable,
        "steps": steps,
        "formula_text": f"[({built_up_area:,.0f} × {uav_rate:.2f} × 10) + ({parking_area:,.0f} × {parking_rate:.2f} × 10) − {int(dep_rate*100)}%] × {int(base_tax_rate*100)}% + 24% Cess",
    }


def get_rebate_deadline_status(custom_deadline_iso: str | None = None) -> dict:
    """
    Returns the upcoming May 31 rebate deadline (or custom test deadline)
    and how many days remain from today.
    """
    today = date.today()
    if custom_deadline_iso:
        try:
            deadline = date.fromisoformat(custom_deadline_iso)
        except ValueError:
            deadline = date(today.year + 1, 5, 31) if (today.month, today.day) > (5, 31) else date(today.year, 5, 31)
    else:
        deadline = date(today.year + 1, 5, 31) if (today.month, today.day) > (5, 31) else date(today.year, 5, 31)

    days_remaining = (deadline - today).days
    return {
        "today": today.isoformat(),
        "deadline": deadline.isoformat(),
        "days_remaining": days_remaining,
        "in_rebate_period": days_remaining >= 0,
    }
