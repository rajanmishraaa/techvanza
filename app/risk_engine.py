"""Deterministic (non-LLM) multi-hazard risk engine for SurakshaSetu.

Evaluates Heat, Flood, Air Quality (Indian CPCB 24h breakpoints), and
Drought / Water Stress using centralized prototype thresholds from app.config.
Never invents missing data: if an upstream source failed with no SQLite cache,
that hazard reports available=False and level="Unavailable".
"""

from __future__ import annotations

from statistics import median
from typing import Any

from app.config import (
    CPCB_PM10_BREAKPOINTS,
    CPCB_PM25_BREAKPOINTS,
    DROUGHT_THRESHOLDS,
    FLOOD_THRESHOLDS,
    HEAT_THRESHOLDS,
    PROTOTYPE_THRESHOLDS_NOTICE,
)
from app.open_meteo import SourceFetchResult

LEVEL_ORDER = {"Unavailable": -1, "Normal": 0, "Watch": 1, "Warning": 2, "Severe": 3}


def _safe_float(val: Any) -> float | None:
    if val is None:
        return None
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def _round_opt(val: float | None, digits: int = 1) -> float | None:
    return round(val, digits) if val is not None else None


def _find_today_index(daily_times: list[str], current_time: str | None) -> int:
    if not daily_times:
        return 0
    if current_time and len(current_time) >= 10:
        today_str = current_time[:10]
        if today_str in daily_times:
            return daily_times.index(today_str)
    # Open-Meteo past_days=30 puts today near index 30 if forecast_days=3
    return max(0, len(daily_times) - 3)


def _find_current_hour_index(hourly_times: list[str], current_time: str | None) -> int:
    if not hourly_times:
        return 0
    if current_time and len(current_time) >= 13:
        hour_prefix = current_time[:13] + ":00"
        if hour_prefix in hourly_times:
            return hourly_times.index(hour_prefix)
        for idx, ts in enumerate(hourly_times):
            if ts >= hour_prefix:
                return idx
    return len(hourly_times) - 1


def _source_label(result: SourceFetchResult) -> str:
    if not result.available:
        return f"{result.source_label} (unavailable)"
    if result.stale:
        return f"{result.source_label} (stale cached @ {result.fetched_at})"
    return f"{result.source_label} (live @ {result.fetched_at})"


def _role_guidance(hazard: str, level: str) -> dict[str, Any]:
    """Deterministic practical steps for residents, commuters, and local coordinators."""
    guidance_map: dict[str, dict[str, dict[str, str]]] = {
        "heat": {
            "Normal": {
                "resident": "Routine hydration; ventilate rooms during cooler morning/evening hours.",
                "commuter": "Carry drinking water for midday travel.",
                "coordinator": "Keep cooling-point inventory checked; no public alert needed.",
            },
            "Watch": {
                "resident": "Limit direct sun 12:00-15:30; hydrate with ORS/buttermilk; check elders.",
                "commuter": "Use shaded waiting spots and light cotton clothing; avoid peak afternoon walks.",
                "coordinator": "Verify drinking water kiosks and shaded transit shelters are stocked.",
            },
            "Warning": {
                "resident": "Stay indoors 11:30-16:00; use wet cloths/fans; watch for dizziness or heat exhaustion.",
                "commuter": "Reschedule outdoor shift/errands before 10:30 or after 17:00.",
                "coordinator": "Approve heat advisory draft; open ward cooling centers and alert ASHA/field workers.",
            },
            "Severe": {
                "resident": "Avoid all non-essential outdoor exposure; seek cool shelter immediately if indoors overheats.",
                "commuter": "Halt midday two-wheeler/foot commutes; use emergency shaded water points.",
                "coordinator": "Human sign-off to activate emergency cooling shelters, medical heatstroke kits, and shift suspension advisory.",
            },
        },
        "air_quality": {
            "Normal": {
                "resident": "Normal outdoor activity is safe; keep indoor dust minimal.",
                "commuter": "Standard commute; sensitive individuals may carry a mask near heavy traffic.",
                "coordinator": "Maintain routine air-quality monitoring; no restriction needed.",
            },
            "Watch": {
                "resident": "Children, elderly, and asthma/heart patients should shorten prolonged outdoor exertion.",
                "commuter": "Wear a fitted N95/KN95 mask along congested corridors; keep vehicle windows closed.",
                "coordinator": "Prepare mask distribution for outdoor workers and send sensitive-group advisory after review.",
            },
            "Warning": {
                "resident": "Move workouts indoors; close windows during peak traffic/evening inversion; run air filtration if available.",
                "commuter": "Mandatory N95 mask recommended; prefer enclosed transit over open two-wheelers.",
                "coordinator": "Human sign-off to notify schools to move assemblies indoors and flag dust/waste burning hotspots.",
            },
            "Severe": {
                "resident": "Remain indoors with sealed windows; avoid outdoor exertion; monitor vulnerable family members for breathlessness.",
                "commuter": "Avoid non-essential road travel; wear N95 if travel is unavoidable.",
                "coordinator": "Human sign-off to trigger emergency health clinic readiness, outdoor work pause advisory, and N95 distribution.",
            },
        },
        "flood": {
            "Normal": {
                "resident": "Keep household drains clear and emergency documents in a dry pouch.",
                "commuter": "Normal routes; watch weather updates during monsoon spells.",
                "coordinator": "Routine storm-drain inspection; no flood posture escalation.",
            },
            "Watch": {
                "resident": "Clear courtyard/balcony outlets; charge phones and power banks ahead of heavy spells.",
                "commuter": "Check known waterlogging underpasses before leaving; allow extra buffer time.",
                "coordinator": "Inspect pumps, culvert grates, and low-lying ward readiness; hold alert until verified.",
            },
            "Warning": {
                "resident": "Move ground-floor valuables/electricals higher; avoid flooded lanes and live wires.",
                "commuter": "Avoid subways, low bridges, and riverbanks; delay non-essential travel during peak rain.",
                "coordinator": "Human sign-off to pre-position dewatering pumps, barricade flooded underpasses, and alert relief shelter teams.",
            },
            "Severe": {
                "resident": "Prepare immediate move to higher floors or designated relief center; turn off mains if water enters.",
                "commuter": "Do not cross flowing water on foot or in vehicles; seek high-ground shelter immediately.",
                "coordinator": "Human sign-off to issue evacuation/shelter-in-place advisory and coordinate NDRF/municipal rescue dispatch.",
            },
        },
        "drought": {
            "Normal": {
                "resident": "Practice everyday water conservation and fix household leaks.",
                "commuter": "No disruption expected.",
                "coordinator": "Track seasonal reservoir and groundwater updates.",
            },
            "Watch": {
                "resident": "Store drinking water hygienically; reuse greywater for plants; prioritize morning irrigation.",
                "commuter": "Carry personal drinking water in dry heat.",
                "coordinator": "Audit ward borewells/standposts and verify tanker standby contracts.",
            },
            "Warning": {
                "resident": "Cut non-essential water use; coordinate shared storage schedules with neighbors.",
                "commuter": "Expect staggered municipal supply timings; plan household refilling.",
                "coordinator": "Human sign-off to schedule water-tanker rotation for stressed wards and crop/livestock water advisory.",
            },
            "Severe": {
                "resident": "Reserve clean water strictly for drinking, cooking, and sanitation; report dry standposts immediately.",
                "commuter": "Use community drinking-water points; avoid water-intensive chores.",
                "coordinator": "Human sign-off to activate emergency tanker dispatch, rationing schedule, and fodder/water camp coordination.",
            },
        },
    }
    if level == "Unavailable":
        return {
            "human_signoff_required": True,
            "resident": "Live data is currently unavailable. Follow local municipal announcements and stay alert.",
            "commuter": "Verify local weather/road conditions before travel.",
            "coordinator": "Data link down and no cached snapshot exists; verify ground conditions manually before any alert.",
        }
    entry = guidance_map[hazard][level]
    return {
        "human_signoff_required": level in ("Watch", "Warning", "Severe"),
        **entry,
    }


def _cpcb_sub_index(conc: float, breakpoints: tuple[tuple[float, int, int, str, str], ...]) -> tuple[int, str, str]:
    """Compute Indian CPCB linear sub-index, category, and mapped SurakshaSetu level."""
    prev_hi = 0.0
    for upper, aqi_lo, aqi_hi, category, level in breakpoints:
        if conc <= upper:
            if upper == float("inf"):
                # Extrapolate conservatively above 401 capped at 500
                extra = min(99, int(round((conc - prev_hi) * 0.5)))
                return min(500, aqi_lo + max(0, extra)), category, level
            span = upper - prev_hi
            ratio = (conc - prev_hi) / span if span > 0 else 0.0
            aqi = round(aqi_lo + ratio * (aqi_hi - aqi_lo))
            return int(aqi), category, level
        prev_hi = upper
    return 500, "Severe", "Severe"


def assess_heat(forecast_res: SourceFetchResult) -> dict[str, Any]:
    if not forecast_res.available or not forecast_res.payload:
        return {
            "hazard": "heat",
            "title": "Extreme Heat",
            "level": "Unavailable",
            "available": False,
            "stale": forecast_res.stale,
            "fetched_at": forecast_res.fetched_at,
            "data_source": _source_label(forecast_res),
            "threshold_label": HEAT_THRESHOLDS["prototype_label"],
            "triggers": {},
            "trigger_summary": forecast_res.error or "Forecast data unavailable.",
            "guidance": _role_guidance("heat", "Unavailable"),
        }

    payload = forecast_res.payload
    current = payload.get("current") or {}
    daily = payload.get("daily") or {}
    hourly = payload.get("hourly") or {}

    curr_time = current.get("time")
    daily_times = daily.get("time") or []
    today_idx = _find_today_index(daily_times, curr_time)

    curr_temp = _safe_float(current.get("temperature_2m"))
    curr_app = _safe_float(current.get("apparent_temperature"))

    daily_tmax = [_safe_float(v) for v in (daily.get("temperature_2m_max") or [])]
    daily_amax = [_safe_float(v) for v in (daily.get("apparent_temperature_max") or [])]

    today_tmax = daily_tmax[today_idx] if today_idx < len(daily_tmax) else None
    today_amax = daily_amax[today_idx] if today_idx < len(daily_amax) else None

    next_3d_tmax_vals = [v for v in daily_tmax[today_idx : today_idx + 3] if v is not None]
    next_3d_amax_vals = [v for v in daily_amax[today_idx : today_idx + 3] if v is not None]
    next_3d_peak_temp = max(next_3d_tmax_vals) if next_3d_tmax_vals else None
    next_3d_peak_app = max(next_3d_amax_vals) if next_3d_amax_vals else None

    # Next 24h hourly maxima for immediate window
    hourly_times = hourly.get("time") or []
    hr_idx = _find_current_hour_index(hourly_times, curr_time)
    hr_temps = [
        _safe_float(v)
        for v in (hourly.get("temperature_2m") or [])[hr_idx : hr_idx + 24]
    ]
    hr_apps = [
        _safe_float(v)
        for v in (hourly.get("apparent_temperature") or [])[hr_idx : hr_idx + 24]
    ]
    next_24h_tmax = max([v for v in hr_temps if v is not None], default=None)
    next_24h_amax = max([v for v in hr_apps if v is not None], default=None)

    eval_temp = max([v for v in (curr_temp, today_tmax, next_24h_tmax) if v is not None], default=None)
    eval_app = max([v for v in (curr_app, today_amax, next_24h_amax) if v is not None], default=None)

    if eval_temp is None and eval_app is None:
        return {
            "hazard": "heat",
            "title": "Extreme Heat",
            "level": "Unavailable",
            "available": False,
            "stale": forecast_res.stale,
            "fetched_at": forecast_res.fetched_at,
            "data_source": _source_label(forecast_res),
            "threshold_label": HEAT_THRESHOLDS["prototype_label"],
            "triggers": {},
            "trigger_summary": "Temperature fields missing in forecast response.",
            "guidance": _role_guidance("heat", "Unavailable"),
        }

    t_val = eval_temp if eval_temp is not None else -999.0
    a_val = eval_app if eval_app is not None else -999.0

    level = "Normal"
    reasons: list[str] = []
    for candidate in ("severe", "warning", "watch"):
        band = HEAT_THRESHOLDS[candidate]
        hit_temp = eval_temp is not None and t_val >= band["temp_max_c"]
        hit_app = eval_app is not None and a_val >= band["apparent_temp_max_c"]
        if hit_temp or hit_app:
            level = candidate.capitalize()
            if hit_temp:
                reasons.append(
                    f"24h peak temp {eval_temp:.1f}°C ≥ {band['temp_max_c']:.1f}°C"
                )
            if hit_app:
                reasons.append(
                    f"24h peak feels-like {eval_app:.1f}°C ≥ {band['apparent_temp_max_c']:.1f}°C"
                )
            break

    if not reasons:
        reasons.append(
            f"24h peak temp {_round_opt(eval_temp)}°C & feels-like {_round_opt(eval_app)}°C below watch thresholds"
        )

    return {
        "hazard": "heat",
        "title": "Extreme Heat",
        "level": level,
        "available": True,
        "stale": forecast_res.stale,
        "fetched_at": forecast_res.fetched_at,
        "data_source": _source_label(forecast_res),
        "threshold_label": HEAT_THRESHOLDS["prototype_label"],
        "triggers": {
            "current_temp_c": _round_opt(curr_temp),
            "current_apparent_temp_c": _round_opt(curr_app),
            "eval_24h_peak_temp_c": _round_opt(eval_temp),
            "eval_24h_peak_apparent_temp_c": _round_opt(eval_app),
            "today_max_temp_c": _round_opt(today_tmax),
            "next_3d_peak_temp_c": _round_opt(next_3d_peak_temp),
            "next_3d_peak_apparent_temp_c": _round_opt(next_3d_peak_app),
            "thresholds_applied": HEAT_THRESHOLDS,
        },
        "trigger_summary": "; ".join(reasons),
        "guidance": _role_guidance("heat", level),
    }


def assess_air_quality(aq_res: SourceFetchResult) -> dict[str, Any]:
    if not aq_res.available or not aq_res.payload:
        return {
            "hazard": "air_quality",
            "title": "Air Quality (CPCB 24h)",
            "level": "Unavailable",
            "available": False,
            "stale": aq_res.stale,
            "fetched_at": aq_res.fetched_at,
            "data_source": _source_label(aq_res),
            "threshold_label": "Prototype Indian CPCB 24h PM2.5/PM10 breakpoints (µg/m³)",
            "triggers": {},
            "trigger_summary": aq_res.error or "Air quality data unavailable.",
            "guidance": _role_guidance("air_quality", "Unavailable"),
        }

    payload = aq_res.payload
    current = payload.get("current") or {}
    hourly = payload.get("hourly") or {}
    hourly_times = hourly.get("time") or []
    curr_hr_idx = _find_current_hour_index(hourly_times, current.get("time"))

    start_idx = max(0, curr_hr_idx - 23)
    pm25_slice = [
        v for v in (_safe_float(x) for x in (hourly.get("pm2_5") or [])[start_idx : curr_hr_idx + 1])
        if v is not None
    ]
    pm10_slice = [
        v for v in (_safe_float(x) for x in (hourly.get("pm10") or [])[start_idx : curr_hr_idx + 1])
        if v is not None
    ]

    if not pm25_slice and not pm10_slice:
        return {
            "hazard": "air_quality",
            "title": "Air Quality (CPCB 24h)",
            "level": "Unavailable",
            "available": False,
            "stale": aq_res.stale,
            "fetched_at": aq_res.fetched_at,
            "data_source": _source_label(aq_res),
            "threshold_label": "Prototype Indian CPCB 24h PM2.5/PM10 breakpoints (µg/m³)",
            "triggers": {},
            "trigger_summary": "PM2.5 and PM10 values missing in trailing 24h window.",
            "guidance": _role_guidance("air_quality", "Unavailable"),
        }

    pm25_avg = sum(pm25_slice) / len(pm25_slice) if pm25_slice else None
    pm10_avg = sum(pm10_slice) / len(pm10_slice) if pm10_slice else None

    pm25_sub = _cpcb_sub_index(pm25_avg, CPCB_PM25_BREAKPOINTS) if pm25_avg is not None else None
    pm10_sub = _cpcb_sub_index(pm10_avg, CPCB_PM10_BREAKPOINTS) if pm10_avg is not None else None

    candidates = []
    if pm25_sub is not None:
        candidates.append(("PM2.5", *pm25_sub))
    if pm10_sub is not None:
        candidates.append(("PM10", *pm10_sub))

    dominant_pollutant, aqi_val, cpcb_category, level = max(
        candidates, key=lambda item: (LEVEL_ORDER[item[3]], item[1])
    )

    parts = []
    if pm25_avg is not None:
        parts.append(f"24h PM2.5 avg {pm25_avg:.1f} µg/m³")
    if pm10_avg is not None:
        parts.append(f"24h PM10 avg {pm10_avg:.1f} µg/m³")
    summary = (
        f"{', '.join(parts)} → CPCB est. AQI {aqi_val} ({cpcb_category}; driven by {dominant_pollutant})"
    )

    return {
        "hazard": "air_quality",
        "title": "Air Quality (CPCB 24h)",
        "level": level,
        "available": True,
        "stale": aq_res.stale,
        "fetched_at": aq_res.fetched_at,
        "data_source": _source_label(aq_res),
        "threshold_label": "Prototype Indian CPCB 24h PM2.5/PM10 breakpoints (µg/m³)",
        "triggers": {
            "pm25_24h_avg_ugm3": _round_opt(pm25_avg),
            "pm10_24h_avg_ugm3": _round_opt(pm10_avg),
            "pm25_current_ugm3": _round_opt(_safe_float(current.get("pm2_5"))),
            "pm10_current_ugm3": _round_opt(_safe_float(current.get("pm10"))),
            "cpcb_aqi_estimate": aqi_val,
            "cpcb_category": cpcb_category,
            "dominant_pollutant": dominant_pollutant,
            "hours_sampled_pm25": len(pm25_slice),
            "hours_sampled_pm10": len(pm10_slice),
        },
        "trigger_summary": summary,
        "guidance": _role_guidance("air_quality", level),
    }


def assess_flood(
    forecast_res: SourceFetchResult,
    flood_res: SourceFetchResult,
) -> dict[str, Any]:
    has_rain = forecast_res.available and forecast_res.payload is not None
    has_river = flood_res.available and flood_res.payload is not None

    if not has_rain and not has_river:
        return {
            "hazard": "flood",
            "title": "Flood & Waterlogging",
            "level": "Unavailable",
            "available": False,
            "stale": forecast_res.stale or flood_res.stale,
            "fetched_at": forecast_res.fetched_at or flood_res.fetched_at,
            "data_source": f"{_source_label(forecast_res)} + {_source_label(flood_res)}",
            "threshold_label": FLOOD_THRESHOLDS["prototype_label"],
            "triggers": {},
            "trigger_summary": "Both forecast rainfall and river discharge data are unavailable.",
            "guidance": _role_guidance("flood", "Unavailable"),
        }

    rain_past_24h = None
    rain_next_24h = None
    rain_next_72h = None
    rain_hourly_peak = None

    if has_rain and forecast_res.payload:
        f_payload = forecast_res.payload
        curr_time = (f_payload.get("current") or {}).get("time")
        hourly = f_payload.get("hourly") or {}
        daily = f_payload.get("daily") or {}
        hr_times = hourly.get("time") or []
        hr_idx = _find_current_hour_index(hr_times, curr_time)
        rain_series = [_safe_float(v) for v in (hourly.get("rain") or [])]

        past_vals = [v for v in rain_series[max(0, hr_idx - 23) : hr_idx + 1] if v is not None]
        next_vals = [v for v in rain_series[hr_idx + 1 : hr_idx + 25] if v is not None]
        peak_window = [v for v in rain_series[max(0, hr_idx - 5) : hr_idx + 25] if v is not None]

        if past_vals:
            rain_past_24h = sum(past_vals)
        if next_vals:
            rain_next_24h = sum(next_vals)
        if peak_window:
            rain_hourly_peak = max(peak_window)

        daily_times = daily.get("time") or []
        today_idx = _find_today_index(daily_times, curr_time)
        daily_rain = [
            v
            for v in (_safe_float(x) for x in (daily.get("rain_sum") or [])[today_idx : today_idx + 3])
            if v is not None
        ]
        if daily_rain:
            rain_next_72h = sum(daily_rain)

    discharge_today = None
    discharge_next_3d_max = None
    discharge_30d_median = None
    discharge_ratio = None

    if has_river and flood_res.payload:
        fl_daily = flood_res.payload.get("daily") or {}
        fl_times = fl_daily.get("time") or []
        fl_vals = [_safe_float(v) for v in (fl_daily.get("river_discharge") or [])]
        today_fl_idx = max(0, len(fl_times) - 3) if fl_times else 0
        if forecast_res.payload and (forecast_res.payload.get("current") or {}).get("time"):
            today_fl_idx = _find_today_index(fl_times, forecast_res.payload["current"]["time"])

        past_fl = [v for v in fl_vals[max(0, today_fl_idx - 30) : today_fl_idx] if v is not None]
        upcoming_fl = [v for v in fl_vals[today_fl_idx : today_fl_idx + 3] if v is not None]

        if today_fl_idx < len(fl_vals):
            discharge_today = fl_vals[today_fl_idx]
        if upcoming_fl:
            discharge_next_3d_max = max(upcoming_fl)
        if past_fl:
            discharge_30d_median = median(past_fl)
            if discharge_next_3d_max is not None and discharge_30d_median > 0:
                discharge_ratio = discharge_next_3d_max / discharge_30d_median

    rain_24h_eval = max([v for v in (rain_past_24h, rain_next_24h) if v is not None], default=None)

    level = "Normal"
    reasons: list[str] = []
    for candidate in ("severe", "warning", "watch"):
        band = FLOOD_THRESHOLDS[candidate]
        hits: list[str] = []
        if rain_24h_eval is not None and rain_24h_eval >= band["rain_24h_mm"]:
            hits.append(f"24h rain {rain_24h_eval:.1f} mm ≥ {band['rain_24h_mm']:.1f} mm")
        if rain_next_72h is not None and rain_next_72h >= band["rain_forecast_72h_mm"]:
            hits.append(f"72h rain {rain_next_72h:.1f} mm ≥ {band['rain_forecast_72h_mm']:.1f} mm")
        if rain_hourly_peak is not None and rain_hourly_peak >= band["rain_hourly_peak_mm"]:
            hits.append(f"peak hourly rain {rain_hourly_peak:.1f} mm/h ≥ {band['rain_hourly_peak_mm']:.1f} mm/h")
        if (
            discharge_next_3d_max is not None
            and discharge_ratio is not None
            and discharge_next_3d_max >= band["discharge_min_m3s_for_ratio"]
            and discharge_ratio >= band["discharge_ratio_vs_30d_median"]
        ):
            hits.append(
                f"river discharge {discharge_next_3d_max:.1f} m³/s ({discharge_ratio:.2f}× 30d median)"
            )
        if (
            "discharge_absolute_m3s" in band
            and discharge_next_3d_max is not None
            and discharge_next_3d_max >= band["discharge_absolute_m3s"]
        ):
            hits.append(
                f"river discharge {discharge_next_3d_max:.1f} m³/s ≥ {band['discharge_absolute_m3s']:.0f} m³/s"
            )
        if hits:
            level = candidate.capitalize()
            reasons = hits
            break

    if not reasons:
        river_note = (
            f"river discharge {_round_opt(discharge_next_3d_max)} m³/s"
            if discharge_next_3d_max is not None
            else "no GloFAS river cell at coordinate (rainfall-only check)"
        )
        reasons.append(
            f"24h rain {_round_opt(rain_24h_eval)} mm, 72h rain {_round_opt(rain_next_72h)} mm, {river_note}"
        )

    return {
        "hazard": "flood",
        "title": "Flood & Waterlogging",
        "level": level,
        "available": True,
        "stale": forecast_res.stale or flood_res.stale,
        "fetched_at": forecast_res.fetched_at or flood_res.fetched_at,
        "data_source": f"{_source_label(forecast_res)} + {_source_label(flood_res)}",
        "threshold_label": FLOOD_THRESHOLDS["prototype_label"],
        "triggers": {
            "rain_past_24h_mm": _round_opt(rain_past_24h),
            "rain_next_24h_mm": _round_opt(rain_next_24h),
            "rain_next_72h_mm": _round_opt(rain_next_72h),
            "rain_hourly_peak_mm": _round_opt(rain_hourly_peak),
            "river_discharge_today_m3s": _round_opt(discharge_today, 2),
            "river_discharge_next_3d_max_m3s": _round_opt(discharge_next_3d_max, 2),
            "river_discharge_30d_median_m3s": _round_opt(discharge_30d_median, 2),
            "discharge_ratio_vs_30d_median": _round_opt(discharge_ratio, 2),
        },
        "trigger_summary": "; ".join(reasons),
        "guidance": _role_guidance("flood", level),
    }


def assess_drought(forecast_res: SourceFetchResult) -> dict[str, Any]:
    if not forecast_res.available or not forecast_res.payload:
        return {
            "hazard": "drought",
            "title": "Drought & Water Stress",
            "level": "Unavailable",
            "available": False,
            "stale": forecast_res.stale,
            "fetched_at": forecast_res.fetched_at,
            "data_source": _source_label(forecast_res),
            "threshold_label": DROUGHT_THRESHOLDS["prototype_label"],
            "triggers": {},
            "trigger_summary": forecast_res.error or "Forecast data unavailable.",
            "guidance": _role_guidance("drought", "Unavailable"),
        }

    payload = forecast_res.payload
    curr_time = (payload.get("current") or {}).get("time")
    daily = payload.get("daily") or {}
    hourly = payload.get("hourly") or {}

    daily_times = daily.get("time") or []
    today_idx = _find_today_index(daily_times, curr_time)
    start_day = max(0, today_idx - 30)

    rain_30d_vals = [
        v for v in (_safe_float(x) for x in (daily.get("rain_sum") or [])[start_day:today_idx])
        if v is not None
    ]
    et0_30d_vals = [
        v
        for v in (
            _safe_float(x)
            for x in (daily.get("et0_fao_evapotranspiration") or [])[start_day:today_idx]
        )
        if v is not None
    ]

    hourly_times = hourly.get("time") or []
    hr_idx = _find_current_hour_index(hourly_times, curr_time)
    soil_vals = [
        v
        for v in (
            _safe_float(x)
            for x in (hourly.get("soil_moisture_0_to_7cm") or [])[max(0, hr_idx - 23) : hr_idx + 1]
        )
        if v is not None
    ]
    soil_moisture = soil_vals[-1] if soil_vals else None

    if not rain_30d_vals or not et0_30d_vals:
        return {
            "hazard": "drought",
            "title": "Drought & Water Stress",
            "level": "Unavailable",
            "available": False,
            "stale": forecast_res.stale,
            "fetched_at": forecast_res.fetched_at,
            "data_source": _source_label(forecast_res),
            "threshold_label": DROUGHT_THRESHOLDS["prototype_label"],
            "triggers": {},
            "trigger_summary": "30-day rainfall or ET0 data missing.",
            "guidance": _role_guidance("drought", "Unavailable"),
        }

    rain_30d = sum(rain_30d_vals)
    et0_30d = sum(et0_30d_vals)
    water_balance = rain_30d - et0_30d
    dry_days = sum(1 for r in rain_30d_vals if r < 1.0)

    level = "Normal"
    reasons: list[str] = []

    sev = DROUGHT_THRESHOLDS["severe"]
    warn = DROUGHT_THRESHOLDS["warning"]
    wat = DROUGHT_THRESHOLDS["watch"]

    if (
        water_balance <= sev["water_balance_30d_mm"]
        and soil_moisture is not None
        and soil_moisture <= sev["soil_moisture_m3_m3"]
    ) or water_balance <= sev["water_balance_solo_mm"]:
        level = "Severe"
        reasons.append(f"30d water balance {water_balance:.1f} mm (rain {rain_30d:.1f} - ET0 {et0_30d:.1f})")
        if soil_moisture is not None:
            reasons.append(f"soil moisture {soil_moisture:.3f} m³/m³")
    elif (
        water_balance <= warn["water_balance_30d_mm"]
        and soil_moisture is not None
        and soil_moisture <= warn["soil_moisture_m3_m3"]
    ) or water_balance <= warn["water_balance_solo_mm"]:
        level = "Warning"
        reasons.append(f"30d water balance {water_balance:.1f} mm (rain {rain_30d:.1f} - ET0 {et0_30d:.1f})")
        if soil_moisture is not None:
            reasons.append(f"soil moisture {soil_moisture:.3f} m³/m³")
    elif (
        water_balance <= wat["water_balance_30d_mm"]
        or (soil_moisture is not None and soil_moisture <= wat["soil_moisture_m3_m3"])
    ):
        level = "Watch"
        if water_balance <= wat["water_balance_30d_mm"]:
            reasons.append(f"30d water balance {water_balance:.1f} mm ≤ {wat['water_balance_30d_mm']:.0f} mm")
        if soil_moisture is not None and soil_moisture <= wat["soil_moisture_m3_m3"]:
            reasons.append(f"soil moisture {soil_moisture:.3f} ≤ {wat['soil_moisture_m3_m3']:.2f} m³/m³")
    else:
        reasons.append(
            f"30d water balance {water_balance:.1f} mm, soil moisture {_round_opt(soil_moisture, 3)} m³/m³, {dry_days}/{len(rain_30d_vals)} dry days"
        )

    return {
        "hazard": "drought",
        "title": "Drought & Water Stress",
        "level": level,
        "available": True,
        "stale": forecast_res.stale,
        "fetched_at": forecast_res.fetched_at,
        "data_source": _source_label(forecast_res),
        "threshold_label": DROUGHT_THRESHOLDS["prototype_label"],
        "triggers": {
            "rain_30d_mm": _round_opt(rain_30d),
            "et0_30d_mm": _round_opt(et0_30d),
            "water_balance_30d_mm": _round_opt(water_balance),
            "soil_moisture_0_to_7cm_m3_m3": _round_opt(soil_moisture, 3),
            "dry_days_30d": dry_days,
            "days_sampled": len(rain_30d_vals),
        },
        "trigger_summary": "; ".join(reasons),
        "guidance": _role_guidance("drought", level),
    }


def evaluate_all_risks(
    lat: float,
    lon: float,
    sources: dict[str, SourceFetchResult],
    location_name: str | None = None,
) -> dict[str, Any]:
    """Run all deterministic hazard assessors and assemble the API response."""
    forecast_res = sources["forecast"]
    aq_res = sources["air_quality"]
    flood_res = sources["flood"]

    heat = assess_heat(forecast_res)
    flood = assess_flood(forecast_res, flood_res)
    air_quality = assess_air_quality(aq_res)
    drought = assess_drought(forecast_res)

    hazards = {
        "heat": heat,
        "flood": flood,
        "air_quality": air_quality,
        "drought": drought,
    }

    available_hazards = [h for h in hazards.values() if h["available"]]
    if available_hazards:
        highest = max(available_hazards, key=lambda h: LEVEL_ORDER[h["level"]])
        overall_level = highest["level"]
    else:
        overall_level = "Unavailable"

    any_stale = any(s.stale for s in sources.values())

    # Current snapshot metrics (only real observed/model values, never invented)
    current_weather: dict[str, Any] = {}
    if forecast_res.available and forecast_res.payload:
        curr = forecast_res.payload.get("current") or {}
        current_weather = {
            "observed_time_local": curr.get("time"),
            "timezone": forecast_res.payload.get("timezone"),
            "temperature_c": _round_opt(_safe_float(curr.get("temperature_2m"))),
            "apparent_temperature_c": _round_opt(_safe_float(curr.get("apparent_temperature"))),
            "rain_mm": _round_opt(_safe_float(curr.get("rain"))),
            "wind_speed_kmh": _round_opt(_safe_float(curr.get("wind_speed_10m"))),
        }

    return {
        "app": "SurakshaSetu",
        "location": {
            "name": location_name or f"Custom ({lat:.4f}, {lon:.4f})",
            "lat": lat,
            "lon": lon,
        },
        "overall_level": overall_level,
        "any_stale": any_stale,
        "prototype_thresholds_notice": PROTOTYPE_THRESHOLDS_NOTICE,
        "current_conditions": current_weather,
        "hazards": hazards,
        "sources": {k: v.meta() for k, v in sources.items()},
    }
