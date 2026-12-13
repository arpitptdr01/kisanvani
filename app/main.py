"""FastAPI backend for KisanVaani: Voice Sowing & Watering Assistant."""

from __future__ import annotations

import os
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from xml.sax.saxutils import escape

from dotenv import load_dotenv
from fastapi import FastAPI, Form, Query
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles

from app.agronomy import (
    STAGE_LABELS,
    evaluate_agronomy_rules,
    list_supported_crops,
    list_supported_villages,
)
from app.models import (
    AnalyzeQueryRequest,
    AnalyzeQueryResponse,
    ConfirmCallRequest,
    DetectedSlots,
    PilotCallFeedback,
    PilotMetricsSummary,
)
from app.mp_locations import search_mp_locations
from app.nlu import extract_farming_slots
from app.pilot_db import get_pilot_summary, init_pilot_db, log_pilot_call
from app.weather import get_village_weather


load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_pilot_db()
    yield


app = FastAPI(
    title="KisanVaani: Voice Sowing & Watering Assistant",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/api/health")
async def health_check() -> dict:
    """Return service status and active NLU/weather capabilities."""
    return {
        "status": "ok",
        "app": "KisanVaani",
        "region": "Madhya Pradesh (All Districts, Cities & Villages)",
        "gemini_enabled": bool(os.getenv("GEMINI_API_KEY", "").strip()),
        "weather_provider": "Open-Meteo (with scenario & offline fallback)",
    }


@app.get("/api/locations")
async def search_locations(
    q: str = Query(default="", max_length=80),
    limit: int = Query(default=25, ge=1, le=100),
) -> dict:
    """Search Madhya Pradesh districts, cities, tehsils, and villages."""
    results = await search_mp_locations(q, limit=limit)
    return {"state": "Madhya Pradesh", "count": len(results), "locations": results}


@app.get("/api/metadata")
async def get_metadata() -> dict:
    """Return supported villages, crops, stages, and weather demo scenarios."""
    return {
        "villages": list_supported_villages(),
        "crops": list_supported_crops(),
        "stages": [{"key": k, "label": v} for k, v in STAGE_LABELS.items()],
        "scenarios": [
            {"key": "auto", "label": "Live Village Forecast (Open-Meteo)"},
            {"key": "rain_tomorrow", "label": "Rain Expected Tomorrow (14.5 mm, 80%)"},
            {"key": "dry_spell", "label": "Dry & Hot Spell (0.4 mm, 10%)"},
            {"key": "heavy_rain", "label": "Heavy Rain Alert (46 mm / 48h)"},
            {"key": "optimal_sowing", "label": "Optimal Moist Sowing Window (23.5°C)"},
        ],
    }


@app.post("/api/analyze", response_model=AnalyzeQueryResponse)
async def analyze_farmer_query(payload: AnalyzeQueryRequest) -> AnalyzeQueryResponse:
    """Run Step 1->2->3: dialect extraction, weather lookup, confirmation & rules advice."""
    call_id = f"KV-{uuid.uuid4().hex[:6].upper()}"
    detected = extract_farming_slots(
        query=payload.query,
        language=payload.language,
        village_hint=payload.village_hint,
        crop_hint=payload.crop_hint,
        stage_hint=payload.stage_hint,
    )
    weather = await get_village_weather(detected.village, payload.weather_scenario)
    advice = evaluate_agronomy_rules(
        intent=detected.intent,
        crop_key=detected.crop,
        crop_stage=detected.crop_stage,
        village=weather.village,
        weather=weather,
        language=payload.language,
    )

    return AnalyzeQueryResponse(
        call_id=call_id,
        requires_confirmation=not payload.confirmed,
        detected=detected,
        weather=weather,
        advice=advice,
    )


@app.post("/api/confirm", response_model=AnalyzeQueryResponse)
async def confirm_and_advise(payload: ConfirmCallRequest) -> AnalyzeQueryResponse:
    """Re-evaluate after farmer confirms or corrects detected crop, stage, and village."""
    call_id = f"KV-{uuid.uuid4().hex[:6].upper()}"
    weather = await get_village_weather(payload.village, payload.weather_scenario)
    advice = evaluate_agronomy_rules(
        intent=payload.intent,
        crop_key=payload.crop,
        crop_stage=payload.crop_stage,
        village=weather.village,
        weather=weather,
        language=payload.language,
    )
    detected = DetectedSlots(
        intent=payload.intent,
        crop=payload.crop,
        crop_display=payload.crop.title(),
        crop_stage=payload.crop_stage,
        village=weather.village,
        confidence=1.0,
        dialect_notes="Farmer confirmed crop & village via IVR confirmation gate",
        parser_engine="farmer-confirmed",
    )

    return AnalyzeQueryResponse(
        call_id=call_id,
        requires_confirmation=False,
        detected=detected,
        weather=weather,
        advice=advice,
    )


@app.get("/api/pilot/metrics", response_model=PilotMetricsSummary)
async def pilot_metrics() -> PilotMetricsSummary:
    """Return aggregated 50-farmer pilot evaluation KPIs."""
    return get_pilot_summary()


@app.post("/api/pilot/feedback", response_model=PilotMetricsSummary)
async def submit_pilot_feedback(feedback: PilotCallFeedback) -> PilotMetricsSummary:
    """Log dialect accuracy, agronomist agreement, and savings for a test call."""
    log_pilot_call(feedback)
    return get_pilot_summary()


# --- Basic Phone Telephony IVR (TwiML-compatible webhooks) ---

@app.post("/api/ivr/voice")
async def ivr_voice_entry() -> Response:
    """Toll-free IVR greeting webhook for basic feature phones (no internet required)."""
    twiml = """<?xml version="1.0" encoding="UTF-8"?>
<Response>
  <Gather input="speech dtmf" language="hi-IN" numDigits="1" timeout="6" action="/api/ivr/gather" method="POST">
    <Say language="hi-IN">नमस्ते, किसान वाणी में आपका स्वागत है। सिंचाई या बुवाई से जुड़ा अपना सवाल बोलें, या गेहूँ की सलाह के लिए 1 दबाएँ।</Say>
    <Say language="en-IN">Welcome to KisanVaani. Speak your crop, village, and question, or press 1 for a sample wheat check.</Say>
  </Gather>
  <Say language="en-IN">We did not hear your question. Please call back anytime on our toll-free number.</Say>
</Response>"""
    return Response(content=twiml, media_type="application/xml")


@app.post("/api/ivr/gather")
async def ivr_gather_handler(
    SpeechResult: str = Form(default=""),
    Digits: str = Form(default=""),
) -> Response:
    """Process speech/DTMF from basic phone call, repeat confirmation, or speak advice."""
    if Digits == "1" and not SpeechResult:
        query = "Should I water wheat today in Sehore?"
    elif Digits == "2" and not SpeechResult:
        query = "Should I sow soybean today in Indore?"
    else:
        query = SpeechResult or "Should I water today?"

    detected = extract_farming_slots(query=query, language="hi-IN")
    weather = await get_village_weather(detected.village, "auto")
    advice = evaluate_agronomy_rules(
        intent=detected.intent,
        crop_key=detected.crop,
        crop_stage=detected.crop_stage,
        village=weather.village,
        weather=weather,
        language="en-IN",
    )

    safe_confirm = escape(advice.confirmation_prompt)
    safe_advice = escape(advice.spoken_advice)
    twiml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
  <Say language="en-IN">{safe_confirm}</Say>
  <Pause length="1"/>
  <Say language="en-IN">{safe_advice}</Say>
</Response>"""
    return Response(content=twiml, media_type="application/xml")


app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
async def serve_index() -> FileResponse:
    """Serve the KisanVaani interactive prototype UI."""
    return FileResponse(str(STATIC_DIR / "index.html"))
