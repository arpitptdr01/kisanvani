"""Automated tests for KisanVaani IVR, agronomy rules, NLU, and pilot telemetry."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    db_file = tmp_path / "test_pilot.db"
    monkeypatch.setenv("KISANVAANI_DB_PATH", str(db_file))
    # Ensure rule-based NLU runs deterministically in unit tests without external API calls
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with TestClient(app) as test_client:
        yield test_client


def test_health_and_homepage(client: TestClient) -> None:
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["app"] == "KisanVaani"

    home = client.get("/")
    assert home.status_code == 200
    assert "KisanVaani: Voice Sowing &amp; Watering Assistant" in home.text


def test_analyze_hinglish_irrigation_requires_confirmation_and_waits_for_rain(client: TestClient) -> None:
    resp = client.post(
        "/api/analyze",
        json={
            "query": "Kya aaj Sehore mein gehu mein paani dalu?",
            "language": "hi-IN",
            "weather_scenario": "rain_tomorrow",
            "confirmed": False,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["requires_confirmation"] is True
    assert data["detected"]["crop"] == "wheat"
    assert data["detected"]["village"] == "Sehore"
    assert data["detected"]["intent"] == "irrigation"
    assert data["advice"]["action_code"] == "WAIT_IRRIGATE"
    assert "अनिश्चितता" in data["advice"]["localized_advice"]
    assert "Forecast uncertainty" in data["advice"]["uncertainty_note"]


def test_confirm_step_clears_confirmation_and_handles_dry_spell(client: TestClient) -> None:
    resp = client.post(
        "/api/confirm",
        json={
            "query": "Should I irrigate cotton in Khargone today?",
            "language": "en-IN",
            "intent": "irrigation",
            "crop": "cotton",
            "crop_stage": "flowering",
            "village": "Khargone",
            "weather_scenario": "dry_spell",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["requires_confirmation"] is False
    assert data["advice"]["action_code"] == "IRRIGATE_NOW"
    assert data["weather"]["village"] == "Khargone"
    assert data["weather"]["state"] == "Madhya Pradesh"


def test_mp_locations_search_and_metadata(client: TestClient) -> None:
    meta = client.get("/api/metadata")
    assert meta.status_code == 200
    villages = meta.json()["villages"]
    names = {v["name"] for v in villages}
    assert {"Bhopal", "Indore", "Jabalpur", "Gwalior", "Ujjain", "Rewa", "Ashta"}.issubset(names)
    assert all(v["state"] == "Madhya Pradesh" for v in villages)

    loc_resp = client.get("/api/locations", params={"q": "pipariya"})
    assert loc_resp.status_code == 200
    loc_data = loc_resp.json()
    assert loc_data["state"] == "Madhya Pradesh"
    assert any(item["name"] == "Pipariya" for item in loc_data["locations"])


def test_sowing_rules_delay_on_heavy_rain_and_allow_on_optimal_window(client: TestClient) -> None:
    heavy = client.post(
        "/api/analyze",
        json={
            "query": "Indore mein kal soybean ki buvai kar sakte hain?",
            "language": "hi-IN",
            "weather_scenario": "heavy_rain",
            "confirmed": True,
        },
    )
    assert heavy.status_code == 200
    assert heavy.json()["detected"]["intent"] == "sowing"
    assert heavy.json()["detected"]["crop"] == "soybean"
    assert heavy.json()["advice"]["action_code"] == "DELAY_SOWING"

    optimal = client.post(
        "/api/analyze",
        json={
            "query": "Indore mein kal soybean ki buvai kar sakte hain?",
            "language": "en-IN",
            "weather_scenario": "optimal_sowing",
            "confirmed": True,
        },
    )
    assert optimal.status_code == 200
    assert optimal.json()["advice"]["action_code"] == "SOW_NOW"


def test_pilot_metrics_and_feedback_logging(client: TestClient) -> None:
    initial = client.get("/api/pilot/metrics")
    assert initial.status_code == 200
    initial_data = initial.json()
    assert initial_data["pilot_farmers_enrolled"] == 50
    assert initial_data["total_calls_logged"] >= 8

    logged = client.post(
        "/api/pilot/feedback",
        json={
            "call_id": "KV-TEST01",
            "language": "hi-IN",
            "village": "Sehore",
            "crop": "wheat",
            "intent": "irrigation",
            "action_code": "WAIT_IRRIGATE",
            "dialect_accurate": True,
            "agronomist_agreed": True,
            "water_saved_liters": 200000,
            "seed_saved_kg": 0.0,
            "notes": "Test pilot log",
        },
    )
    assert logged.status_code == 200
    updated = logged.json()
    assert updated["total_calls_logged"] == initial_data["total_calls_logged"] + 1
    assert updated["total_water_saved_liters"] == initial_data["total_water_saved_liters"] + 200000


def test_crop_health_yellowing_safe_triage(client: TestClient) -> None:
    resp = client.post(
        "/api/analyze",
        json={
            "query": "Mere gehu peele ho rahe hain, kya khad ya dawai dalu Bhopal mein?",
            "language": "hi-IN",
            "weather_scenario": "dry_spell",
            "confirmed": True,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["detected"]["intent"] == "crop_health"
    assert data["detected"]["crop"] == "wheat"
    assert data["detected"]["village"] == "Bhopal"
    assert data["advice"]["action_code"] == "CHECK_CROP_HEALTH"
    assert "1800-180-1551" in data["advice"]["localized_advice"]
    assert "KVK" in data["advice"]["rule_citation"]


def test_ivr_twiml_webhooks(client: TestClient) -> None:
    voice = client.post("/api/ivr/voice")
    assert voice.status_code == 200
    assert "<Gather" in voice.text
    assert "KisanVaani" in voice.text

    gather = client.post("/api/ivr/gather", data={"Digits": "1", "SpeechResult": ""})
    assert gather.status_code == 200
    assert "<Response>" in gather.text
    assert "Confirmation check" in gather.text
