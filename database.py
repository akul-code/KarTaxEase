"""
database.py
-----------
Simple SQLite database layer using Python's built-in sqlite3 module.
Stores:
  - users (registered phone numbers, language preference, reminder settings)
  - otp_codes (temporary 6-digit OTPs for phone-number login)
  - sessions (active login tokens)
  - properties (geo-tagged properties linked to user's phone number)
  - payments (approval-gated AI payments & completed receipts)
  - notifications (3/5/7 day early reminders & pre-reminder AI prompts)
  - chat_messages (conversation history with the AI agent)
"""

import os
import sqlite3
from datetime import datetime, timedelta

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tax_ease.db")


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Creates all tables and seeds realistic demo accounts on first run."""
    conn = get_conn()
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            phone TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            language TEXT DEFAULT 'en',
            reminder_days INTEGER DEFAULT 5,
            notify_in_app INTEGER DEFAULT 1,
            notify_sms INTEGER DEFAULT 1,
            notify_whatsapp INTEGER DEFAULT 1,
            pre_reminder_mode TEXT DEFAULT 'ask_before_pay',
            custom_deadline TEXT DEFAULT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS otp_codes (
            phone TEXT PRIMARY KEY,
            otp TEXT NOT NULL,
            expires_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS sessions (
            token TEXT PRIMARY KEY,
            phone TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (phone) REFERENCES users(phone)
        );

        CREATE TABLE IF NOT EXISTS properties (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            phone TEXT NOT NULL,
            nickname TEXT NOT NULL,
            pid_masked TEXT NOT NULL,
            address TEXT NOT NULL,
            zone TEXT NOT NULL,
            ward TEXT NOT NULL,
            usage TEXT NOT NULL,
            built_up_area REAL NOT NULL,
            parking_area REAL DEFAULT 0,
            building_age INTEGER DEFAULT 5,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            photo_name TEXT DEFAULT '',
            photo_data TEXT DEFAULT '',
            geo_verified_at TEXT,
            payment_status TEXT DEFAULT 'pending',
            last_paid_receipt TEXT DEFAULT '',
            last_paid_at TEXT DEFAULT '',
            FOREIGN KEY (phone) REFERENCES users(phone)
        );

        CREATE TABLE IF NOT EXISTS payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            phone TEXT NOT NULL,
            property_id INTEGER,
            property_name TEXT NOT NULL,
            amount REAL NOT NULL,
            base_tax REAL NOT NULL,
            total_cess REAL NOT NULL,
            rebate_amount REAL DEFAULT 0,
            penalty_amount REAL DEFAULT 0,
            payment_method TEXT DEFAULT 'UPI',
            payer_note TEXT DEFAULT '',
            source TEXT DEFAULT 'ai_agent',
            status TEXT DEFAULT 'pending_approval',
            receipt_no TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            decided_at TEXT DEFAULT NULL
        );

        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            phone TEXT NOT NULL,
            kind TEXT NOT NULL,
            title_en TEXT NOT NULL,
            title_kn TEXT NOT NULL,
            body_en TEXT NOT NULL,
            body_kn TEXT NOT NULL,
            channel TEXT DEFAULT 'In-App, SMS, WhatsApp',
            requires_action INTEGER DEFAULT 0,
            action_status TEXT DEFAULT 'none',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS chat_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            phone TEXT NOT NULL,
            sender TEXT NOT NULL,
            message TEXT NOT NULL,
            lang TEXT DEFAULT 'en',
            card_type TEXT DEFAULT '',
            card_id INTEGER DEFAULT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        """
    )

    # Seed demo users if database is empty
    cur.execute("SELECT COUNT(*) FROM users")
    if cur.fetchone()[0] == 0:
        # User 1: Rajesh Kumar (Indiranagar - Zone A)
        soon_deadline = (datetime.now().date() + timedelta(days=5)).isoformat()
        cur.execute(
            """
            INSERT INTO users (phone, name, language, reminder_days, pre_reminder_mode, custom_deadline)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            ("9876543210", "Rajesh Kumar", "en", 5, "ask_before_pay", soon_deadline),
        )
        cur.execute(
            """
            INSERT INTO properties (
                phone, nickname, pid_masked, address, zone, ward, usage,
                built_up_area, parking_area, building_age, latitude, longitude,
                geo_verified_at, payment_status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "9876543210",
                "Indiranagar Home",
                "•••-••••-4821",
                "12th Main, HAL 2nd Stage, Indiranagar, Bengaluru",
                "A",
                "Ward 80",
                "self_occupied",
                1450,
                150,
                9,
                12.9719,
                77.6412,
                datetime.now().strftime("%Y-%m-%d %H:%M"),
                "pending",
            ),
        )

        # Seed a welcoming pre-reminder notification for Rajesh
        cur.execute(
            """
            INSERT INTO notifications (
                phone, kind, title_en, title_kn, body_en, body_kn, channel, requires_action, action_status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "9876543210",
                "pre_reminder",
                "AI Pre-Reminder Check: 5-Day Alert Approaching",
                "AI ಪೂರ್ವ-ಜ್ಞಾಪನೆ ಪರಿಶೀಲನೆ: 5-ದಿನದ ಎಚ್ಚರಿಕೆ ಸಮೀಪಿಸಿದೆ",
                "Your 5-day early rebate alert is active for Indiranagar Home. Should the AI agent prepare your tax payment for approval before the 5% rebate expires?",
                "ನಿಮ್ಮ ಇಂದಿರಾನಗರ ಮನೆಗೆ 5-ದಿನದ ಮುಂಚಿತ ರಿಯಾಯಿತಿ ಎಚ್ಚರಿಕೆ ಸಕ್ರಿಯವಾಗಿದೆ. 5% ರಿಯಾಯಿತಿ ಮುಗಿಯುವ ಮೊದಲು AI ಏಜೆಂಟ್ ನಿಮ್ಮ ಅನುಮೋದನೆಗಾಗಿ ಪಾವತಿಯನ್ನು ಸಿದ್ಧಪಡಿಸಬೇಕೆ?",
                "In-App, SMS, WhatsApp",
                1,
                "pending",
            ),
        )

        # User 2: Kavitha Shetty (Jayanagar - Zone B)
        cur.execute(
            """
            INSERT INTO users (phone, name, language, reminder_days, pre_reminder_mode, custom_deadline)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            ("9845012345", "Kavitha Shetty", "kn", 7, "ask_before_pay", soon_deadline),
        )
        cur.execute(
            """
            INSERT INTO properties (
                phone, nickname, pid_masked, address, zone, ward, usage,
                built_up_area, parking_area, building_age, latitude, longitude,
                geo_verified_at, payment_status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "9845012345",
                "Jayanagar Duplex",
                "•••-••••-7194",
                "4th Block, 9th Main, Jayanagar, Bengaluru",
                "B",
                "Ward 168",
                "tenanted",
                1800,
                200,
                14,
                12.9250,
                77.5938,
                datetime.now().strftime("%Y-%m-%d %H:%M"),
                "pending",
            ),
        )
        cur.execute(
            """
            INSERT INTO properties (
                phone, nickname, pid_masked, address, zone, ward, usage,
                built_up_area, parking_area, building_age, latitude, longitude,
                geo_verified_at, payment_status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "9845012345",
                "Whitefield Shop",
                "•••-••••-3309",
                "ITPL Main Road, Brookefield, Bengaluru",
                "C",
                "Ward 85",
                "commercial",
                650,
                0,
                4,
                12.9698,
                77.7499,
                datetime.now().strftime("%Y-%m-%d %H:%M"),
                "pending",
            ),
        )

    conn.commit()
    conn.close()


def dict_from_row(row):
    return dict(row) if row is not None else None
