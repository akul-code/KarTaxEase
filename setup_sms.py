"""
setup_sms.py
------------
Beginner-friendly interactive helper to configure a REAL SMS OTP gateway
for KarTaxEase and optionally send a live test OTP to your own phone.

Run in PowerShell:
    python setup_sms.py
"""

import getpass
import os
import random

from sms_service import ENV_PATH, send_otp_sms


def write_env(entries: dict):
    lines = [
        "# KarTaxEase local SMS gateway configuration (keep private!)",
    ]
    for k, v in entries.items():
        lines.append(f"{k}={v}")
    with open(ENV_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"\nSaved configuration locally to: {ENV_PATH}")


def main():
    print("=" * 56)
    print("  KarTaxEase — SMS OTP Gateway Setup")
    print("=" * 56)
    print("Choose your SMS provider:")
    print("  1. Fast2SMS (India — fast2sms.com)")
    print("  2. 2Factor.in (India OTP — 2factor.in)")
    print("  3. Twilio (Global — twilio.com)")
    print("  4. Keep Demo Mode (on-screen OTP only)")
    choice = input("\nEnter choice (1/2/3/4): ").strip()

    entries = {}
    if choice == "1":
        key = getpass.getpass("Paste your Fast2SMS API Key (hidden): ").strip()
        if not key:
            print("No key entered. Cancelled.")
            return
        entries["FAST2SMS_API_KEY"] = key
    elif choice == "2":
        key = getpass.getpass("Paste your 2Factor.in API Key (hidden): ").strip()
        if not key:
            print("No key entered. Cancelled.")
            return
        entries["TWOFACTOR_API_KEY"] = key
    elif choice == "3":
        sid = input("Enter Twilio Account SID (AC...): ").strip()
        token = getpass.getpass("Paste Twilio Auth Token (hidden): ").strip()
        frm = input("Enter Twilio From Number (e.g. +14155551234): ").strip()
        if not (sid and token and frm):
            print("Missing required Twilio fields. Cancelled.")
            return
        entries["TWILIO_ACCOUNT_SID"] = sid
        entries["TWILIO_AUTH_TOKEN"] = token
        entries["TWILIO_FROM_NUMBER"] = frm
    else:
        if os.path.isfile(ENV_PATH):
            os.remove(ENV_PATH)
        print("\nDemo Mode enabled (OTP shown on screen for testing).")
        return

    write_env(entries)
    # Apply immediately in this process for optional test SMS
    for k, v in entries.items():
        os.environ[k] = v

    test_phone = input("\nSend a test OTP now? Enter 10-digit phone (or press Enter to skip): ").strip()
    digits = "".join(c for c in test_phone if c.isdigit())
    if len(digits) == 10:
        otp = f"{random.randint(100000, 999999)}"
        res = send_otp_sms(digits, otp)
        print(f"Result: {res['message']}")
        if res["sent_real_sms"]:
            print("Check your phone! Then restart python app.py to use live SMS OTPs.")
    else:
        print("Skipped test SMS. Restart python app.py to activate your SMS gateway.")


if __name__ == "__main__":
    main()
