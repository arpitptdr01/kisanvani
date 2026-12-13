"""Madhya Pradesh (MP) districts, cities, tehsils, and dynamic village lookup."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

import httpx


@dataclass(frozen=True)
class MPLocation:
    name: str
    district: str
    state: str
    latitude: float
    longitude: float
    soil_type: str
    kind: str = "District / City"


# All 55 Madhya Pradesh districts + major agricultural tehsils/villages
MP_LOCATIONS: Dict[str, MPLocation] = {
    # Bhopal & Narmadapuram Divisions
    "bhopal": MPLocation("Bhopal", "Bhopal", "Madhya Pradesh", 23.2599, 77.4126, "Medium Black Soil"),
    "berasia": MPLocation("Berasia", "Bhopal", "Madhya Pradesh", 23.6345, 77.4342, "Medium Black Soil", "Town / Village"),
    "sehore": MPLocation("Sehore", "Sehore", "Madhya Pradesh", 23.2032, 77.0844, "Deep Black Cotton (Vertisol)"),
    "ashta": MPLocation("Ashta", "Sehore", "Madhya Pradesh", 23.0216, 76.7219, "Deep Black Soil", "Town / Village"),
    "ichhawar": MPLocation("Ichhawar", "Sehore", "Madhya Pradesh", 23.0185, 77.0188, "Deep Black Soil", "Town / Village"),
    "budhni": MPLocation("Budhni", "Sehore", "Madhya Pradesh", 22.7717, 77.6742, "Alluvial & Black Soil", "Town / Village"),
    "nasrullaganj": MPLocation("Nasrullaganj", "Sehore", "Madhya Pradesh", 22.8453, 77.2747, "Deep Black Soil", "Town / Village"),
    "raisen": MPLocation("Raisen", "Raisen", "Madhya Pradesh", 23.3315, 77.7822, "Deep Black Soil"),
    "obedullaganj": MPLocation("Obedullaganj", "Raisen", "Madhya Pradesh", 23.0258, 77.5608, "Black Loam", "Town / Village"),
    "bareli": MPLocation("Bareli", "Raisen", "Madhya Pradesh", 23.0056, 78.2275, "Deep Black Soil", "Town / Village"),
    "silwani": MPLocation("Silwani", "Raisen", "Madhya Pradesh", 23.3069, 78.4426, "Deep Black Soil", "Town / Village"),
    "begamganj": MPLocation("Begamganj", "Raisen", "Madhya Pradesh", 23.6009, 78.3422, "Medium Black Soil", "Town / Village"),
    "goharganj": MPLocation("Goharganj", "Raisen", "Madhya Pradesh", 23.0402, 77.6749, "Deep Black Soil", "Town / Village"),
    "sanchi": MPLocation("Sanchi", "Raisen", "Madhya Pradesh", 23.4865, 77.7369, "Black Loam", "Town / Village"),
    "udaipura": MPLocation("Udaipura", "Raisen", "Madhya Pradesh", 23.0811, 78.5044, "Narmada Black Soil", "Town / Village"),
    "rehti": MPLocation("Rehti", "Sehore", "Madhya Pradesh", 22.7351, 77.4293, "Deep Black Soil", "Town / Village"),
    "shyampur": MPLocation("Shyampur", "Sehore", "Madhya Pradesh", 23.4092, 77.0819, "Black Soil", "Town / Village"),
    "rajgarh": MPLocation("Rajgarh", "Rajgarh", "Madhya Pradesh", 24.0063, 76.7279, "Medium Black Soil"),
    "biaora": MPLocation("Biaora", "Rajgarh", "Madhya Pradesh", 23.9114, 76.9126, "Medium Black Soil", "Town / Village"),
    "pachore": MPLocation("Pachore", "Rajgarh", "Madhya Pradesh", 23.7097, 76.7363, "Medium Black Soil", "Town / Village"),
    "vidisha": MPLocation("Vidisha", "Vidisha", "Madhya Pradesh", 23.5251, 77.8081, "Deep Black Soil"),
    "ganj basoda": MPLocation("Ganj Basoda", "Vidisha", "Madhya Pradesh", 23.8511, 77.9347, "Deep Black Soil", "Town / Village"),
    "sironj": MPLocation("Sironj", "Vidisha", "Madhya Pradesh", 24.1045, 77.6869, "Medium Black Soil", "Town / Village"),
    "narmadapuram": MPLocation("Narmadapuram", "Narmadapuram", "Madhya Pradesh", 22.7519, 77.7289, "Narmada Valley Deep Black"),
    "hoshangabad": MPLocation("Narmadapuram", "Narmadapuram", "Madhya Pradesh", 22.7519, 77.7289, "Narmada Valley Deep Black"),
    "itarsi": MPLocation("Itarsi", "Narmadapuram", "Madhya Pradesh", 22.6147, 77.7623, "Deep Black Soil", "Town / Village"),
    "pipariya": MPLocation("Pipariya", "Narmadapuram", "Madhya Pradesh", 22.7628, 78.3526, "Deep Black Soil", "Town / Village"),
    "harda": MPLocation("Harda", "Harda", "Madhya Pradesh", 22.3388, 77.0906, "Deep Black Soil"),
    "timarni": MPLocation("Timarni", "Harda", "Madhya Pradesh", 22.3712, 77.2266, "Deep Black Soil", "Town / Village"),
    "betul": MPLocation("Betul", "Betul", "Madhya Pradesh", 21.9008, 77.9001, "Shallow-Medium Black Soil"),
    "multai": MPLocation("Multai", "Betul", "Madhya Pradesh", 21.7731, 78.2571, "Medium Black Soil", "Town / Village"),

    # Indore & Ujjain Divisions (Malwa & Nimar)
    "indore": MPLocation("Indore", "Indore", "Madhya Pradesh", 22.7196, 75.8577, "Medium-Deep Black Soil"),
    "mhow": MPLocation("Mhow", "Indore", "Madhya Pradesh", 22.5524, 75.7565, "Medium Black Soil", "Town / Village"),
    "sanwer": MPLocation("Sanwer", "Indore", "Madhya Pradesh", 22.9718, 75.8266, "Black Soil", "Town / Village"),
    "depalpur": MPLocation("Depalpur", "Indore", "Madhya Pradesh", 22.8529, 75.5419, "Deep Black Soil", "Town / Village"),
    "dhar": MPLocation("Dhar", "Dhar", "Madhya Pradesh", 22.5937, 75.2974, "Medium Black Soil"),
    "badnawar": MPLocation("Badnawar", "Dhar", "Madhya Pradesh", 23.0195, 75.2211, "Deep Black Soil", "Town / Village"),
    "kukshi": MPLocation("Kukshi", "Dhar", "Madhya Pradesh", 22.2013, 74.7569, "Nimar Black Soil", "Town / Village"),
    "jhabua": MPLocation("Jhabua", "Jhabua", "Madhya Pradesh", 22.7676, 74.5910, "Red-Black Mixed Soil"),
    "alirajpur": MPLocation("Alirajpur", "Alirajpur", "Madhya Pradesh", 22.3033, 74.3526, "Light Red-Black Soil"),
    "khargone": MPLocation("Khargone", "Khargone", "Madhya Pradesh", 21.8235, 75.6102, "Nimar Black Cotton Soil"),
    "maheshwar": MPLocation("Maheshwar", "Khargone", "Madhya Pradesh", 22.1768, 75.5882, "Nimar Alluvial-Black", "Town / Village"),
    "kasrawad": MPLocation("Kasrawad", "Khargone", "Madhya Pradesh", 22.1264, 75.6041, "Black Cotton Soil", "Town / Village"),
    "barwani": MPLocation("Barwani", "Barwani", "Madhya Pradesh", 22.0369, 74.9006, "Nimar Medium Black Soil"),
    "sendhwa": MPLocation("Sendhwa", "Barwani", "Madhya Pradesh", 21.6828, 75.0956, "Medium Black Soil", "Town / Village"),
    "khandwa": MPLocation("Khandwa", "Khandwa", "Madhya Pradesh", 21.8314, 76.3498, "Medium Black Cotton Soil"),
    "burhanpur": MPLocation("Burhanpur", "Burhanpur", "Madhya Pradesh", 21.3145, 76.2180, "Tapti Alluvial-Black Soil"),
    "ujjain": MPLocation("Ujjain", "Ujjain", "Madhya Pradesh", 23.1765, 75.7885, "Malwa Deep Black Soil"),
    "nagda": MPLocation("Nagda", "Ujjain", "Madhya Pradesh", 23.4581, 75.4176, "Malwa Black Soil", "Town / Village"),
    "barnagar": MPLocation("Barnagar", "Ujjain", "Madhya Pradesh", 23.0583, 75.3778, "Malwa Black Soil", "Town / Village"),
    "dewas": MPLocation("Dewas", "Dewas", "Madhya Pradesh", 22.9676, 76.0534, "Malwa Deep Black Soil"),
    "bagli": MPLocation("Bagli", "Dewas", "Madhya Pradesh", 22.6487, 76.3514, "Medium Black Soil", "Town / Village"),
    "sonkatch": MPLocation("Sonkatch", "Dewas", "Madhya Pradesh", 22.9710, 76.3474, "Deep Black Soil", "Town / Village"),
    "ratlam": MPLocation("Ratlam", "Ratlam", "Madhya Pradesh", 23.3315, 75.0367, "Malwa Medium Black Soil"),
    "jaora": MPLocation("Jaora", "Ratlam", "Madhya Pradesh", 23.6352, 75.1180, "Malwa Black Soil", "Town / Village"),
    "shajapur": MPLocation("Shajapur", "Shajapur", "Madhya Pradesh", 23.4273, 76.2730, "Malwa Medium Black Soil"),
    "agar malwa": MPLocation("Agar Malwa", "Agar Malwa", "Madhya Pradesh", 23.7117, 76.0150, "Malwa Medium Black Soil"),
    "susner": MPLocation("Susner", "Agar Malwa", "Madhya Pradesh", 23.9539, 76.0968, "Medium Black Soil", "Town / Village"),
    "mandsaur": MPLocation("Mandsaur", "Mandsaur", "Madhya Pradesh", 24.0768, 75.0693, "Malwa Black Loam"),
    "neemuch": MPLocation("Neemuch", "Neemuch", "Madhya Pradesh", 24.4764, 74.8624, "Medium Black Loam"),

    # Gwalior & Chambal Divisions
    "gwalior": MPLocation("Gwalior", "Gwalior", "Madhya Pradesh", 26.2183, 78.1828, "Alluvial Grid Loam"),
    "dabra": MPLocation("Dabra", "Gwalior", "Madhya Pradesh", 25.8998, 78.3292, "Alluvial Loam", "Town / Village"),
    "morena": MPLocation("Morena", "Morena", "Madhya Pradesh", 26.4947, 77.9940, "Chambal Alluvial Soil"),
    "bhind": MPLocation("Bhind", "Bhind", "Madhya Pradesh", 26.5649, 78.7873, "Chambal Alluvial Soil"),
    "sheopur": MPLocation("Sheopur", "Sheopur", "Madhya Pradesh", 25.6694, 76.6974, "Alluvial-Black Mixed Soil"),
    "datia": MPLocation("Datia", "Datia", "Madhya Pradesh", 25.6653, 78.4609, "Bundelkhand Red-Black Soil"),
    "shivpuri": MPLocation("Shivpuri", "Shivpuri", "Madhya Pradesh", 25.4234, 77.6606, "Red-Yellow & Black Mixed"),
    "karera": MPLocation("Karera", "Shivpuri", "Madhya Pradesh", 25.4581, 78.1462, "Red-Black Soil", "Town / Village"),
    "guna": MPLocation("Guna", "Guna", "Madhya Pradesh", 24.6475, 77.3130, "Medium Black Soil"),
    "ashoknagar": MPLocation("Ashoknagar", "Ashoknagar", "Madhya Pradesh", 24.5775, 77.7279, "Medium Black & Red Soil"),

    # Sagar (Bundelkhand) & Rewa / Shahdol Divisions
    "sagar": MPLocation("Sagar", "Sagar", "Madhya Pradesh", 23.8388, 78.7378, "Vindhyan Medium Black Soil"),
    "khurai": MPLocation("Khurai", "Sagar", "Madhya Pradesh", 24.0419, 78.3270, "Deep Black Soil", "Town / Village"),
    "bina": MPLocation("Bina", "Sagar", "Madhya Pradesh", 24.1782, 78.1945, "Black Loam", "Town / Village"),
    "damoh": MPLocation("Damoh", "Damoh", "Madhya Pradesh", 23.8323, 79.4422, "Medium Black & Red Soil"),
    "panna": MPLocation("Panna", "Panna", "Madhya Pradesh", 24.7215, 80.1883, "Red-Yellow Bundelkhand Soil"),
    "chhatarpur": MPLocation("Chhatarpur", "Chhatarpur", "Madhya Pradesh", 24.9164, 79.5812, "Red-Yellow Bundelkhand Soil"),
    "tikamgarh": MPLocation("Tikamgarh", "Tikamgarh", "Madhya Pradesh", 24.7440, 78.8313, "Red-Yellow Bundelkhand Soil"),
    "niwari": MPLocation("Niwari", "Niwari", "Madhya Pradesh", 25.3679, 78.8020, "Red-Yellow Bundelkhand Soil"),
    "rewa": MPLocation("Rewa", "Rewa", "Madhya Pradesh", 24.5362, 81.3037, "Kymore Mixed Red-Black Soil"),
    "mauganj": MPLocation("Mauganj", "Mauganj", "Madhya Pradesh", 24.6776, 81.8749, "Mixed Red-Yellow Soil"),
    "satna": MPLocation("Satna", "Satna", "Madhya Pradesh", 24.6005, 80.8322, "Mixed Red-Black Soil"),
    "maihar": MPLocation("Maihar", "Maihar", "Madhya Pradesh", 24.2623, 80.7574, "Mixed Red-Black Soil"),
    "sidhi": MPLocation("Sidhi", "Sidhi", "Madhya Pradesh", 24.4071, 81.8794, "Red-Yellow Soil"),
    "singrauli": MPLocation("Singrauli", "Singrauli", "Madhya Pradesh", 24.1992, 82.6645, "Red-Yellow Soil"),
    "shahdol": MPLocation("Shahdol", "Shahdol", "Madhya Pradesh", 23.2974, 81.3614, "Red-Yellow Forest Loam"),
    "anuppur": MPLocation("Anuppur", "Anuppur", "Madhya Pradesh", 23.1066, 81.6901, "Red-Yellow Loam"),
    "umaria": MPLocation("Umaria", "Umaria", "Madhya Pradesh", 23.5268, 80.8371, "Red-Yellow Loam"),

    # Jabalpur (Mahakoshal) Division
    "jabalpur": MPLocation("Jabalpur", "Jabalpur", "Madhya Pradesh", 23.1815, 79.9864, "Kymore Deep Black & Loam"),
    "sihora": MPLocation("Sihora", "Jabalpur", "Madhya Pradesh", 23.4851, 80.1100, "Deep Black Soil", "Town / Village"),
    "patan": MPLocation("Patan", "Jabalpur", "Madhya Pradesh", 23.2879, 79.6873, "Deep Black Soil", "Town / Village"),
    "katni": MPLocation("Katni", "Katni", "Madhya Pradesh", 23.8343, 80.3894, "Mixed Red-Black Soil"),
    "narsinghpur": MPLocation("Narsinghpur", "Narsinghpur", "Madhya Pradesh", 22.9467, 79.1935, "Narmada Deep Black Soil"),
    "gadarwara": MPLocation("Gadarwara", "Narsinghpur", "Madhya Pradesh", 22.9219, 78.7867, "Deep Black Soil", "Town / Village"),
    "chhindwara": MPLocation("Chhindwara", "Chhindwara", "Madhya Pradesh", 22.0574, 78.9382, "Satpura Medium Black Soil"),
    "pandhurna": MPLocation("Pandhurna", "Pandhurna", "Madhya Pradesh", 21.5944, 78.5239, "Medium Black Cotton Soil"),
    "seoni": MPLocation("Seoni", "Seoni", "Madhya Pradesh", 22.0869, 79.5435, "Shallow-Medium Black Soil"),
    "mandla": MPLocation("Mandla", "Mandla", "Madhya Pradesh", 22.5988, 80.3714, "Red-Yellow & Black Soil"),
    "dindori": MPLocation("Dindori", "Dindori", "Madhya Pradesh", 22.9419, 81.0772, "Red-Yellow Soil"),
    "balaghat": MPLocation("Balaghat", "Balaghat", "Madhya Pradesh", 21.8129, 80.1838, "Paddy Red-Yellow Loam"),
    "waraseoni": MPLocation("Waraseoni", "Balaghat", "Madhya Pradesh", 21.7580, 80.0448, "Paddy Alluvial-Loam", "Town / Village"),
}


def get_mp_location(name: str) -> MPLocation:
    """Resolve a known Madhya Pradesh location or return Sehore as safe default."""
    key = name.strip().lower()
    if key in MP_LOCATIONS:
        return MP_LOCATIONS[key]
    for loc_key, info in MP_LOCATIONS.items():
        if loc_key in key or key in loc_key:
            return info
    return MP_LOCATIONS["sehore"]


def list_local_mp_locations() -> List[dict]:
    """Return deduplicated local Madhya Pradesh cities, districts, and towns."""
    seen: set[str] = set()
    items: list[dict] = []
    for loc in MP_LOCATIONS.values():
        if loc.name in seen:
            continue
        seen.add(loc.name)
        items.append(
            {
                "name": loc.name,
                "district": loc.district,
                "state": loc.state,
                "latitude": loc.latitude,
                "longitude": loc.longitude,
                "soil_type": loc.soil_type,
                "kind": loc.kind,
            }
        )
    return sorted(items, key=lambda x: x["name"])


async def _fetch_openmeteo_mp(query: str, count: int = 25) -> list[dict]:
    """Query Open-Meteo Geocoding API and retain only Madhya Pradesh results."""
    url = "https://geocoding-api.open-meteo.com/v1/search"
    async with httpx.AsyncClient(timeout=4.5) as client:
        resp = await client.get(
            url,
            params={
                "name": query,
                "count": count,
                "language": "en",
                "format": "json",
                "countryCode": "IN",
            },
        )
        resp.raise_for_status()
        results = resp.json().get("results") or []
        return [
            r
            for r in results
            if r.get("country_code") == "IN"
            and "madhya pradesh" in str(r.get("admin1") or "").lower()
        ]


async def resolve_mp_location(name: str) -> MPLocation:
    """Resolve any MP city, town, or village via local catalog + Open-Meteo MP geocoding."""
    cleaned = name.strip()
    key = cleaned.lower()
    if key in MP_LOCATIONS:
        return MP_LOCATIONS[key]

    try:
        mp_hits = await _fetch_openmeteo_mp(cleaned, count=25)
        if mp_hits:
            top = mp_hits[0]
            return MPLocation(
                name=top.get("name", cleaned.title()),
                district=top.get("admin2") or top.get("name", cleaned.title()),
                state="Madhya Pradesh",
                latitude=float(top["latitude"]),
                longitude=float(top["longitude"]),
                soil_type="Madhya Pradesh Regional Soil",
                kind="Village / Town",
            )
    except Exception:
        pass

    for loc_key, info in MP_LOCATIONS.items():
        if loc_key in key or key in loc_key:
            return info

    # Preserve custom MP village name with central MP reference coordinates when offline
    if cleaned:
        sehore = MP_LOCATIONS["sehore"]
        return MPLocation(
            name=cleaned.title(),
            district="Madhya Pradesh (Central Grid)",
            state="Madhya Pradesh",
            latitude=sehore.latitude,
            longitude=sehore.longitude,
            soil_type="Madhya Pradesh Regional Soil",
            kind="Village / Town",
        )
    return MP_LOCATIONS["sehore"]


async def search_mp_locations(query: str, limit: int = 20) -> List[dict]:
    """Search local MP districts/towns plus live Open-Meteo MP villages."""
    q = query.strip()
    local_all = list_local_mp_locations()
    if not q:
        return local_all[:limit]

    q_lower = q.lower()
    local_matches = [
        item
        for item in local_all
        if q_lower in item["name"].lower() or q_lower in item["district"].lower()
    ]
    seen_keys = {(item["name"].lower(), item["district"].lower()) for item in local_matches}

    if len(q) >= 2:
        try:
            mp_hits = await _fetch_openmeteo_mp(q, count=15)
            for hit in mp_hits:
                h_name = str(hit.get("name") or "").strip()
                h_dist = str(hit.get("admin2") or h_name).strip()
                key = (h_name.lower(), h_dist.lower())
                if not h_name or key in seen_keys:
                    continue
                seen_keys.add(key)
                local_matches.append(
                    {
                        "name": h_name,
                        "district": h_dist,
                        "state": "Madhya Pradesh",
                        "latitude": float(hit["latitude"]),
                        "longitude": float(hit["longitude"]),
                        "soil_type": "Madhya Pradesh Regional Soil",
                        "kind": "Village / Town",
                    }
                )
        except Exception:
            pass

    return local_matches[:limit]
