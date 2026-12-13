"""Pydantic schemas for KisanVaani IVR, weather, agronomy, and pilot telemetry."""

from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field


LanguageCode = Literal["en-IN", "hi-IN", "mr-IN", "pa-IN", "te-IN", "ta-IN"]
WeatherScenario = Literal[
    "auto",
    "rain_tomorrow",
    "dry_spell",
    "heavy_rain",
    "optimal_sowing",
]
IntentType = Literal["irrigation", "sowing", "crop_health", "general"]
ActionCode = Literal[
    "WAIT_IRRIGATE",
    "IRRIGATE_NOW",
    "DELAY_SOWING",
    "SOW_NOW",
    "CHECK_CROP_HEALTH",
    "CONFIRM_FIRST",
]


class WeatherForecast(BaseModel):
    """Village-level weather forecast and uncertainty band."""

    village: str
    district: str
    state: str
    latitude: float
    longitude: float
    source: str
    temp_c: float
    temp_min_c: Optional[float] = None
    temp_max_c: Optional[float] = None
    humidity_pct: int
    wind_kmh: float
    rain_today_mm: float
    rain_tomorrow_mm: float
    rain_prob_tomorrow_pct: int
    next_48h_rain_mm: float
    forecast_uncertainty: str
    condition_label: str


class DetectedSlots(BaseModel):
    """Structured farming entities extracted from a voice/text query."""

    intent: IntentType = Field(description="Whether farmer is asking about irrigation or sowing.")
    crop: str = Field(description="Canonical crop key, e.g., wheat, rice, cotton, soybean.")
    crop_display: str = Field(description="Human-readable crop name.")
    crop_stage: str = Field(description="Canonical crop growth stage.")
    village: str = Field(description="Detected or fallback village name.")
    confidence: float = Field(ge=0.0, le=1.0, description="NLU confidence score.")
    dialect_notes: str = Field(description="Notes on regional keywords or dialect match.")
    parser_engine: str = Field(description="Engine used: 'gemini-4-hydrogen' or 'multilingual-rules'.")


class AgronomyAdvice(BaseModel):
    """Rule-grounded irrigation or sowing recommendation with safety confirmation."""

    action_code: ActionCode
    headline: str
    spoken_advice: str
    localized_advice: str
    confirmation_prompt: str
    localized_confirmation_prompt: str
    rule_citation: str
    uncertainty_note: str
    estimated_water_saved_liters: int = 0
    estimated_seed_saved_kg: float = 0.0
    risk_level: Literal["low", "medium", "high"] = "low"


class AnalyzeQueryRequest(BaseModel):
    """Incoming query from the Web IVR simulator or voice prompt."""

    query: str = Field(..., min_length=1, max_length=500)
    language: LanguageCode = "en-IN"
    village_hint: Optional[str] = None
    crop_hint: Optional[str] = None
    stage_hint: Optional[str] = None
    weather_scenario: WeatherScenario = "auto"
    confirmed: bool = False


class ConfirmCallRequest(BaseModel):
    """Explicit confirmation of detected crop, stage, and village before advising."""

    query: str = Field(..., min_length=1, max_length=500)
    language: LanguageCode = "en-IN"
    intent: IntentType = "irrigation"
    crop: str = "wheat"
    crop_stage: str = "flowering"
    village: str = "Sehore"
    weather_scenario: WeatherScenario = "auto"


class AnalyzeQueryResponse(BaseModel):
    """Complete 3-step pipeline response (Call -> Analyze -> Advise)."""

    call_id: str
    requires_confirmation: bool
    detected: DetectedSlots
    weather: WeatherForecast
    advice: AgronomyAdvice


class PilotCallFeedback(BaseModel):
    """Feedback logged during the 50-farmer pilot test."""

    call_id: str
    farmer_phone_masked: str = Field(default="+91-98XXX-XX410")
    language: LanguageCode = "hi-IN"
    village: str
    crop: str
    intent: IntentType
    action_code: ActionCode
    dialect_accurate: bool = True
    agronomist_agreed: bool = True
    water_saved_liters: int = 0
    seed_saved_kg: float = 0.0
    notes: str = ""


class PilotMetricsSummary(BaseModel):
    """Aggregated 50-farmer pilot evaluation metrics."""

    pilot_farmers_enrolled: int
    pilot_duration_days: int
    total_calls_logged: int
    dialect_accuracy_pct: float
    agronomist_agreement_pct: float
    total_water_saved_liters: int
    total_seed_saved_kg: float
    recent_calls: list[dict]
