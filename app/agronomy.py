"""Agronomist-approved crop-stage watering & sowing rules engine for KisanVaani."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

from app.models import AgronomyAdvice, IntentType, LanguageCode, WeatherForecast
from app.mp_locations import (
    MP_LOCATIONS as VILLAGES,
    MPLocation as VillageInfo,
    get_mp_location as get_village_info,
    list_local_mp_locations as list_supported_villages,
)


@dataclass(frozen=True)
class CropProfile:
    key: str
    display_name: str
    hindi_name: str
    rain_skip_mm: float
    sowing_min_rain_mm: float
    sowing_max_rain_mm: float
    sowing_temp_min_c: float
    sowing_temp_max_c: float
    water_per_acre_liters: int
    seed_per_acre_kg: float
    critical_stages: tuple[str, ...]


CROPS: Dict[str, CropProfile] = {
    "wheat": CropProfile(
        key="wheat",
        display_name="Wheat (Gehu)",
        hindi_name="गेहूँ",
        rain_skip_mm=5.0,
        sowing_min_rain_mm=0.0,
        sowing_max_rain_mm=15.0,
        sowing_temp_min_c=14.0,
        sowing_temp_max_c=28.0,
        water_per_acre_liters=200000,
        seed_per_acre_kg=40.0,
        critical_stages=("crown_root", "flowering", "grain_filling"),
    ),
    "rice": CropProfile(
        key="rice",
        display_name="Paddy / Rice (Dhan)",
        hindi_name="धान",
        rain_skip_mm=8.0,
        sowing_min_rain_mm=5.0,
        sowing_max_rain_mm=35.0,
        sowing_temp_min_c=20.0,
        sowing_temp_max_c=36.0,
        water_per_acre_liters=300000,
        seed_per_acre_kg=25.0,
        critical_stages=("transplanting", "panicle_initiation", "flowering"),
    ),
    "soybean": CropProfile(
        key="soybean",
        display_name="Soybean",
        hindi_name="सोयाबीन",
        rain_skip_mm=6.0,
        sowing_min_rain_mm=10.0,
        sowing_max_rain_mm=30.0,
        sowing_temp_min_c=22.0,
        sowing_temp_max_c=35.0,
        water_per_acre_liters=150000,
        seed_per_acre_kg=30.0,
        critical_stages=("flowering", "pod_filling"),
    ),
    "cotton": CropProfile(
        key="cotton",
        display_name="Cotton (Kapas)",
        hindi_name="कपास",
        rain_skip_mm=6.0,
        sowing_min_rain_mm=8.0,
        sowing_max_rain_mm=28.0,
        sowing_temp_min_c=21.0,
        sowing_temp_max_c=38.0,
        water_per_acre_liters=180000,
        seed_per_acre_kg=2.0,
        critical_stages=("square_formation", "flowering", "boll_development"),
    ),
    "mustard": CropProfile(
        key="mustard",
        display_name="Mustard (Sarson)",
        hindi_name="सरसों",
        rain_skip_mm=4.5,
        sowing_min_rain_mm=0.0,
        sowing_max_rain_mm=12.0,
        sowing_temp_min_c=15.0,
        sowing_temp_max_c=29.0,
        water_per_acre_liters=140000,
        seed_per_acre_kg=2.5,
        critical_stages=("pre_flowering", "pod_filling"),
    ),
    "chickpea": CropProfile(
        key="chickpea",
        display_name="Chickpea (Chana)",
        hindi_name="चना",
        rain_skip_mm=4.0,
        sowing_min_rain_mm=0.0,
        sowing_max_rain_mm=12.0,
        sowing_temp_min_c=15.0,
        sowing_temp_max_c=30.0,
        water_per_acre_liters=120000,
        seed_per_acre_kg=32.0,
        critical_stages=("branching", "pod_development"),
    ),
    "maize": CropProfile(
        key="maize",
        display_name="Maize (Makka)",
        hindi_name="मक्का",
        rain_skip_mm=6.0,
        sowing_min_rain_mm=5.0,
        sowing_max_rain_mm=25.0,
        sowing_temp_min_c=18.0,
        sowing_temp_max_c=34.0,
        water_per_acre_liters=175000,
        seed_per_acre_kg=8.0,
        critical_stages=("tasseling", "silking", "grain_filling"),
    ),
}

STAGE_LABELS: Dict[str, str] = {
    "sowing": "Sowing / Germination",
    "crown_root": "Crown Root Initiation (CRI)",
    "vegetative": "Vegetative Growth",
    "flowering": "Flowering",
    "pod_filling": "Pod / Boll Development",
    "grain_filling": "Grain Filling",
    "harvest": "Maturity / Pre-Harvest",
}


def list_supported_crops() -> List[dict]:
    """Return supported crops and stages for frontend selectors."""
    return [
        {
            "key": c.key,
            "display_name": c.display_name,
            "hindi_name": c.hindi_name,
            "critical_stages": list(c.critical_stages),
        }
        for c in CROPS.values()
    ]


def _build_confirmation_prompts(
    language: LanguageCode, crop: CropProfile, stage_label: str, village: str
) -> tuple[str, str]:
    """Create bilingual confirmation prompt repeating crop, stage, and village."""
    english = (
        f"Confirmation check: I detected {crop.display_name} at the {stage_label} stage "
        f"in {village} village. Say 'Yes' or press 1 to confirm before I give advice."
    )

    templates = {
        "en-IN": english,
        "hi-IN": (
            f"पुष्टि करें: मैंने {village} गाँव में {crop.hindi_name} ({stage_label}) समझा है। "
            f"सलाह सुनने के लिए 'हाँ' बोलें या 1 दबाएँ, बदलने के लिए 2 दबाएँ।"
        ),
        "mr-IN": (
            f"खात्री करा: {village} गावात {crop.display_name} ({stage_label}) पीक नोंदवले आहे. "
            f"सल्ल्यासाठी 'हो' बोला किंवा 1 दाबा."
        ),
        "pa-IN": (
            f"ਪੁਸ਼ਟੀ ਕਰੋ: {village} ਪਿੰਡ ਵਿੱਚ {crop.display_name} ({stage_label}) ਦਰਜ ਕੀਤਾ ਹੈ। "
            f"ਸਲਾਹ ਲਈ 'ਹਾਂ' ਬੋਲੋ ਜਾਂ 1 ਦਬਾਓ।"
        ),
        "te-IN": (
            f"నిర్ధారించండి: {village} గ్రామంలో {crop.display_name} ({stage_label}) పంటగా గుర్తించాము. "
            f"సలహా కోసం 'అవును' అనండి లేదా 1 నొక్కండి."
        ),
        "ta-IN": (
            f"உறுதிப்படுத்தவும்: {village} கிராமத்தில் {crop.display_name} ({stage_label}) பயிர் என பதிவு செய்யப்பட்டது. "
            f"ஆலோசனை பெற 1 அழுத்தவும்."
        ),
    }
    return english, templates.get(language, english)


def _localize_advice(
    language: LanguageCode,
    action_code: str,
    crop: CropProfile,
    village: str,
    weather: WeatherForecast,
    uncertainty: str,
) -> str:
    """Return concise, voice-ready localized advice matching action_code."""
    if language == "hi-IN":
        if action_code == "WAIT_IRRIGATE":
            return (
                f"आज सिंचाई रोक दें। {village} में कल {weather.rain_tomorrow_mm:.0f} मिमी बारिश "
                f"({weather.rain_prob_tomorrow_pct}% संभावना) होने का अनुमान है। "
                f"पूर्वानुमान अनिश्चितता: {uncertainty}। कल सुबह मौसम फिर जांचें।"
            )
        if action_code == "IRRIGATE_NOW":
            rain_phrase = (
                "अगले 48 घंटों में बारिश की संभावना नहीं है (0 मिमी)"
                if weather.next_48h_rain_mm < 0.5
                else f"अगले 48 घंटों में केवल {weather.next_48h_rain_mm:.1f} मिमी बारिश की संभावना है"
            )
            temp_phrase = (
                f"आज दिन का अधिकतम तापमान {weather.temp_max_c:.0f}°C (अभी {weather.temp_c:.0f}°C)"
                if weather.temp_max_c is not None
                else f"तापमान {weather.temp_c:.0f}°C"
            )
            return (
                f"{village} में {crop.hindi_name} के लिए अभी हल्की सिंचाई करें। "
                f"{rain_phrase} और {temp_phrase} है। पूर्वानुमान अनिश्चितता: {uncertainty}।"
            )
        if action_code == "CHECK_CROP_HEALTH":
            weather_guard = (
                f"ध्यान दें: {village} में बारिश ({weather.next_48h_rain_mm:.0f} मिमी) या तेज हवा ({weather.wind_kmh:.0f} किमी/घंटा) है, इसलिए अभी कोई छिड़काव या यूरिया न डालें।"
                if (weather.next_48h_rain_mm >= 5.0 or weather.rain_prob_tomorrow_pct >= 55 or weather.wind_kmh >= 15.0)
                else f"{village} में मौसम साफ है (हवा {weather.wind_kmh:.0f} किमी/घंटा, बारिश 0 मिमी), लेकिन बिना लक्षण जाँचे अंधाधुंध दवाई न डालें।"
            )
            return (
                f"{crop.hindi_name} में पीलेपन/सूखने की 3 मुख्य वजह हो सकती हैं: "
                f"(1) खेत में ज्यादा नमी/जलभराव (इसमें पानी व खाद रोकें), "
                f"(2) पत्तियों पर पीला पाउडर लगे तो पीला रतुआ फफूंद (केवल KVK सलाह से फफूंदनाशी), "
                f"(3) नीचे की पत्तियाँ एकसाथ पीली हों तो नाइट्रोजन/जिंक की कमी या जड़ में दीमक। "
                f"{weather_guard} सटीक दवाई की मात्रा के लिए नज़दीकी KVK या किसान कॉल सेंटर 1800-180-1551 से पुष्टि करें।"
            )
        if action_code == "DELAY_SOWING":
            return (
                f"{village} में {crop.hindi_name} की बुवाई 2 से 3 दिन टाल दें। "
                f"अगले 48 घंटों में {weather.next_48h_rain_mm:.0f} मिमी तेज बारिश से बीज बहने या सड़ने का खतरा है। "
                f"अनुमान अनिश्चितता: {uncertainty}।"
            )
        return (
            f"{village} में {crop.hindi_name} की बुवाई के लिए मौसम अनुकूल है (तापमान {weather.temp_c:.0f}°C)। "
            f"मिट्टी में नमी जांचकर बुवाई शुरू करें। पूर्वानुमान अनिश्चितता: {uncertainty}।"
        )

    if language == "mr-IN":
        if action_code == "WAIT_IRRIGATE":
            return (
                f"आज पाणी देणे थांबवा. {village} मध्ये उद्या {weather.rain_tomorrow_mm:.0f} मिमी पावसाची "
                f"({weather.rain_prob_tomorrow_pct}% शक्यता) आहे. अंदाज अनिश्चितता: {uncertainty}."
            )
        if action_code == "IRRIGATE_NOW":
            return (
                f"{village} मध्ये {crop.display_name} पिकासाठी हलके पाणी द्या. पुढील 48 तासांत पाऊस कमी आहे. "
                f"अंदाज अनिश्चितता: {uncertainty}."
            )
        if action_code == "CHECK_CROP_HEALTH":
            weather_guard = (
                f"ध्यान दें: {village} में बारिश ({weather.next_48h_rain_mm:.0f} मिमी) या तेज हवा ({weather.wind_kmh:.0f} किमी/घंटा) है, इसलिए अभी कोई छिड़काव या यूरिया न डालें।"
                if (weather.next_48h_rain_mm >= 5.0 or weather.rain_prob_tomorrow_pct >= 55 or weather.wind_kmh >= 15.0)
                else f"{village} में मौसम साफ है (हवा {weather.wind_kmh:.0f} किमी/घंटा, बारिश 0 मिमी), लेकिन बिना लक्षण जाँचे अंधाधुंध दवाई न डालें।"
            )
            return (
                f"{crop.hindi_name} में पीलेपन/सूखने की 3 मुख्य वजह हो सकती हैं: "
                f"(1) खेत में ज्यादा नमी/जलभराव (इसमें पानी व खाद रोकें), "
                f"(2) पत्तियों पर पीला पाउडर लगे तो पीला रतुआ फफूंद (केवल KVK सलाह से फफूंदनाशी), "
                f"(3) नीचे की पत्तियाँ एकसाथ पीली हों तो नाइट्रोजन/जिंक की कमी या जड़ में दीमक। "
                f"{weather_guard} सटीक दवाई की मात्रा के लिए नज़दीकी KVK या किसान कॉल सेंटर 1800-180-1551 से पुष्टि करें।"
            )
        if action_code == "DELAY_SOWING":
            return (
                f"{village} मध्ये पेरणी 2-3 दिवस पुढे ढकला; जोरदार पावसामुळे बियाणे खराब होऊ शकते. "
                f"अंदाज अनिश्चितता: {uncertainty}."
            )
        return f"{village} मध्ये {crop.display_name} पेरणीसाठी हवामान योग्य आहे. अंदाज अनिश्चितता: {uncertainty}."

    if language == "pa-IN":
        if action_code == "WAIT_IRRIGATE":
            return (
                f"ਅੱਜ ਸਿੰਚਾਈ ਰੋਕ ਦਿਓ; {village} ਵਿੱਚ ਕੱਲ੍ਹ {weather.rain_tomorrow_mm:.0f} ਮਿਮੀ ਮੀਂਹ "
                f"({weather.rain_prob_tomorrow_pct}% ਸੰਭਾਵਨਾ) ਦੀ ਉਮੀਦ ਹੈ। ਅਨਿਸ਼ਚਿਤਤਾ: {uncertainty}."
            )
        if action_code == "IRRIGATE_NOW":
            return (
                f"{village} ਵਿੱਚ {crop.display_name} ਨੂੰ ਹਲਕਾ ਪਾਣੀ ਦਿਓ। ਅਗਲੇ 48 ਘੰਟਿਆਂ ਵਿੱਚ ਮੀਂਹ ਘੱਟ ਹੈ। "
                f"ਅਨਿਸ਼ਚਿਤਤਾ: {uncertainty}."
            )
        if action_code == "CHECK_CROP_HEALTH":
            weather_guard = (
                f"ध्यान दें: {village} में बारिश ({weather.next_48h_rain_mm:.0f} मिमी) या तेज हवा ({weather.wind_kmh:.0f} किमी/घंटा) है, इसलिए अभी कोई छिड़काव या यूरिया न डालें।"
                if (weather.next_48h_rain_mm >= 5.0 or weather.rain_prob_tomorrow_pct >= 55 or weather.wind_kmh >= 15.0)
                else f"{village} में मौसम साफ है (हवा {weather.wind_kmh:.0f} किमी/घंटा, बारिश 0 मिमी), लेकिन बिना लक्षण जाँचे अंधाधुंध दवाई न डालें।"
            )
            return (
                f"{crop.hindi_name} में पीलेपन/सूखने की 3 मुख्य वजह हो सकती हैं: "
                f"(1) खेत में ज्यादा नमी/जलभराव (इसमें पानी व खाद रोकें), "
                f"(2) पत्तियों पर पीला पाउडर लगे तो पीला रतुआ फफूंद (केवल KVK सलाह से फफूंदनाशी), "
                f"(3) नीचे की पत्तियाँ एकसाथ पीली हों तो नाइट्रोजन/जिंक की कमी या जड़ में दीमक। "
                f"{weather_guard} सटीक दवाई की मात्रा के लिए नज़दीकी KVK या किसान कॉल सेंटर 1800-180-1551 से पुष्टि करें।"
            )
        if action_code == "DELAY_SOWING":
            return f"{village} ਵਿੱਚ ਬਿਜਾਈ 2-3 ਦਿਨ ਰੋਕੋ ਕਿਉਂਕਿ ਤੇਜ਼ ਮੀਂਹ ਦੀ ਸੰਭਾਵਨਾ ਹੈ। ਅਨਿਸ਼ਚਿਤਤਾ: {uncertainty}."
        return f"{village} ਵਿੱਚ ਬਿਜਾਈ ਲਈ ਮੌਸਮ ਅਨੁਕੂਲ ਹੈ। ਅਨਿਸ਼ਚਿਤਤਾ: {uncertainty}."

    if language == "te-IN":
        if action_code == "WAIT_IRRIGATE":
            return (
                f"ఈ రోజు నీరు పెట్టకండి; {village} లో రేపు {weather.rain_tomorrow_mm:.0f} మి.మీ వర్షం "
                f"({weather.rain_prob_tomorrow_pct}% అవకాశం) ఉంది. అంచనా అనిశ్చితి: {uncertainty}."
            )
        if action_code == "IRRIGATE_NOW":
            return f"{village} లో {crop.display_name} కు తేలికపాటి నీరు పెట్టండి. అంచనా అనిశ్చితి: {uncertainty}."
        if action_code == "CHECK_CROP_HEALTH":
            weather_guard = (
                f"ध्यान दें: {village} में बारिश ({weather.next_48h_rain_mm:.0f} मिमी) या तेज हवा ({weather.wind_kmh:.0f} किमी/घंटा) है, इसलिए अभी कोई छिड़काव या यूरिया न डालें।"
                if (weather.next_48h_rain_mm >= 5.0 or weather.rain_prob_tomorrow_pct >= 55 or weather.wind_kmh >= 15.0)
                else f"{village} में मौसम साफ है (हवा {weather.wind_kmh:.0f} किमी/घंटा, बारिश 0 मिमी), लेकिन बिना लक्षण जाँचे अंधाधुंध दवाई न डालें।"
            )
            return (
                f"{crop.hindi_name} में पीलेपन/सूखने की 3 मुख्य वजह हो सकती हैं: "
                f"(1) खेत में ज्यादा नमी/जलभराव (इसमें पानी व खाद रोकें), "
                f"(2) पत्तियों पर पीला पाउडर लगे तो पीला रतुआ फफूंद (केवल KVK सलाह से फफूंदनाशी), "
                f"(3) नीचे की पत्तियाँ एकसाथ पीली हों तो नाइट्रोजन/जिंक की कमी या जड़ में दीमक। "
                f"{weather_guard} सटीक दवाई की मात्रा के लिए नज़दीकी KVK या किसान कॉल सेंटर 1800-180-1551 से पुष्टि करें।"
            )
        if action_code == "DELAY_SOWING":
            return f"భారీ వర్షం సూచన ఉన్నందున {village} లో విత్తనాలు వేయడం 2-3 రోజులు వాయిదా వేయండి."
        return f"{village} లో విత్తనాలు వేయడానికి వాతావరణం అనుకూలంగా ఉంది. అనిశ్చితి: {uncertainty}."

    if language == "ta-IN":
        if action_code == "WAIT_IRRIGATE":
            return (
                f"இன்று நீர் பாய்ச்சுவதை நிறுத்துங்கள்; {village} கிராமத்தில் நாளை "
                f"{weather.rain_tomorrow_mm:.0f} மிமீ மழை ({weather.rain_prob_tomorrow_pct}% வாய்ப்பு) எதிர்பார்க்கப்படுகிறது."
            )
        if action_code == "IRRIGATE_NOW":
            return f"{village} கிராமத்தில் {crop.display_name} பயிருக்கு லேசாக நீர் பாய்ச்சவும்."
        if action_code == "CHECK_CROP_HEALTH":
            weather_guard = (
                f"ध्यान दें: {village} में बारिश ({weather.next_48h_rain_mm:.0f} मिमी) या तेज हवा ({weather.wind_kmh:.0f} किमी/घंटा) है, इसलिए अभी कोई छिड़काव या यूरिया न डालें।"
                if (weather.next_48h_rain_mm >= 5.0 or weather.rain_prob_tomorrow_pct >= 55 or weather.wind_kmh >= 15.0)
                else f"{village} में मौसम साफ है (हवा {weather.wind_kmh:.0f} किमी/घंटा, बारिश 0 मिमी), लेकिन बिना लक्षण जाँचे अंधाधुंध दवाई न डालें।"
            )
            return (
                f"{crop.hindi_name} में पीलेपन/सूखने की 3 मुख्य वजह हो सकती हैं: "
                f"(1) खेत में ज्यादा नमी/जलभराव (इसमें पानी व खाद रोकें), "
                f"(2) पत्तियों पर पीला पाउडर लगे तो पीला रतुआ फफूंद (केवल KVK सलाह से फफूंदनाशी), "
                f"(3) नीचे की पत्तियाँ एकसाथ पीली हों तो नाइट्रोजन/जिंक की कमी या जड़ में दीमक। "
                f"{weather_guard} सटीक दवाई की मात्रा के लिए नज़दीकी KVK या किसान कॉल सेंटर 1800-180-1551 से पुष्टि करें।"
            )
        if action_code == "DELAY_SOWING":
            return f"கனமழை வாய்ப்பு உள்ளதால் {village} கிராமத்தில் விதைப்பை 2-3 நாட்கள் தள்ளிப் போடவும்."
        return f"{village} கிராமத்தில் விதைக்க வானிலை சாதகமாக உள்ளது."

    # Default English (en-IN)
    return ""


def evaluate_agronomy_rules(
    intent: IntentType,
    crop_key: str,
    crop_stage: str,
    village: str,
    weather: WeatherForecast,
    language: LanguageCode,
) -> AgronomyAdvice:
    """Apply deterministic agronomist-approved crop-stage rules to village forecast."""
    crop = CROPS.get(crop_key, CROPS["wheat"])
    stage_label = STAGE_LABELS.get(crop_stage, "Vegetative Growth")
    en_confirm, loc_confirm = _build_confirmation_prompts(language, crop, stage_label, village)
    uncertainty_note = (
        f"Forecast uncertainty: {weather.forecast_uncertainty}. "
        f"Always verify local sky & topsoil moisture before field operations."
    )

    # 0. Crop Health / Yellowing / Spray & Fertilizer Safety Triage
    if intent == "crop_health":
        spray_unsafe = (
            weather.next_48h_rain_mm >= 5.0
            or weather.rain_prob_tomorrow_pct >= 55
            or weather.wind_kmh >= 15.0
        )
        action_code = "CHECK_CROP_HEALTH"
        headline = (
            "Hold spray/urea — inspect yellowing cause first"
            if spray_unsafe
            else "Inspect leaf & soil before giving medicine or fertilizer"
        )
        weather_line = (
            f"Do NOT spray pesticides or broadcast urea right now in {village}: "
            f"{weather.next_48h_rain_mm:.1f} mm rain or {weather.wind_kmh:.0f} km/h wind can wash away or drift inputs."
            if spray_unsafe
            else f"Weather in {village} is calm for field inspection ({weather.wind_kmh:.0f} km/h wind, {weather.next_48h_rain_mm:.1f} mm rain)."
        )
        spoken_advice = (
            f"Do not apply blind medicine/pesticide to yellowing {crop.display_name} in {village}. "
            f"Check 3 causes first: (1) waterlogging/over-irrigation (stop watering), "
            f"(2) yellow powder rubbing off leaves = Yellow Rust fungus (needs targeted fungicide, not urea), "
            f"(3) uniform lower-leaf yellowing = Nitrogen/Zinc deficiency or root/termite damage. "
            f"{weather_line} Confirm exact chemical dose with your nearest MP KVK or Kisan Call Centre (1800-180-1551). {uncertainty_note}"
        )
        rule_citation = (
            f"ICAR/KVK Crop Health Safeguard ({crop.key.upper()}): Never prescribe chemical pesticide doses by voice alone; "
            f"rule out waterlogging, rust vs nutrient deficiency, and check rain/wind before spraying."
        )
        water_saved = 0
        seed_saved = 0.0
        risk_level = "high"

    # 1. Sowing rules
    elif intent == "sowing" or crop_stage == "sowing":
        if weather.next_48h_rain_mm > crop.sowing_max_rain_mm or weather.rain_prob_tomorrow_pct >= 75 and weather.rain_tomorrow_mm >= 12:
            action_code = "DELAY_SOWING"
            headline = "Delay sowing by 2–3 days"
            spoken_advice = (
                f"Delay sowing {crop.display_name} in {village}; heavy rain "
                f"({weather.next_48h_rain_mm:.0f} mm over 48h, {weather.rain_prob_tomorrow_pct}% tomorrow) "
                f"can wash out or rot seeds. {uncertainty_note}"
            )
            rule_citation = (
                f"ICAR Sowing Rule ({crop.key.upper()}): Delay seeding when 48h rainfall exceeds "
                f"{crop.sowing_max_rain_mm:.0f} mm to prevent crusting and seed washout."
            )
            seed_saved = crop.seed_per_acre_kg
            water_saved = 0
            risk_level = "high"
        elif weather.temp_c > crop.sowing_temp_max_c + 3:
            action_code = "DELAY_SOWING"
            headline = "Wait for cooler evening / temperature drop"
            spoken_advice = (
                f"Wait to sow {crop.display_name} in {village}; {weather.temp_c:.0f}°C exceeds "
                f"safe germination window ({crop.sowing_temp_min_c:.0f}–{crop.sowing_temp_max_c:.0f}°C). "
                f"{uncertainty_note}"
            )
            rule_citation = (
                f"ICAR Thermal Window ({crop.key.upper()}): Germination drops sharply above "
                f"{crop.sowing_temp_max_c:.0f}°C."
            )
            seed_saved = crop.seed_per_acre_kg * 0.5
            water_saved = 0
            risk_level = "medium"
        else:
            action_code = "SOW_NOW"
            headline = "Good window to sow"
            spoken_advice = (
                f"Good conditions to sow {crop.display_name} in {village}. Temperature is "
                f"{weather.temp_c:.0f}°C with light/manageable rain ({weather.next_48h_rain_mm:.1f} mm in 48h). "
                f"Check topsoil moisture at 5 cm depth first. {uncertainty_note}"
            )
            rule_citation = (
                f"ICAR Sowing Rule ({crop.key.upper()}): Optimal window "
                f"{crop.sowing_temp_min_c:.0f}–{crop.sowing_temp_max_c:.0f}°C and 48h rain ≤ {crop.sowing_max_rain_mm:.0f} mm."
            )
            seed_saved = 0.0
            water_saved = 0
            risk_level = "low"

    # 2. Harvest stage irrigation safeguard
    elif crop_stage == "harvest":
        action_code = "WAIT_IRRIGATE"
        headline = "Stop irrigation before harvest"
        spoken_advice = (
            f"Do not irrigate {crop.display_name} at maturity/pre-harvest stage in {village}; "
            f"late watering causes lodging and grain spoilage. {uncertainty_note}"
        )
        rule_citation = (
            f"KVK Pre-Harvest Rule ({crop.key.upper()}): Cease irrigation 10–14 days before harvest."
        )
        water_saved = crop.water_per_acre_liters
        seed_saved = 0.0
        risk_level = "low"

    # 3. Active crop irrigation rules
    else:
        rain_expected = (
            (weather.rain_tomorrow_mm >= crop.rain_skip_mm and weather.rain_prob_tomorrow_pct >= 55)
            or (weather.rain_today_mm >= crop.rain_skip_mm)
            or (weather.next_48h_rain_mm >= crop.rain_skip_mm * 1.5 and weather.rain_prob_tomorrow_pct >= 50)
        )
        if rain_expected:
            action_code = "WAIT_IRRIGATE"
            headline = "Wait to irrigate; rain is expected"
            spoken_advice = (
                f"Wait to irrigate {crop.display_name} ({stage_label}) in {village}; "
                f"{weather.rain_tomorrow_mm:.0f} mm rain ({weather.rain_prob_tomorrow_pct}% chance) is expected tomorrow. "
                f"{uncertainty_note}"
            )
            rule_citation = (
                f"KVK Irrigation Rule ({crop.key.upper()} - {stage_label}): Defer irrigation when "
                f"24–48h rainfall ≥ {crop.rain_skip_mm:.1f} mm at ≥55% probability."
            )
            water_saved = crop.water_per_acre_liters
            seed_saved = 0.0
            risk_level = "low"
        else:
            is_critical = crop_stage in crop.critical_stages or crop_stage in ("flowering", "crown_root", "grain_filling")
            action_code = "IRRIGATE_NOW"
            headline = "Irrigate lightly today" if is_critical else "Light irrigation recommended"
            rain_en = (
                "No rain is expected over the next 48 hours (0 mm)"
                if weather.next_48h_rain_mm < 0.5
                else f"Only {weather.next_48h_rain_mm:.1f} mm rain is expected over 48 hours"
            )
            temp_en = (
                f"today's daytime high is {weather.temp_max_c:.0f}°C (currently {weather.temp_c:.0f}°C)"
                if weather.temp_max_c is not None
                else f"temperature is {weather.temp_c:.0f}°C"
            )
            spoken_advice = (
                f"Give light irrigation to {crop.display_name} ({stage_label}) in {village}. "
                f"{rain_en} and {temp_en}. "
                f"Avoid afternoon evaporation by watering early morning or evening. {uncertainty_note}"
            )
            rule_citation = (
                f"KVK Stage Rule ({crop.key.upper()} - {stage_label}): "
                f"{'Critical moisture-sensitive stage' if is_critical else 'Standard vegetative demand'} "
                f"with <{crop.rain_skip_mm:.1f} mm rain forecast."
            )
            water_saved = int(crop.water_per_acre_liters * 0.15)  # Drip/morning schedule saving
            seed_saved = 0.0
            risk_level = "medium" if is_critical else "low"

    localized = _localize_advice(language, action_code, crop, village, weather, weather.forecast_uncertainty)
    if not localized:
        localized = spoken_advice

    return AgronomyAdvice(
        action_code=action_code,
        headline=headline,
        spoken_advice=spoken_advice,
        localized_advice=localized,
        confirmation_prompt=en_confirm,
        localized_confirmation_prompt=loc_confirm,
        rule_citation=rule_citation,
        uncertainty_note=uncertainty_note,
        estimated_water_saved_liters=water_saved,
        estimated_seed_saved_kg=seed_saved,
        risk_level=risk_level,
    )
