"""Dialect/multilingual NLU parser with optional Gemini 4 Hydrogen structured extraction."""

from __future__ import annotations

import os
import re
from typing import Optional

from pydantic import BaseModel, Field

from app.agronomy import CROPS, VILLAGES
from app.models import DetectedSlots, IntentType, LanguageCode


_CROP_ALIASES: dict[str, tuple[str, ...]] = {
    "wheat": ("wheat", "gehu", "gehun", "गेहूं", "गेहूँ", "गहू", "ਕਣਕ", "గోధుమ", "கோதுமை"),
    "rice": ("rice", "paddy", "dhan", "dhaan", "धान", "चावल", "भात", "ਝੋਨਾ", "వరి", "நெல்"),
    "soybean": ("soybean", "soya", "soyabean", "सोयाबीन", "सोया"),
    "cotton": ("cotton", "kapas", "kapaas", "कपास", "नरमा", "कापूस", "ਨਰਮਾ", "పత్తి", "பருத்தி"),
    "mustard": ("mustard", "sarson", "sarso", "सरसों", "सरसो", "मोहरी", "ਸਰ੍ਹੋਂ"),
    "chickpea": ("chickpea", "chana", "gram", "चना", "हरभरा", "छोले"),
    "maize": ("maize", "corn", "makka", "makkai", "मक्का", "मका", "ਮੱਕੀ", "మొక్కజొన్న"),
}

_SOWING_KEYWORDS = (
    "sow", "sowing", "seed", "plant", "planting", "buvai", "buwai", "boai", "bona",
    "boon", "beej", "बुवाई", "बोना", "बीज", "पेरणी", "ਬਿਜਾਈ", "విత్త", "விதை",
)

_IRRIGATION_KEYWORDS = (
    "water", "watering", "irrigate", "irrigation", "paani", "pani", "sinchai",
    "sinchayi", "dalu", "dena", "पानी", "सिंचाई", "पाणी", "ਪਾਣੀ", "ਸਿੰਚਾਈ", "నీరు", "நீர்",
)

_CROP_HEALTH_KEYWORDS = (
    "yellow", "yellowing", "wilt", "wilting", "dying", "blight", "rust", "pest",
    "disease", "fertilizer", "urea", "zinc", "medicine", "pesticide", "fungicide", "spray",
    "peela", "peele", "pila", "pile", "sukh", "sukha", "khatam", "dawai", "dawaa", "dawa",
    "khad", "khaad", "keeda", "kida", "rog", "ratua",
    "पीला", "पीले", "पीलापन", "सूख", "खत्म", "दवाई", "दवा", "खाद", "यूरिया", "छिड़काव", "कीड़ा", "रोग", "रतुआ",
)

_STAGE_ALIASES: dict[str, tuple[str, ...]] = {
    "sowing": ("sow", "sowing", "buvai", "buwai", "seed", "germination", "बुवाई", "पेरणी"),
    "crown_root": ("crown", "cri", "21 day", "20 day", "पहला पानी", "korwan"),
    "flowering": ("flower", "flowering", "phool", "फूल", "बाली", "फुलोरा"),
    "grain_filling": ("grain", "milk", "dana", "दाना", "पकाव"),
    "pod_filling": ("pod", "boll", "phali", "फली", "टिंडा"),
    "harvest": ("harvest", "katai", "कटाई", "पकी", "कापणी"),
}


class _GeminiNLUOutput(BaseModel):
    intent: IntentType = Field(description="Detected farmer intent: irrigation, sowing, crop_health, or general.")
    crop: str = Field(description="Canonical crop key: wheat, rice, soybean, cotton, mustard, chickpea, or maize.")
    crop_stage: str = Field(description="Stage: sowing, crown_root, vegetative, flowering, pod_filling, grain_filling, or harvest.")
    village: str = Field(description="Indian village or town mentioned, or empty string if none.")
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence between 0 and 1.")
    dialect_notes: str = Field(description="Short note on detected dialect/language cues.")


def _rule_parse(
    query: str,
    village_hint: Optional[str],
    crop_hint: Optional[str],
    stage_hint: Optional[str],
) -> DetectedSlots:
    """Fast deterministic dialect & keyword parser for offline/fallback operation."""
    text = query.lower().strip()
    notes: list[str] = []

    # 1. Intent (check crop_health first so yellowing + spray/fertilizer questions triage safely)
    if any(kw in text for kw in _CROP_HEALTH_KEYWORDS):
        intent: IntentType = "crop_health"
        notes.append("Matched crop-health / yellowing / fertilizer terms")
    elif any(kw in text for kw in _SOWING_KEYWORDS):
        intent = "sowing"
        notes.append("Matched sowing/seed terms")
    elif any(kw in text for kw in _IRRIGATION_KEYWORDS):
        intent = "irrigation"
        notes.append("Matched watering/irrigation terms")
    else:
        intent = "irrigation"
        notes.append("Defaulted to irrigation check")

    # 2. Crop
    detected_crop = None
    for crop_key, aliases in _CROP_ALIASES.items():
        if any(alias in text for alias in aliases):
            detected_crop = crop_key
            notes.append(f"Matched crop '{crop_key}'")
            break
    if not detected_crop:
        detected_crop = crop_hint if crop_hint in CROPS else "wheat"

    # 3. Stage
    detected_stage = None
    for stage_key, aliases in _STAGE_ALIASES.items():
        if any(alias in text for alias in aliases):
            detected_stage = stage_key
            break
    if not detected_stage:
        if intent == "sowing":
            detected_stage = "sowing"
        elif stage_hint:
            detected_stage = stage_hint
        else:
            detected_stage = "flowering"

    # 4. Madhya Pradesh Village / City
    detected_village = None
    for v_key, v_info in sorted(VILLAGES.items(), key=lambda kv: len(kv[0]), reverse=True):
        if re.search(rf"\b{re.escape(v_key)}\b", text) or v_info.name.lower() in text:
            detected_village = v_info.name
            notes.append(f"Matched MP location '{v_info.name}'")
            break

    if not detected_village:
        stop_words = {
            "today", "tomorrow", "rain", "water", "crop", "field", "aaj", "kal",
            "gehu", "dhan", "soybean", "chana", "paani", "pani", "khet", "fasal", "kya",
        }
        m = re.search(r"(?:in|at|from|village|gaon|city|shehar)\s+([a-zA-Z]{3,24})", text)
        if not m:
            m = re.search(r"\b([a-zA-Z]{3,24})\s+(?:mein|me|gaon|village)\b", text)
        if m:
            candidate = m.group(1).strip().lower()
            if candidate not in stop_words:
                detected_village = candidate.title()
                notes.append(f"Extracted MP village/city '{detected_village}'")
        if not detected_village:
            detected_village = (village_hint or "Sehore").strip().title()

    confidence = 0.91 if len(notes) >= 2 else 0.78

    crop_profile = CROPS.get(detected_crop, CROPS["wheat"])
    return DetectedSlots(
        intent=intent,
        crop=crop_profile.key,
        crop_display=crop_profile.display_name,
        crop_stage=detected_stage,
        village=detected_village,
        confidence=confidence,
        dialect_notes="; ".join(notes),
        parser_engine="multilingual-rules",
    )


def _try_gemini_parse(
    query: str,
    language: LanguageCode,
    village_hint: Optional[str],
    crop_hint: Optional[str],
    stage_hint: Optional[str],
) -> Optional[DetectedSlots]:
    """Use Gemini 4 Hydrogen structured output when GEMINI_API_KEY is available."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None

    try:
        from google import genai

        client = genai.Client(api_key=api_key)
        prompt = (
            f"Farmer voice transcript (language={language}): {query!r}\n"
            f"Optional IVR profile defaults -> village={village_hint or 'Sehore'}, "
            f"crop={crop_hint or 'wheat'}, stage={stage_hint or 'vegetative'}.\n"
            "Extract the canonical farming intent, crop key (one of wheat, rice, soybean, cotton, "
            "mustard, chickpea, maize), crop_stage (one of sowing, crown_root, vegetative, "
            "flowering, pod_filling, grain_filling, harvest), and village name. If omitted in the "
            "transcript, fall back to the IVR profile defaults."
        )

        interaction = client.interactions.create(
            model="gemini-4-hydrogen",
            input=prompt,
            system_instruction=(
                "You are a Madhya Pradesh (MP) agricultural dialect NLU extractor for KisanVaani IVR. "
                "Map Hindi, Hinglish, Malwi, Bundeli, Bagheli, Nimadi, and English farming queries "
                "accurately into canonical crop, stage, and Madhya Pradesh village/city names."
            ),
            response_format={
                "type": "text",
                "mime_type": "application/json",
                "schema": _GeminiNLUOutput.model_json_schema(),
            },
        )
        parsed = _GeminiNLUOutput.model_validate_json(interaction.output_text)
        crop_key = parsed.crop.lower() if parsed.crop.lower() in CROPS else (crop_hint or "wheat")
        crop_profile = CROPS[crop_key]
        village_name = parsed.village.strip().title() if parsed.village.strip() else (village_hint or "Sehore")

        return DetectedSlots(
            intent=parsed.intent,
            crop=crop_profile.key,
            crop_display=crop_profile.display_name,
            crop_stage=parsed.crop_stage,
            village=village_name,
            confidence=parsed.confidence,
            dialect_notes=parsed.dialect_notes,
            parser_engine="gemini-4-hydrogen",
        )
    except Exception:
        return None


def extract_farming_slots(
    query: str,
    language: LanguageCode = "en-IN",
    village_hint: Optional[str] = None,
    crop_hint: Optional[str] = None,
    stage_hint: Optional[str] = None,
) -> DetectedSlots:
    """Parse farmer query using Gemini 4 Hydrogen if configured, else multilingual rules."""
    gemini_slots = _try_gemini_parse(query, language, village_hint, crop_hint, stage_hint)
    if gemini_slots is not None:
        return gemini_slots
    return _rule_parse(query, village_hint, crop_hint, stage_hint)
