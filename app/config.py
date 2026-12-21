"""Centralized configuration and prototype risk thresholds for SurakshaSetu.

IMPORTANT: All hazard thresholds in this file are PROTOTYPE THRESHOLDS designed
for hackathon demonstration and hyperlocal decision-support prototyping. They are
informed by public Indian benchmarks (CPCB NAQI 24h breakpoints, IMD heat/rain
bands, FAO-style water deficit indicators) but MUST NOT be treated as official
statutory disaster alerts without local authority calibration and human sign-off.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()

PROTOTYPE_THRESHOLDS_NOTICE = (
    "Prototype thresholds only — simplified IMD/CPCB-inspired bands for "
    "decision-support prototyping; human coordinator review required before "
    "issuing community-wide advisories."
)

DB_PATH = os.getenv("SURAKSHASETU_DB_PATH", "surakshasetu.db")
HTTP_TIMEOUT_SECONDS = float(os.getenv("OPEN_METEO_TIMEOUT_SECONDS", "10.0"))

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash").strip() or "gemini-3.8-flash"
GEMINI_FALLBACK_MODEL = (
    os.getenv("GEMINI_FALLBACK_MODEL", "gemini-3.5-flash-lite").strip()
    or "gemini-3.5-flash-lite"
)
COORDINATOR_PIN = os.getenv("COORDINATOR_PIN", "").strip()

OPEN_METEO_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
OPEN_METEO_AIR_QUALITY_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
OPEN_METEO_FLOOD_URL = "https://flood-api.open-meteo.com/v1/flood"


@dataclass(frozen=True)
class PresetLocation:
    id: str
    name: str
    region: str
    lat: float
    lon: float
    primary_hazards: tuple[str, ...]


PRESET_LOCATIONS: tuple[PresetLocation, ...] = (
    PresetLocation(
        id="delhi",
        name="Delhi",
        region="Delhi-NCR",
        lat=28.6139,
        lon=77.2090,
        primary_hazards=("heat", "air_quality", "flood"),
    ),
    PresetLocation(
        id="gurugram",
        name="Gurugram",
        region="Delhi-NCR",
        lat=28.4595,
        lon=77.0266,
        primary_hazards=("heat", "air_quality", "flood"),
    ),
    PresetLocation(
        id="noida",
        name="Noida",
        region="Delhi-NCR",
        lat=28.5355,
        lon=77.3910,
        primary_hazards=("heat", "air_quality", "flood"),
    ),
    PresetLocation(
        id="nashik",
        name="Nashik",
        region="North Maharashtra",
        lat=19.9975,
        lon=73.7898,
        primary_hazards=("drought", "flood", "heat"),
    ),
    PresetLocation(
        id="dhule",
        name="Dhule",
        region="North Maharashtra",
        lat=20.9042,
        lon=74.7749,
        primary_hazards=("drought", "heat"),
    ),
    PresetLocation(
        id="jalgaon",
        name="Jalgaon",
        region="North Maharashtra",
        lat=21.0077,
        lon=75.5626,
        primary_hazards=("heat", "drought"),
    ),
    PresetLocation(
        id="nandurbar",
        name="Nandurbar",
        region="North Maharashtra",
        lat=21.3702,
        lon=74.2409,
        primary_hazards=("drought", "heat", "flood"),
    ),
    PresetLocation(
        id="virar",
        name="Virar",
        region="Palghar / MMR",
        lat=19.4559,
        lon=72.8114,
        primary_hazards=("flood", "heat", "air_quality"),
    ),
)


# ---------------------------------------------------------------------------
# PROTOTYPE THRESHOLDS (All thresholds kept in one config file)
# ---------------------------------------------------------------------------

# 1. Heat Risk — Simplified IMD-style prototype thresholds (°C)
HEAT_THRESHOLDS = {
    "prototype_label": "Prototype IMD-style heat thresholds (°C)",
    "watch": {
        "temp_max_c": 38.0,
        "apparent_temp_max_c": 40.0,
    },
    "warning": {
        "temp_max_c": 40.0,  # IMD plains heatwave baseline
        "apparent_temp_max_c": 44.0,
    },
    "severe": {
        "temp_max_c": 45.0,  # IMD severe heatwave baseline
        "apparent_temp_max_c": 48.0,
    },
}

# 2. Air Quality Risk — Indian CPCB 24-hour average breakpoints (µg/m³)
# Tuple format: (upper_bound_inclusive, aqi_low, aqi_high, cpcb_category, risk_level)
CPCB_PM25_BREAKPOINTS = (
    (30.0, 0, 50, "Good", "Normal"),
    (60.0, 51, 100, "Satisfactory", "Normal"),
    (90.0, 101, 200, "Moderately Polluted", "Watch"),
    (120.0, 201, 300, "Poor", "Warning"),
    (250.0, 301, 400, "Very Poor", "Warning"),
    (float("inf"), 401, 500, "Severe", "Severe"),
)

CPCB_PM10_BREAKPOINTS = (
    (50.0, 0, 50, "Good", "Normal"),
    (100.0, 51, 100, "Satisfactory", "Normal"),
    (250.0, 101, 200, "Moderately Polluted", "Watch"),
    (350.0, 201, 300, "Poor", "Warning"),
    (430.0, 301, 400, "Very Poor", "Warning"),
    (float("inf"), 401, 500, "Severe", "Severe"),
)

# 3. Flood Risk — Prototype rainfall (IMD-inspired mm bands) + GloFAS discharge
FLOOD_THRESHOLDS = {
    "prototype_label": "Prototype flood thresholds (24h/72h rain mm & GloFAS river discharge m³/s)",
    "watch": {
        "rain_24h_mm": 30.0,
        "rain_forecast_72h_mm": 60.0,
        "rain_hourly_peak_mm": 15.0,
        "discharge_ratio_vs_30d_median": 1.4,
        "discharge_min_m3s_for_ratio": 50.0,
    },
    "warning": {
        "rain_24h_mm": 64.5,  # IMD Heavy Rain lower bound
        "rain_forecast_72h_mm": 115.0,
        "rain_hourly_peak_mm": 30.0,
        "discharge_ratio_vs_30d_median": 1.8,
        "discharge_min_m3s_for_ratio": 150.0,
        "discharge_absolute_m3s": 500.0,
    },
    "severe": {
        "rain_24h_mm": 115.6,  # IMD Very Heavy Rain lower bound
        "rain_forecast_72h_mm": 204.5,
        "rain_hourly_peak_mm": 50.0,
        "discharge_ratio_vs_30d_median": 2.5,
        "discharge_min_m3s_for_ratio": 300.0,
        "discharge_absolute_m3s": 1200.0,
    },
}

# 4. Drought / Water Stress — Prototype 30-day water deficit (rain - ET0) & soil moisture
DROUGHT_THRESHOLDS = {
    "prototype_label": "Prototype drought/water-stress thresholds (30d rain - ET0 mm & top-layer soil moisture m³/m³)",
    "watch": {
        "water_balance_30d_mm": -50.0,
        "soil_moisture_m3_m3": 0.22,
        "dry_days_30d": 20,
    },
    "warning": {
        "water_balance_30d_mm": -85.0,
        "soil_moisture_m3_m3": 0.16,
        "water_balance_solo_mm": -110.0,
    },
    "severe": {
        "water_balance_30d_mm": -120.0,
        "soil_moisture_m3_m3": 0.11,
        "water_balance_solo_mm": -150.0,
    },
}
