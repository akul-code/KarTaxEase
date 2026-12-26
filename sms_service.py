"""
sms_service.py
--------------
Optional real SMS OTP delivery using ONLY Python's built-in urllib module.
Zero `pip install` needed!

How to enable REAL SMS OTPs to your phone:
Set ONE of these environment variables before running `python app.py`:

Option 1 — Fast2SMS (Popular in India):
    $env:FAST2SMS_API_KEY="your_api_key_here"

Option 2 — 2Factor.in (OTP-focused India provider):
    $env:TWOFACTOR_API_KEY="your_api_key_here"

Option 3 — Twilio (Global SMS):
    $env:TWILIO_ACCOUNT_SID="ACxxxxxxxx"
    $env:TWILIO_AUTH_TOKEN="xxxxxxxx"
    $env:TWILIO_FROM_NUMBER="+1xxxxxxxxxx"

If no API key is configured, the app automatically falls back to DEMO MODE
and shows the generated 6-digit OTP on screen for safe offline testing.
"""

import base64
import json
import os
import urllib.error
import urllib.parse
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ENV_PATH = os.path.join(BASE_DIR, ".env")


def load_local_env():
    """
    Loads key=value pairs from .env (if present) into os.environ
    without needing python-dotenv.
    """
    if not os.path.isfile(ENV_PATH):
        return
    with open(ENV_PATH, "r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if key and val and key not in os.environ:
                os.environ[key] = val


load_local_env()


def get_active_provider() -> str:
    """Returns which SMS gateway is currently configured ('fast2sms', '2factor', 'twilio', or 'demo')."""
    load_local_env()
    if os.environ.get("FAST2SMS_API_KEY", "").strip():
        return "fast2sms"
    if os.environ.get("TWOFACTOR_API_KEY", "").strip():
        return "2factor"
    if (
        os.environ.get("TWILIO_ACCOUNT_SID", "").strip()
        and os.environ.get("TWILIO_AUTH_TOKEN", "").strip()
        and os.environ.get("TWILIO_FROM_NUMBER", "").strip()
    ):
        return "twilio"
    return "demo"


def send_otp_sms(phone: str, otp: str) -> dict:
    """
    Sends a 6-digit OTP via the first configured SMS provider.
    Returns:
      {
        "sent_real_sms": bool,
        "provider": str,   # "fast2sms" | "2factor" | "twilio" | "demo"
        "message": str,
      }
    """
    load_local_env()
    # 1. Fast2SMS (https://www.fast2sms.com)
    fast2sms_key = os.environ.get("FAST2SMS_API_KEY", "").strip()
    if fast2sms_key:
        try:
            url = "https://www.fast2sms.com/dev/bulkV2"
            payload = urllib.parse.urlencode({
                "variables_values": otp,
                "route": "otp",
                "numbers": phone,
            }).encode("utf-8")
            req = urllib.request.Request(
                url,
                data=payload,
                headers={
                    "authorization": fast2sms_key,
                    "Content-Type": "application/x-www-form-urlencoded",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                if body.get("return"):
                    return {
                        "sent_real_sms": True,
                        "provider": "fast2sms",
                        "message": f"Real SMS OTP sent to +91 {phone} via Fast2SMS.",
                    }
                return {
                    "sent_real_sms": False,
                    "provider": "fast2sms_error",
                    "message": body.get("message", "Fast2SMS rejected the request. Falling back to Demo OTP."),
                }
        except Exception as exc:
            return {
                "sent_real_sms": False,
                "provider": "fast2sms_error",
                "message": f"Fast2SMS error: {exc}. Falling back to Demo OTP.",
            }

    # 2. 2Factor.in (https://2factor.in)
    twofactor_key = os.environ.get("TWOFACTOR_API_KEY", "").strip()
    if twofactor_key:
        try:
            url = f"https://2factor.in/API/V1/{urllib.parse.quote(twofactor_key)}/SMS/+91{phone}/{otp}"
            req = urllib.request.Request(url, method="GET")
            with urllib.request.urlopen(req, timeout=10) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                if str(body.get("Status", "")).lower() == "success":
                    return {
                        "sent_real_sms": True,
                        "provider": "2factor",
                        "message": f"Real SMS OTP sent to +91 {phone} via 2Factor.in.",
                    }
                return {
                    "sent_real_sms": False,
                    "provider": "2factor_error",
                    "message": body.get("Details", "2Factor.in rejected the request. Falling back to Demo OTP."),
                }
        except Exception as exc:
            return {
                "sent_real_sms": False,
                "provider": "2factor_error",
                "message": f"2Factor.in error: {exc}. Falling back to Demo OTP.",
            }

    # 3. Twilio (https://www.twilio.com)
    tw_sid = os.environ.get("TWILIO_ACCOUNT_SID", "").strip()
    tw_token = os.environ.get("TWILIO_AUTH_TOKEN", "").strip()
    tw_from = os.environ.get("TWILIO_FROM_NUMBER", "").strip()
    if tw_sid and tw_token and tw_from:
        try:
            url = f"https://api.twilio.com/2010-04-01/Accounts/{tw_sid}/Messages.json"
            payload = urllib.parse.urlencode({
                "To": f"+91{phone}",
                "From": tw_from,
                "Body": f"Your KarTaxEase OTP is {otp}. Valid for 5 minutes.",
            }).encode("utf-8")
            auth_b64 = base64.b64encode(f"{tw_sid}:{tw_token}".encode("utf-8")).decode("ascii")
            req = urllib.request.Request(
                url,
                data=payload,
                headers={
                    "Authorization": f"Basic {auth_b64}",
                    "Content-Type": "application/x-www-form-urlencoded",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                if resp.status in (200, 201):
                    return {
                        "sent_real_sms": True,
                        "provider": "twilio",
                        "message": f"Real SMS OTP sent to +91 {phone} via Twilio.",
                    }
        except Exception as exc:
            return {
                "sent_real_sms": False,
                "provider": "twilio_error",
                "message": f"Twilio error: {exc}. Falling back to Demo OTP.",
            }

    # 4. Default: Safe Demo Mode (no SMS gateway key set)
    return {
        "sent_real_sms": False,
        "provider": "demo",
        "message": "No SMS gateway key configured — showing simulated OTP on screen for testing.",
    }
