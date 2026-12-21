"""Synthetic Open-Meteo-compatible simulation scenarios for SurakshaSetu.

Feeds realistic synthetic telemetry through the exact same deterministic risk
engine and agent loop without touching live SQLite cache or live alerts.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

from app.open_meteo import SourceFetchResult


@dataclass(frozen=True)
class SimulationScenario:
    id: str
    label: str
    location_name: str
    lat: float
    lon: float
    description: str


SIMULATION_SCENARIOS: dict[str, SimulationScenario] = {
    "delhi_heatwave": SimulationScenario(
        id="delhi_heatwave",
        label="Delhi Heatwave",
        location_name="Delhi (Delhi-NCR)",
        lat=28.6139,
        lon=77.2090,
        description="Severe heatwave: 46.2°C air temp, 49.5°C apparent temp.",
    ),
    "delhi_smog": SimulationScenario(
        id="delhi_smog",
        label="Delhi Severe Smog",
        location_name="Delhi (Delhi-NCR)",
        lat=28.6139,
        lon=77.2090,
        description="CPCB Severe AQI: 24h PM2.5 285 µg/m³, PM10 460 µg/m³.",
    ),
    "north_mh_drought": SimulationScenario(
        id="north_mh_drought",
        label="North Maharashtra Drought",
        location_name="Dhule (North Maharashtra)",
        lat=20.9042,
        lon=74.7749,
        description="Severe water deficit: 30d rain 4 mm vs ET0 175 mm (-171 mm), soil moisture 0.095 m³/m³.",
    ),
    "flash_flood": SimulationScenario(
        id="flash_flood",
        label="Flash Flood (Virar)",
        location_name="Virar (Palghar / MMR)",
        lat=19.4559,
        lon=72.8114,
        description="Severe flash flood: 142 mm 24h rain, 58 mm/h peak, river discharge 680 m³/s (4.86× median).",
    ),
}


def list_simulation_scenarios() -> list[dict[str, Any]]:
    return [
        {
            "id": s.id,
            "label": s.label,
            "location_name": s.location_name,
            "lat": s.lat,
            "lon": s.lon,
            "description": s.description,
        }
        for s in SIMULATION_SCENARIOS.values()
    ]


def build_simulated_sources(scenario_id: str) -> tuple[SimulationScenario, dict[str, SourceFetchResult]]:
    """Generate Open-Meteo-shaped payloads for the requested simulation scenario."""
    if scenario_id not in SIMULATION_SCENARIOS:
        raise ValueError(f"Unknown simulation scenario: {scenario_id}")

    sc = SIMULATION_SCENARIOS[scenario_id]
    ist = timezone(timedelta(hours=5, minutes=30))
    now_ist = datetime.now(ist).replace(minute=0, second=0, microsecond=0)
    now_utc_iso = datetime.now(timezone.utc).isoformat()
    curr_time_str = now_ist.strftime("%Y-%m-%dT%H:%M")

    # 30 past days + today + 2 future days = 33 daily slots
    daily_dates = [(now_ist.date() + timedelta(days=offset)).isoformat() for offset in range(-30, 3)]
    # 72 hourly slots: 47 past hours + current hour + 24 future hours
    hourly_times = [
        (now_ist + timedelta(hours=offset)).strftime("%Y-%m-%dT%H:%M")
        for offset in range(-47, 25)
    ]

    # Baseline calm values
    curr_temp = 31.0
    curr_app = 33.0
    curr_rain = 0.0
    curr_wind = 11.0
    daily_tmax = [32.0] * 33
    daily_amax = [34.0] * 33
    daily_rain = [2.5] * 33
    daily_et0 = [3.2] * 33
    hourly_temp = [30.0] * 72
    hourly_app = [32.0] * 72
    hourly_rain = [0.0] * 72
    hourly_soil = [0.27] * 72

    curr_pm25 = 38.0
    curr_pm10 = 68.0
    hourly_pm25 = [38.0] * 72
    hourly_pm10 = [68.0] * 72

    river_discharge = [42.0] * 33

    if scenario_id == "delhi_heatwave":
        curr_temp = 45.4
        curr_app = 48.6
        curr_wind = 16.0
        daily_tmax = [42.5] * 29 + [44.8, 46.2, 46.5, 45.9]
        daily_amax = [45.0] * 29 + [47.5, 49.5, 49.8, 48.9]
        daily_rain = [0.0] * 33
        daily_et0 = [6.2] * 33
        hourly_temp = [41.5] * 47 + [45.4] + [46.2 if i < 6 else 40.5 for i in range(24)]
        hourly_app = [44.0] * 47 + [48.6] + [49.5 if i < 6 else 43.0 for i in range(24)]
        hourly_soil = [0.17] * 72
        curr_pm25 = 52.0
        curr_pm10 = 92.0
        hourly_pm25 = [52.0] * 72
        hourly_pm10 = [92.0] * 72

    elif scenario_id == "delhi_smog":
        curr_temp = 17.5
        curr_app = 16.8
        curr_wind = 3.2
        daily_tmax = [19.0] * 33
        daily_amax = [18.5] * 33
        daily_rain = [0.0] * 33
        daily_et0 = [1.8] * 33
        hourly_temp = [17.5] * 72
        hourly_app = [16.8] * 72
        hourly_soil = [0.26] * 72
        curr_pm25 = 298.0
        curr_pm10 = 472.0
        hourly_pm25 = [285.0] * 72
        hourly_pm10 = [460.0] * 72

    elif scenario_id == "north_mh_drought":
        curr_temp = 37.2
        curr_app = 38.0
        curr_wind = 14.0
        daily_tmax = [37.0] * 33
        daily_amax = [38.0] * 33
        daily_rain = [0.0] * 29 + [4.0, 0.0, 0.0, 0.0]
        daily_et0 = [5.83] * 33  # 30 * 5.83 = ~175 mm
        hourly_temp = [37.2] * 72
        hourly_app = [38.0] * 72
        hourly_soil = [0.095] * 72
        river_discharge = [6.5] * 33

    elif scenario_id == "flash_flood":
        curr_temp = 26.8
        curr_app = 30.2
        curr_rain = 42.0
        curr_wind = 34.0
        daily_tmax = [28.0] * 33
        daily_amax = [31.0] * 33
        daily_rain = [4.0] * 29 + [52.0, 142.0, 58.0, 35.0]
        daily_et0 = [2.4] * 33
        hourly_temp = [26.8] * 72
        hourly_app = [30.2] * 72
        hourly_rain = [2.0] * 24 + [5.9] * 23 + [42.0, 58.0, 22.0] + [1.5] * 22
        hourly_soil = [0.44] * 72
        river_discharge = [140.0] * 30 + [480.0, 680.0, 510.0]

    forecast_payload = {
        "latitude": sc.lat,
        "longitude": sc.lon,
        "timezone": "Asia/Kolkata",
        "current": {
            "time": curr_time_str,
            "temperature_2m": curr_temp,
            "apparent_temperature": curr_app,
            "rain": curr_rain,
            "wind_speed_10m": curr_wind,
        },
        "hourly": {
            "time": hourly_times,
            "temperature_2m": hourly_temp,
            "apparent_temperature": hourly_app,
            "rain": hourly_rain,
            "wind_speed_10m": [curr_wind] * 72,
            "soil_moisture_0_to_7cm": hourly_soil,
            "et0_fao_evapotranspiration": [daily_et0[0] / 24.0] * 72,
        },
        "daily": {
            "time": daily_dates,
            "temperature_2m_max": daily_tmax,
            "apparent_temperature_max": daily_amax,
            "rain_sum": daily_rain,
            "wind_speed_10m_max": [curr_wind] * 33,
            "et0_fao_evapotranspiration": daily_et0,
        },
    }

    aq_payload = {
        "latitude": sc.lat,
        "longitude": sc.lon,
        "timezone": "Asia/Kolkata",
        "current": {
            "time": curr_time_str,
            "pm2_5": curr_pm25,
            "pm10": curr_pm10,
        },
        "hourly": {
            "time": hourly_times,
            "pm2_5": hourly_pm25,
            "pm10": hourly_pm10,
        },
    }

    flood_payload = {
        "latitude": sc.lat,
        "longitude": sc.lon,
        "daily": {
            "time": daily_dates,
            "river_discharge": river_discharge,
        },
    }

    return sc, {
        "forecast": SourceFetchResult(
            source="forecast",
            source_label=f"SIMULATED DATA ({sc.label}) — Synthetic Forecast",
            available=True,
            stale=False,
            fetched_at=now_utc_iso,
            payload=forecast_payload,
        ),
        "air_quality": SourceFetchResult(
            source="air_quality",
            source_label=f"SIMULATED DATA ({sc.label}) — Synthetic Air Quality",
            available=True,
            stale=False,
            fetched_at=now_utc_iso,
            payload=aq_payload,
        ),
        "flood": SourceFetchResult(
            source="flood",
            source_label=f"SIMULATED DATA ({sc.label}) — Synthetic Flood",
            available=True,
            stale=False,
            fetched_at=now_utc_iso,
            payload=flood_payload,
        ),
    }
