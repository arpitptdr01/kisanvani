"""Village-level weather forecast fetcher (Open-Meteo live API + offline scenarios)."""

from __future__ import annotations

import httpx

from app.models import WeatherForecast, WeatherScenario
from app.mp_locations import resolve_mp_location


_SCENARIO_PRESETS: dict[str, dict] = {
    "rain_tomorrow": {
        "temp_c": 26.5,
        "humidity_pct": 78,
        "wind_kmh": 14.0,
        "rain_today_mm": 1.2,
        "rain_tomorrow_mm": 14.5,
        "rain_prob_tomorrow_pct": 80,
        "next_48h_rain_mm": 18.0,
        "forecast_uncertainty": "±20% rainfall volume (convective cloud cover)",
        "condition_label": "Rain expected tomorrow",
    },
    "dry_spell": {
        "temp_c": 34.0,
        "humidity_pct": 36,
        "wind_kmh": 11.5,
        "rain_today_mm": 0.0,
        "rain_tomorrow_mm": 0.2,
        "rain_prob_tomorrow_pct": 10,
        "next_48h_rain_mm": 0.4,
        "forecast_uncertainty": "±10% (stable clear-sky ridge)",
        "condition_label": "Dry & warm, low rain probability",
    },
    "heavy_rain": {
        "temp_c": 24.0,
        "humidity_pct": 89,
        "wind_kmh": 24.0,
        "rain_today_mm": 12.0,
        "rain_tomorrow_mm": 34.0,
        "rain_prob_tomorrow_pct": 90,
        "next_48h_rain_mm": 46.0,
        "forecast_uncertainty": "±25% (monsoon depression band)",
        "condition_label": "Heavy rain alert (48h)",
    },
    "optimal_sowing": {
        "temp_c": 23.5,
        "humidity_pct": 62,
        "wind_kmh": 8.0,
        "rain_today_mm": 3.0,
        "rain_tomorrow_mm": 4.0,
        "rain_prob_tomorrow_pct": 40,
        "next_48h_rain_mm": 7.0,
        "forecast_uncertainty": "±15% (mild post-shower moisture)",
        "condition_label": "Mild temperature, moist soil window",
    },
}


_WMO_LABELS: dict[int, str] = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Foggy",
    48: "Rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    61: "Light rain",
    63: "Moderate rain",
    65: "Heavy rain",
    80: "Light showers",
    81: "Moderate showers",
    82: "Heavy showers",
    95: "Thunderstorm",
}


def _compute_uncertainty(prob_pct: int, rain_mm: float) -> str:
    """Estimate plain-language forecast uncertainty band."""
    if prob_pct >= 75:
        return "±20% rainfall timing/intensity"
    if 35 <= prob_pct < 75 or rain_mm > 2.0:
        return "±30% (scattered local showers possible)"
    return "±12% (high forecast stability)"


async def get_village_weather(
    village_name: str,
    scenario: WeatherScenario = "auto",
) -> WeatherForecast:
    """Return village-level forecast from preset scenario or live Open-Meteo API."""
    village_info = await resolve_mp_location(village_name)

    if scenario != "auto" and scenario in _SCENARIO_PRESETS:
        preset = _SCENARIO_PRESETS[scenario]
        return WeatherForecast(
            village=village_info.name,
            district=village_info.district,
            state=village_info.state,
            latitude=village_info.latitude,
            longitude=village_info.longitude,
            source=f"scenario:{scenario}",
            **preset,
        )

    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": village_info.latitude,
        "longitude": village_info.longitude,
        "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,precipitation,weather_code",
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max",
        "forecast_days": 3,
        "timezone": "Asia/Kolkata",
    }

    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()

        current = data.get("current", {})
        daily = data.get("daily", {})
        precip_list = daily.get("precipitation_sum") or [0.0, 0.0, 0.0]
        prob_list = daily.get("precipitation_probability_max") or [0, 0, 0]
        tmax_list = daily.get("temperature_2m_max") or []
        tmin_list = daily.get("temperature_2m_min") or []

        rain_today = float(precip_list[0] or 0.0)
        rain_tomorrow = float(precip_list[1] if len(precip_list) > 1 and precip_list[1] is not None else 0.0)
        prob_tomorrow = int(prob_list[1] if len(prob_list) > 1 and prob_list[1] is not None else 0)
        next_48h = round(rain_today + rain_tomorrow, 1)
        temp_c = float(current.get("temperature_2m", 24.0))
        temp_max = float(tmax_list[0]) if tmax_list and tmax_list[0] is not None else None
        temp_min = float(tmin_list[0]) if tmin_list and tmin_list[0] is not None else None
        humidity = int(current.get("relative_humidity_2m", 50))
        wind_kmh = float(current.get("wind_speed_10m", 10.0))
        wmo_code = int(current.get("weather_code", 0) or 0)
        base_cond = _WMO_LABELS.get(wmo_code, "Clear / partly cloudy")

        if rain_tomorrow >= 15.0:
            label = f"{base_cond} • Heavy rain tomorrow"
        elif rain_tomorrow >= 4.0 or prob_tomorrow >= 55:
            label = f"{base_cond} • Rain likely in 24–48h"
        else:
            label = f"{base_cond} • No rain tomorrow"

        return WeatherForecast(
            village=village_info.name,
            district=village_info.district,
            state=village_info.state,
            latitude=village_info.latitude,
            longitude=village_info.longitude,
            source="open-meteo-live",
            temp_c=round(temp_c, 1),
            temp_min_c=round(temp_min, 1) if temp_min is not None else None,
            temp_max_c=round(temp_max, 1) if temp_max is not None else None,
            humidity_pct=humidity,
            wind_kmh=round(wind_kmh, 1),
            rain_today_mm=round(rain_today, 1),
            rain_tomorrow_mm=round(rain_tomorrow, 1),
            rain_prob_tomorrow_pct=prob_tomorrow,
            next_48h_rain_mm=next_48h,
            forecast_uncertainty=_compute_uncertainty(prob_tomorrow, rain_tomorrow),
            condition_label=label,
        )
    except Exception:
        # Neutral dry fallback when offline (never invent 14.5mm rain)
        return WeatherForecast(
            village=village_info.name,
            district=village_info.district,
            state=village_info.state,
            latitude=village_info.latitude,
            longitude=village_info.longitude,
            source="offline-fallback",
            temp_c=24.0,
            temp_min_c=14.0,
            temp_max_c=27.0,
            humidity_pct=48,
            wind_kmh=9.0,
            rain_today_mm=0.0,
            rain_tomorrow_mm=0.0,
            rain_prob_tomorrow_pct=0,
            next_48h_rain_mm=0.0,
            forecast_uncertainty="Live Open-Meteo unreachable — verify local sky conditions",
            condition_label="Live weather offline (0 mm assumed)",
        )
