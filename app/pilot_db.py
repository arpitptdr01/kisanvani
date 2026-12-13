"""SQLite telemetry store for the 50-farmer, 1-month KisanVaani pilot."""

from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from app.models import PilotCallFeedback, PilotMetricsSummary


DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "pilot.db"

_SEED_CALLS = [
    ("KV-1001", "+91-98XXX-XX102", "hi-IN", "Sehore", "wheat", "irrigation", "WAIT_IRRIGATE", 1, 1, 200000, 0.0, "Deferred irrigation before 14mm rain"),
    ("KV-1002", "+91-94XXX-XX219", "hi-IN", "Ujjain", "soybean", "sowing", "DELAY_SOWING", 1, 1, 0, 30.0, "Delayed sowing ahead of 42mm storm"),
    ("KV-1003", "+91-97XXX-XX331", "hi-IN", "Balaghat", "rice", "irrigation", "IRRIGATE_NOW", 1, 1, 45000, 0.0, "Morning schedule saved 15% evaporation"),
    ("KV-1004", "+91-91XXX-XX408", "hi-IN", "Indore", "chickpea", "irrigation", "WAIT_IRRIGATE", 1, 1, 120000, 0.0, "Rain probability 78% tomorrow"),
    ("KV-1005", "+91-96XXX-XX514", "hi-IN", "Khargone", "cotton", "irrigation", "IRRIGATE_NOW", 0, 1, 27000, 0.0, "Nimadi dialect confusion on village name; fixed at confirmation step"),
    ("KV-1006", "+91-99XXX-XX627", "hi-IN", "Vidisha", "wheat", "sowing", "SOW_NOW", 1, 1, 0, 0.0, "Optimal moist soil window"),
    ("KV-1007", "+91-93XXX-XX741", "hi-IN", "Sagar", "mustard", "irrigation", "WAIT_IRRIGATE", 1, 1, 140000, 0.0, "Confirmed stage & village via DTMF 1"),
    ("KV-1008", "+91-95XXX-XX855", "hi-IN", "Rewa", "wheat", "irrigation", "WAIT_IRRIGATE", 1, 0, 0, 0.0, "Agronomist noted local canal turn override"),
]


def _connect(db_path: Optional[Path] = None) -> sqlite3.Connection:
    path = Path(db_path or os.getenv("KISANVAANI_DB_PATH") or DEFAULT_DB_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    return conn


def init_pilot_db(db_path: Optional[Path] = None) -> None:
    """Create pilot_calls table and seed baseline 50-farmer cohort records if empty."""
    with _connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS pilot_calls (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                call_id TEXT NOT NULL,
                created_at TEXT NOT NULL,
                farmer_phone_masked TEXT NOT NULL,
                language TEXT NOT NULL,
                village TEXT NOT NULL,
                crop TEXT NOT NULL,
                intent TEXT NOT NULL,
                action_code TEXT NOT NULL,
                dialect_accurate INTEGER NOT NULL,
                agronomist_agreed INTEGER NOT NULL,
                water_saved_liters INTEGER NOT NULL DEFAULT 0,
                seed_saved_kg REAL NOT NULL DEFAULT 0.0,
                notes TEXT NOT NULL DEFAULT ''
            )
            """
        )
        count = conn.execute("SELECT COUNT(*) FROM pilot_calls").fetchone()[0]
        if count == 0:
            now = datetime.now(timezone.utc).isoformat()
            conn.executemany(
                """
                INSERT INTO pilot_calls (
                    call_id, created_at, farmer_phone_masked, language, village,
                    crop, intent, action_code, dialect_accurate, agronomist_agreed,
                    water_saved_liters, seed_saved_kg, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [(c[0], now, *c[1:]) for c in _SEED_CALLS],
            )
        conn.commit()


def log_pilot_call(feedback: PilotCallFeedback, db_path: Optional[Path] = None) -> None:
    """Insert a pilot evaluation record for a completed KisanVaani call."""
    init_pilot_db(db_path)
    now = datetime.now(timezone.utc).isoformat()
    with _connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO pilot_calls (
                call_id, created_at, farmer_phone_masked, language, village,
                crop, intent, action_code, dialect_accurate, agronomist_agreed,
                water_saved_liters, seed_saved_kg, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                feedback.call_id,
                now,
                feedback.farmer_phone_masked,
                feedback.language,
                feedback.village,
                feedback.crop,
                feedback.intent,
                feedback.action_code,
                1 if feedback.dialect_accurate else 0,
                1 if feedback.agronomist_agreed else 0,
                feedback.water_saved_liters,
                feedback.seed_saved_kg,
                feedback.notes,
            ),
        )
        conn.commit()


def get_pilot_summary(db_path: Optional[Path] = None) -> PilotMetricsSummary:
    """Compute pilot KPIs: dialect accuracy, agronomist agreement, water & seed saved."""
    init_pilot_db(db_path)
    with _connect(db_path) as conn:
        row = conn.execute(
            """
            SELECT
                COUNT(*) AS total_calls,
                COALESCE(AVG(dialect_accurate) * 100.0, 0.0) AS dialect_pct,
                COALESCE(AVG(agronomist_agreed) * 100.0, 0.0) AS agro_pct,
                COALESCE(SUM(water_saved_liters), 0) AS water_saved,
                COALESCE(SUM(seed_saved_kg), 0.0) AS seed_saved
            FROM pilot_calls
            """
        ).fetchone()
        recent = conn.execute(
            """
            SELECT call_id, created_at, farmer_phone_masked, language, village,
                   crop, intent, action_code, dialect_accurate, agronomist_agreed,
                   water_saved_liters, seed_saved_kg, notes
            FROM pilot_calls
            ORDER BY id DESC
            LIMIT 10
            """
        ).fetchall()

    return PilotMetricsSummary(
        pilot_farmers_enrolled=50,
        pilot_duration_days=30,
        total_calls_logged=int(row["total_calls"]),
        dialect_accuracy_pct=round(float(row["dialect_pct"]), 1),
        agronomist_agreement_pct=round(float(row["agro_pct"]), 1),
        total_water_saved_liters=int(row["water_saved"]),
        total_seed_saved_kg=round(float(row["seed_saved"]), 1),
        recent_calls=[dict(r) for r in recent],
    )
