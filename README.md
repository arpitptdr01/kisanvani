# KisanVaani: Voice Sowing & Watering Assistant

A toll-free Basic Phone (IVR) + Local-Language Voice assistant prototype built with **Python (FastAPI)** and **Vanilla JS**, designed for farmers without smartphones or internet access.

## Features

- **3-Step IVR Flow (`CALL` → `ANALYZE` → `ADVISE`)**:
  - **1. Call**: Interactive basic feature-phone simulator (`1800-180-1551`) with DTMF keypad tones, browser microphone voice input (Web Speech API), and 6 Indian language options (`hi-IN`, `en-IN`, `mr-IN`, `pa-IN`, `te-IN`, `ta-IN`).
  - **2. Analyze**: Multilingual/Hinglish dialect parser (with optional **Gemini 4 Hydrogen** structured extraction via `google-genai`) paired with live **Open-Meteo** village weather forecasts (plus offline/demo weather scenarios) and ICAR/KVK crop-stage rules.
  - **3. Advise**: Safety confirmation gate repeating the detected **crop**, **stage**, and **village** (`Press 1` to confirm), agronomist-grounded decision, explicit forecast uncertainty note, and voice synthesis playback.
- **50-Farmer Pilot Evaluation Tracker**: SQLite-backed metrics (`dialect accuracy`, `agronomist agreement`, `water & seed saved`).
- **Basic Phone Telephony Webhooks**: TwiML-compatible `POST /api/ivr/voice` and `POST /api/ivr/gather` endpoints.

## Run Locally

```powershell
cd C:\Users\patid\Downloads\python\KisanVaani
.\.venv\Scripts\uvicorn app.main:app --reload --port 8000
```

Open `http://127.0.0.1:8000` in your browser.

## Run Tests

```powershell
cd C:\Users\patid\Downloads\python\KisanVaani
.\.venv\Scripts\pytest -v
```
