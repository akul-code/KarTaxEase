# KarTaxEase — Karnataka Property Tax App Prototype

A beginner-friendly, **zero-dependency Python** working prototype of a bilingual (**English & ಕನ್ನಡ**) Karnataka Property Tax app and website.

> **No `pip install` needed!** It runs purely on Python's built-in standard library (`http.server`, `sqlite3`, `json`).

---

## Features Included

1. **Phone Number + OTP Login & Full Bilingual UI (English & ಕನ್ನಡ)**
   - Skip long PID numbers — log in with a 10-digit registered mobile number + 6-digit OTP (demo OTP shown on screen for testing).
   - Switch between **English** and **ಕನ್ನಡ** anytime on login and throughout the entire app.
2. **Interactive Tax Payment Guide + Geo-Tagged Property Locator**
   - 6-step beginner-friendly guide with progress bar, tips, quick action links, and Read-Aloud accessibility.
   - **Geo-Tag Map**: Capture live GPS or click the interactive Bengaluru Zone (A–F) map, auto-detect zone & ward, attach a front photo with GPS watermark overlay, save to SQLite, and open in Google Maps / OpenStreetMap.
3. **Direct Access to Official Karnataka Tax Portals**
   - Verified links to **BBMP Tax Portal**, **e-Swathu**, **Panchatantra 2.0**, and **KarnatakaOne**, plus a one-click copy helper for your property details.
4. **Transparent Tax Calculation Breakdown**
   - Pure Python BBMP **Unit Area Value (UAV)** formula shown step-by-step: Gross Annual Value (`G`) − Depreciation (`I`) → Base Tax + 24% Cess (Health 15% + Library 6% + Beggary 3%) − 5% Early Rebate (or + 2%/month late penalty).
5. **AI Agent with Approval-Gated Payments**
   - Bilingual AI assistant that answers queries in English or Kannada and drafts payments using your details.
   - **Human-in-the-loop safety**: NEVER charges silently — always displays an explicit **Approve & Pay / Cancel** card first, plus sends a **pre-reminder consent check** before the rebate alert window.
6. **Early Reminders (3, 5, or 7 Days Before Rebate Period Ends)**
   - Select **3, 5, or 7 days** before the rebate deadline, choose In-App / SMS / WhatsApp alerts, test with a custom deadline date, and click **Simulate Early Alert Now** to preview the full reminder + AI consent flow.

---

## How to Run

Open a terminal inside `kar_tax_ease` and run:

```powershell
python app.py
```

Then open **http://localhost:8000** in your browser (also responsive on mobile view!).

### Pre-seeded Demo Accounts

| Mobile Number | Name | Default Language | Sample Property |
| :--- | :--- | :--- | :--- |
| `9876543210` | Rajesh Kumar | English | Indiranagar Home (Zone A) |
| `9845012345` | Kavitha Shetty | ಕನ್ನಡ (Kannada) | Jayanagar Duplex (Zone B) & Whitefield Shop (Zone C) |

*(Or enter any new 10-digit number to register automatically!)*

---

## Project Structure (Easy to Read for Python Beginners)

- [app.py](app.py) — Web server + API endpoints using Python's `http.server`.
- [tax_calculator.py](tax_calculator.py) — Pure Python BBMP UAV tax formula & geo-zone detection helper.
- [ai_agent.py](ai_agent.py) — Bilingual AI assistant logic & approval-gated payment drafting.
- [database.py](database.py) — SQLite storage (`tax_ease.db` auto-created on first run).
- `static/` — Responsive mobile-first frontend (`index.html`, `styles.css`, `translations.js`, `app.js`).

> **Note:** This is a prototype using simulated OTPs, simulated SMS/WhatsApp reminders, illustrative BBMP UAV rates, and simulated payments. Always verify final tax demands and complete real transactions on the official Karnataka government portals.
