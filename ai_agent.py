"""
ai_agent.py
-----------
Bilingual (English & Kannada) AI Tax Assistant for KarTaxEase.

Handles:
  1. Answering tax queries (formula, rebate, deadline, portals, geo-tag, documents, reminders).
  2. Preparing approval-gated tax payment requests (NEVER pays without user approval!).
  3. Sending pre-reminder authorization checks before the rebate reminder window.

Note: Runs 100% locally in pure Python with zero API keys required.
      You can easily replace or augment generate_reply() with Gemini API later.
"""

import re
from tax_calculator import calculate_property_tax, get_rebate_deadline_status


def _detect_payment_method(text: str) -> str:
    lower = text.lower()
    if any(k in lower for k in ["netbanking", "net banking", "bank", "ನೆಟ್"]):
        return "NetBanking"
    if any(k in lower for k in ["card", "debit", "credit", "ಕಾರ್ಡ್"]):
        return "Debit/Credit Card"
    return "UPI (PhonePe / GPay / BHIM)"


def _extract_area_if_any(text: str):
    """Extracts square-foot area if mentioned (e.g., '1500 sq ft')."""
    m = re.search(r"(\d{3,5})\s*(sq|sqft|sq\.ft|ಚ\.ಅ|ಚದರ)", text.lower())
    return float(m.group(1)) if m else None


def generate_agent_response(
    user_message: str,
    lang: str,
    user: dict,
    properties: list,
    active_property: dict | None = None,
    custom_calc: dict | None = None,
) -> dict:
    """
    Returns:
      {
        "reply": str,
        "create_payment_approval": bool,
        "payment_payload": dict | None,
        "trigger_pre_reminder": bool,
      }
    """
    text = (user_message or "").strip()
    lower = text.lower()
    is_kn = lang == "kn"

    prop = active_property or (properties[0] if properties else None)
    deadline_info = get_rebate_deadline_status(user.get("custom_deadline"))
    days_left = deadline_info["days_remaining"]
    deadline_str = deadline_info["deadline"]
    rem_days = user.get("reminder_days", 5)

    # Calculate tax for active property (or custom override)
    if custom_calc:
        calc = custom_calc
    elif prop:
        area_override = _extract_area_if_any(text)
        calc = calculate_property_tax(
            zone=prop["zone"],
            usage=prop["usage"],
            built_up_area=area_override or prop["built_up_area"],
            parking_area=prop["parking_area"],
            building_age=prop["building_age"],
            payment_timing="early" if deadline_info["in_rebate_period"] else "standard",
        )
    else:
        calc = calculate_property_tax()

    prop_name = prop["nickname"] if prop else ("Bengaluru Property" if not is_kn else "ಬೆಂಗಳೂರು ಆಸ್ತಿ")

    # 1. PAYMENT INTENT -> ALWAYS create approval request, NEVER pay directly
    pay_keywords = [
        "pay", "make payment", "settle", "checkout", "proceed to pay", "draft payment",
        "clear tax", "pay my tax", "pay tax", "upi",
        "ಪಾವತಿ", "ಪಾವತಿಸಿ", "ತೆರಿಗೆ ಕಟ್ಟ", "ಹಣ ಕಟ್ಟ", "ಪೇ",
    ]
    if any(k in lower for k in pay_keywords):
        method = _detect_payment_method(text)
        if prop and prop.get("payment_status") == "paid" and not custom_calc:
            msg = (
                f"ನಿಮ್ಮ **{prop_name}** ಆಸ್ತಿಯ ತೆರಿಗೆ ಈಗಾಗಲೇ ಪಾವತಿಯಾಗಿದೆ! ರಸೀದಿ ಸಂಖ್ಯೆ: `{prop.get('last_paid_receipt', 'N/A')}`. "
                f"ಬೇರೆ ಆಸ್ತಿಗೆ ಪಾವತಿಸಲು ಬಯಸಿದರೆ ತಿಳಿಸಿ ಅಥವಾ 'Calculate' ಟ್ಯಾಬ್‌ನಲ್ಲಿ ಹೊಸ ಲೆಕ್ಕಾಚಾರ ಸಿದ್ಧಪಡಿಸಿ."
                if is_kn
                else f"Great news! Your tax for **{prop_name}** is already marked **Paid** (Receipt: `{prop.get('last_paid_receipt', 'N/A')}`). "
                f"Switch properties or prepare a fresh calculation if you want to pay another property."
            )
            return {"reply": msg, "create_payment_approval": False, "payment_payload": None, "trigger_pre_reminder": False}

        msg = (
            f"ಖಂಡಿತ! **{prop_name}** ಆಸ್ತಿಗಾಗಿ ನಾನು ಪಾವತಿ ವಿವರಗಳನ್ನು ಸಿದ್ಧಪಡಿಸಿದ್ದೇನೆ. "
            f"**ನಿಮ್ಮ ಸುರಕ್ಷತೆಗಾಗಿ, ನಿಮ್ಮ ಸ್ಪಷ್ಟ ಅನುಮೋದನೆ ಇಲ್ಲದೆ ನಾನು ಎಂದಿಗೂ ಹಣ ಪಾವತಿಸುವುದಿಲ್ಲ.**\n\n"
            f"• ವಲಯ / ಪ್ರದೇಶ: **{calc['zone']}** ({calc['built_up_area']:,.0f} sq.ft)\n"
            f"• ಮೂಲ ತೆರಿಗೆ + ಸೆಸ್: **₹{calc['subtotal_tax']:,.2f}**\n"
            f"• 5% ಮುಂಚಿತ ರಿಯಾಯಿತಿ: **−₹{calc['rebate_amount']:,.2f}**\n"
            f"• ಪಾವತಿಸಬೇಕಾದ ಒಟ್ಟು ಮೊತ್ತ: **₹{calc['final_payable']:,.2f}**\n"
            f"• ಪಾವತಿ ವಿಧಾನ: **{method}**\n\n"
            f"ದಯವಿಟ್ಟು ಕೆಳಗಿನ ಕಾರ್ಡ್‌ನಲ್ಲಿ **'ಅನುಮೋದಿಸಿ ಮತ್ತು ಪಾವತಿಸಿ'** ಅಥವಾ **'ರದ್ದುಮಾಡಿ'** ಆಯ್ಕೆಮಾಡಿ."
            if is_kn
            else f"Sure! I've prepared the tax payment draft for **{prop_name}**. "
            f"**For your safety, I will NEVER pay without your explicit approval.**\n\n"
            f"• Zone / Area: **Zone {calc['zone']}** ({calc['built_up_area']:,.0f} sq.ft)\n"
            f"• Base Tax + 24% Cess: **₹{calc['subtotal_tax']:,.2f}**\n"
            f"• 5% Early Rebate Savings: **−₹{calc['rebate_amount']:,.2f}**\n"
            f"• Total Payable: **₹{calc['final_payable']:,.2f}**\n"
            f"• Payment Mode: **{method}**\n\n"
            f"Please review the approval card below and click **Approve & Pay**, **Modify**, or **Cancel**."
        )
        return {
            "reply": msg,
            "create_payment_approval": True,
            "payment_payload": {
                "property_id": prop["id"] if prop else None,
                "property_name": prop_name,
                "amount": calc["final_payable"],
                "base_tax": calc["base_tax"],
                "total_cess": calc["total_cess"],
                "rebate_amount": calc["rebate_amount"],
                "penalty_amount": calc["penalty_amount"],
                "payment_method": method,
                "payer_note": text[:160],
            },
            "trigger_pre_reminder": False,
        }

    # 2. PRE-REMINDER / REMINDER / ALERT / DATES TO REMEMBER INTENT
    if any(k in lower for k in ["remind", "alert", "notification", "rebate", "deadline", "last date", "dates", "calendar", "may 31", "april 30", "professional tax", "ptrc", "ಜ್ಞಾಪನೆ", "ಎಚ್ಚರಿಕೆ", "ರಿಯಾಯಿತಿ", "ಕೊನೆಯ ದಿನ", "ದಿನಾಂಕ"]):
        msg = (
            f"ನಿಮ್ಮ ಪ್ರಸ್ತುತ ಮುಂಚಿತ ಜ್ಞಾಪನೆ: ಕೊನೆಯ ದಿನಾಂಕಕ್ಕೆ **{rem_days} ದಿನಗಳ ಮುಂಚೆ**.\n"
            f"• ಪ್ರಮುಖ ಕರ್ನಾಟಕ ತೆರಿಗೆ ದಿನಾಂಕಗಳು:\n"
            f"  - **BBMP / KarnatakaOne / e-Aasthi**: ಏಪ್ರಿಲ್ 1 ಆರಂಭ • **ಏಪ್ರಿಲ್ 30** (ಸಾಮಾನ್ಯ 5% ರಿಯಾಯಿತಿ) • **ಮೇ 31** (ವಿಸ್ತರಿತ 5% ರಿಯಾಯಿತಿ) • ಜೂನ್ 1 ಬಡ್ಡಿ ಆರಂಭ • ನವೆಂಬರ್ 29 / ಡಿಸೆಂಬರ್ 1 ದಂಡ/ಬಡ್ಡಿ\n"
            f"  - **e-Swathu / Panchatantra 2.0 (ಗ್ರಾಮ ಪಂಚಾಯತ್)**: ಏಪ್ರಿಲ್ 1 – **ಜೂನ್ 30 (Q1)** ವಾರ್ಷಿಕ ರಿಯಾಯಿತಿ ಅವಧಿ\n"
            f"  - **e-Prerana (ವೃತ್ತಿ ತೆರಿಗೆ)**: **ಪ್ರತಿ ತಿಂಗಳ 20** (PTRC ಮಾಸಿಕ) • **ಏಪ್ರಿಲ್ 30** (PTEC ವಾರ್ಷಿಕ)\n"
            f"• ನಿಮ್ಮ ಪ್ರಸ್ತುತ 5% ರಿಯಾಯಿತಿ ಉಳಿತಾಯ: **₹{calc['potential_rebate']:,.2f}**\n\n"
            f"ಎಲ್ಲಾ ದಿನಾಂಕಗಳನ್ನು **ಪೋರ್ಟಲ್‌ಗಳು → ನೆನಪಿಡಬೇಕಾದ ದಿನಾಂಕಗಳು** ನಲ್ಲಿ ನೋಡಿ!"
            if is_kn
            else f"Your early rebate reminder is set to **{rem_days} days before** the deadline (saves **₹{calc['potential_rebate']:,.2f}** at 5%).\n\n"
            f"**Key Dates Across Karnataka Tax Portals:**\n"
            f"• **BBMP / KarnatakaOne / e-Aasthi**: **Apr 1** FY opens • **Apr 30** standard 5% rebate • **May 31** extended 5% rebate • **Jun 1** interest starts • **Nov 29 / Dec 1** 2nd-half penalty & interest\n"
            f"• **e-Swathu / Panchatantra 2.0 (Gram Panchayat)**: **Apr 1 – Jun 30 (Q1)** typical annual 5% rebate window\n"
            f"• **e-Prerana (Professional Tax)**: **20th of every month** (PTRC) • **Apr 30** (annual PTEC checkpoint)\n\n"
            f"Check the full interactive calendar & download `.ics` reminders under the **Portals** tab!"
        )
        return {"reply": msg, "create_payment_approval": False, "payment_payload": None, "trigger_pre_reminder": True}

    # 3. CALCULATION / FORMULA / HOW MUCH INTENT
    if any(k in lower for k in ["how much", "calculate", "formula", "uav", "cess", "breakdown", "tax amount", "ಎಷ್ಟು", "ಲೆಕ್ಕ", "ಸೂತ್ರ", "ಸೆಸ್"]):
        msg = (
            f"**{prop_name}** ಆಸ್ತಿಗಾಗಿ BBMP UAV ಸೂತ್ರದ ಅಂದಾಜು ಲೆಕ್ಕಾಚಾರ:\n"
            f"1. **ಒಟ್ಟು ವಾರ್ಷಿಕ ಮೌಲ್ಯ (G)** = ₹{calc['gross_annual_value']:,.2f}\n"
            f"2. **ಸವಕಳಿ ಕಳೆಯಿರಿ ({calc['depreciation_rate_pct']}%)** = −₹{calc['depreciation_amount']:,.2f}\n"
            f"3. **ನಿವ್ವಳ ಮೌಲ್ಯ (G − I)** = ₹{calc['net_annual_value']:,.2f}\n"
            f"4. **ಮೂಲ ತೆರಿಗೆ ({calc['base_tax_rate_pct']}%)** = ₹{calc['base_tax']:,.2f}\n"
            f"5. **ಸೆಸ್ (24%)** = ₹{calc['total_cess']:,.2f} (ಆರೋಗ್ಯ 15% + ಗ್ರಂಥಾಲಯ 6% + ಭಿಕ್ಷಾಟನೆ 3%)\n"
            f"6. **5% ಮುಂಚಿತ ರಿಯಾಯಿತಿ** = −₹{calc['rebate_amount']:,.2f}\n"
            f"👉 **ಅಂದಾಜು ಪಾವತಿ ಮೊತ್ತ: ₹{calc['final_payable']:,.2f}**\n\n"
            f"ಪಾವತಿ ಪ್ರಾರಂಭಿಸಲು **'ನನ್ನ ತೆರಿಗೆ ಪಾವತಿಸಿ'** ಎಂದು ಟೈಪ್ ಮಾಡಿ!"
            if is_kn
            else f"Here is the BBMP UAV tax breakdown for **{prop_name}** (Zone {calc['zone']}, {calc['built_up_area']:,.0f} sq.ft):\n"
            f"1. **Gross Annual Value (G)** = ₹{calc['gross_annual_value']:,.2f}\n"
            f"2. **Less Depreciation ({calc['depreciation_rate_pct']}%)** = −₹{calc['depreciation_amount']:,.2f}\n"
            f"3. **Net Annual Value (G − I)** = ₹{calc['net_annual_value']:,.2f}\n"
            f"4. **Base Property Tax ({calc['base_tax_rate_pct']}%)** = ₹{calc['base_tax']:,.2f}\n"
            f"5. **Cess (24%)** = ₹{calc['total_cess']:,.2f} (Health 15% + Library 6% + Beggary 3%)\n"
            f"6. **5% Early Rebate** = −₹{calc['rebate_amount']:,.2f}\n"
            f"👉 **Estimated Payable: ₹{calc['final_payable']:,.2f}**\n\n"
            f"Want to pay? Just say **\"Pay my property tax\"** and I'll send an approval card first."
        )
        return {"reply": msg, "create_payment_approval": False, "payment_payload": None, "trigger_pre_reminder": False}

    # 4. GEO-TAG / LOCATION / ZONE INTENT
    if any(k in lower for k in ["geo", "location", "map", "gps", "zone", "ward", "ಜಿಯೋ", "ನಕ್ಷೆ", "ಸ್ಥಳ", "ವಲಯ"]):
        msg = (
            f"ನಿಮ್ಮ **{prop_name}** ಆಸ್ತಿ **ವಲಯ {prop['zone']} ({prop['ward']})** ನಲ್ಲಿ ಜಿಯೋ-ಟ್ಯಾಗ್ ಆಗಿದೆ.\n"
            f"ನಿರ್ದೇಶಾಂಕಗಳು: `{prop['latitude']:.4f}, {prop['longitude']:.4f}`\n"
            f"**ಜಿಯೋ-ಟ್ಯಾಗ್** ಟ್ಯಾಬ್‌ಗೆ ಹೋಗಿ GPS ಅಥವಾ ನಕ್ಷೆಯಲ್ಲಿ ಪಿನ್ ಮಾಡಿ ನಿಮ್ಮ ಆಸ್ತಿಯ ಸ್ಥಳ ಹಾಗೂ ಫೋಟೋವನ್ನು ನವೀಕರಿಸಬಹುದು."
            if is_kn and prop
            else f"Your property **{prop_name}** is currently geo-tagged in **Zone {prop['zone']} ({prop['ward']})** at `{prop['latitude']:.4f}, {prop['longitude']:.4f}`.\n"
            f"Open the **Geo-Tag** tab anytime to drop a pin on the map, capture live GPS coordinates, or upload a geo-stamped property photo!"
            if prop
            else "Open the **Geo-Tag** tab to capture your property's GPS location and auto-detect the BBMP tax zone (A–F)."
        )
        return {"reply": msg, "create_payment_approval": False, "payment_payload": None, "trigger_pre_reminder": False}

    # 5. PORTAL / OFFICIAL / DOCUMENTS / PID INTENT
    if any(k in lower for k in ["portal", "bbmp", "eswathu", "e-swathu", "panchatantra", "karnatakaone", "pid", "document", "official", "ಪೋರ್ಟಲ್", "ದಾಖಲೆ", "ಅಧಿಕೃತ"]):
        msg = (
            f"ನೀವು ಇನ್ನುಮುಂದೆ ಉದ್ದನೆಯ **PID ಸಂಖ್ಯೆ** ನೆನಪಿಟ್ಟುಕೊಳ್ಳಬೇಕಾಗಿಲ್ಲ! ನಿಮ್ಮ ನೋಂದಾಯಿತ ಮೊಬೈಲ್ ಸಂಖ್ಯೆ + OTP ಮೂಲಕ ಆಸ್ತಿ ವಿವರಗಳು ತಾನೇ ಲಭ್ಯವಾಗುತ್ತವೆ.\n\n"
            f"**ಪೋರ್ಟಲ್‌ಗಳು** ಟ್ಯಾಬ್‌ನಿಂದ ನೀವು ನೇರವಾಗಿ ಈ ಅಧಿಕೃತ ಜಾಲತಾಣಗಳಿಗೆ ಭೇಟಿ ನೀಡಬಹುದು:\n"
            f"• BBMP ಆಸ್ತಿ ತೆರಿಗೆ: `bbmptax.karnataka.gov.in`\n"
            f"• e-Swathu (ಗ್ರಾಮೀಣ): `eswathu.karnataka.gov.in`\n"
            f"• Panchatantra 2.0: `panchatantra.karnataka.gov.in`\n"
            f"• KarnatakaOne: `karnatakaone.gov.in`"
            if is_kn
            else f"No more memorizing long **PID numbers**! Your registered phone number + OTP links your property automatically.\n\n"
            f"You can open the official portals directly from the **Portals** tab:\n"
            f"• **BBMP Tax Portal**: `bbmptax.karnataka.gov.in`\n"
            f"• **e-Swathu (Rural)**: `eswathu.karnataka.gov.in`\n"
            f"• **Panchatantra 2.0**: `panchatantra.karnataka.gov.in`\n"
            f"• **KarnatakaOne**: `karnatakaone.gov.in`\n\n"
            f"Tip: Keep your last year receipt or phone number handy if verifying on the official site."
        )
        return {"reply": msg, "create_payment_approval": False, "payment_payload": None, "trigger_pre_reminder": False}

    # 6. GREETING / HELP / DEFAULT
    msg = (
        f"ನಮಸ್ಕಾರ **{user.get('name', 'ಸ್ನೇಹಿತರೆ')}**! ನಾನು ನಿಮ್ಮ **KarTaxEase AI ಸಹಾಯಕ**.\n"
        f"ನಾನು ನಿಮಗೆ ಈ ವಿಷಯಗಳಲ್ಲಿ ಸಹಾಯ ಮಾಡಬಲ್ಲೆ:\n"
        f"• **\"ನನ್ನ ತೆರಿಗೆ ಎಷ್ಟು?\"** — UAV ಲೆಕ್ಕಾಚಾರ ವಿವರ\n"
        f"• **\"ತೆರಿಗೆ ಪಾವತಿಸಿ\"** — ನಿಮ್ಮ ಅನುಮೋದನೆಯೊಂದಿಗೆ ಪಾವತಿ ಕರಡು\n"
        f"• **\"ರಿಯಾಯಿತಿ ಕೊನೆಯ ದಿನ ಯಾವಾಗ?\"** — 3/5/7 ದಿನದ ಎಚ್ಚರಿಕೆಗಳು\n"
        f"• **\"ಜಿಯೋ-ಟ್ಯಾಗ್ ಹೇಗೆ ಮಾಡುವುದು?\"** — GPS & ವಲಯ ಪತ್ತೆ\n"
        f"• **\"ಅಧಿಕೃತ ಪೋರ್ಟಲ್\"** — BBMP / e-Swathu / KarnatakaOne ಲಿಂಕ್‌ಗಳು"
        if is_kn
        else f"Hello **{user.get('name', 'there')}**! I'm your **KarTaxEase AI Assistant** (English & ಕನ್ನಡ).\n"
        f"Try asking me:\n"
        f"• **\"How is my tax calculated?\"** — Full BBMP UAV breakdown\n"
        f"• **\"Pay my property tax\"** — Draft payment (always asks your approval first!)\n"
        f"• **\"When is the rebate deadline?\"** — Check 3/5/7-day early alerts\n"
        f"• **\"Check my geo-tag zone\"** — GPS pin & zone info\n"
        f"• **\"Open official Karnataka portal\"** — BBMP, e-Swathu, Panchatantra, KarnatakaOne"
    )
    return {"reply": msg, "create_payment_approval": False, "payment_payload": None, "trigger_pre_reminder": False}
