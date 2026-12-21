"""Open-Meteo live data client with SQLite last-good-response caching."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any

import httpx

from app.config import (
    HTTP_TIMEOUT_SECONDS,
    OPEN_METEO_AIR_QUALITY_URL,
    OPEN_METEO_FLOOD_URL,
    OPEN_METEO_FORECAST_URL,
)
from app.db import get_cached_response, save_cached_response


@dataclass(frozen=True)
class SourceFetchResult:
    source: str
    source_label: str
    available: bool
    stale: bool
    fetched_at: str | None
    payload: dict[str, Any] | None
    error: str | None = None

    def meta(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "label": self.source_label,
            "available": self.available,
            "stale": self.stale,
            "fetched_at": self.fetched_at,
            "error": self.error,
        }


def make_cache_key(lat: float, lon: float) -> str:
    return f"{round(lat, 3):.3f},{round(lon, 3):.3f}"


async def _fetch_with_cache(
    client: httpx.AsyncClient,
    cache_key: str,
    source: str,
    source_label: str,
    url: str,
    params: dict[str, Any],
    lat: float,
    lon: float,
    required_key: str,
) -> SourceFetchResult:
    try:
        response = await client.get(url, params=params)
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, dict) or required_key not in payload:
            raise ValueError(f"Unexpected payload structure from {source_label}: missing '{required_key}'")
        fetched_at = save_cached_response(
            cache_key=cache_key,
            source=source,
            lat=lat,
            lon=lon,
            payload=payload,
        )
        return SourceFetchResult(
            source=source,
            source_label=source_label,
            available=True,
            stale=False,
            fetched_at=fetched_at,
            payload=payload,
            error=None,
        )
    except Exception as exc:
        cached = get_cached_response(cache_key=cache_key, source=source)
        if cached is not None:
            return SourceFetchResult(
                source=source,
                source_label=source_label,
                available=True,
                stale=True,
                fetched_at=cached.fetched_at,
                payload=cached.payload,
                error=f"Live fetch failed ({exc}); serving cached response",
            )
        return SourceFetchResult(
            source=source,
            source_label=source_label,
            available=False,
            stale=False,
            fetched_at=None,
            payload=None,
            error=f"Live fetch failed ({exc}) and no cached snapshot exists",
        )


async def fetch_all_sources(lat: float, lon: float) -> dict[str, SourceFetchResult]:
    """Fetch Forecast, Air Quality, and Flood data concurrently with SQLite fallback."""
    cache_key = make_cache_key(lat, lon)

    forecast_params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,apparent_temperature,rain,wind_speed_10m",
        "hourly": (
            "temperature_2m,apparent_temperature,rain,wind_speed_10m,"
            "soil_moisture_0_to_7cm,et0_fao_evapotranspiration"
        ),
        "daily": (
            "temperature_2m_max,apparent_temperature_max,rain_sum,"
            "wind_speed_10m_max,et0_fao_evapotranspiration"
        ),
        "past_days": 30,
        "forecast_days": 3,
        "timezone": "auto",
    }

    air_quality_params = {
        "latitude": lat,
        "longitude": lon,
        "current": "pm2_5,pm10",
        "hourly": "pm2_5,pm10",
        "past_days": 2,
        "forecast_days": 1,
        "timezone": "auto",
    }

    flood_params = {
        "latitude": lat,
        "longitude": lon,
        "daily": "river_discharge",
        "past_days": 30,
        "forecast_days": 3,
    }

    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT_SECONDS) as client:
        forecast_res, aq_res, flood_res = await asyncio.gather(
            _fetch_with_cache(
                client=client,
                cache_key=cache_key,
                source="forecast",
                source_label="Open-Meteo Forecast API",
                url=OPEN_METEO_FORECAST_URL,
                params=forecast_params,
                lat=lat,
                lon=lon,
                required_key="daily",
            ),
            _fetch_with_cache(
                client=client,
                cache_key=cache_key,
                source="air_quality",
                source_label="Open-Meteo Air Quality API",
                url=OPEN_METEO_AIR_QUALITY_URL,
                params=air_quality_params,
                lat=lat,
                lon=lon,
                required_key="hourly",
            ),
            _fetch_with_cache(
                client=client,
                cache_key=cache_key,
                source="flood",
                source_label="Open-Meteo Flood API (GloFAS)",
                url=OPEN_METEO_FLOOD_URL,
                params=flood_params,
                lat=lat,
                lon=lon,
                required_key="daily",
            ),
        )

    return {
        "forecast": forecast_res,
        "air_quality": aq_res,
        "flood": flood_res,
    }
