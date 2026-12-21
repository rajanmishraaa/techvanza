"""Agentic action-planning layer using google-genai SDK with SQLite trace logging.

Rules enforced here:
- Uses GEMINI_API_KEY, GEMINI_MODEL (default gemini-3.8-flash), and fallback
  GEMINI_FALLBACK_MODEL (default gemini-3.5-flash-lite).
- Never sets temperature, top_p, or top_k on GenerateContentConfig.
- Real tool-calling loop with 6 tools:
  get_weather, get_air_quality, get_flood, assess_risk,
  get_community_reports, draft_action_plan.
- Logs every step to SQLite (agent_steps).
- Deterministic rule engine risk levels can NEVER be changed by the LLM.
- Warning and Severe plans are always stored as PENDING until coordinator sign-off.
- If Gemini fails, generates a deterministic per-hazard template plan labeled "template".
"""

from __future__ import annotations

import json
from typing import Any

from google import genai
from google.genai import types

from app.config import (
    GEMINI_API_KEY,
    GEMINI_FALLBACK_MODEL,
    GEMINI_MODEL,
)
from app.db import (
    append_agent_step,
    create_agent_run,
    finalize_agent_run,
    list_community_reports,
    save_action_plan,
)
from app.open_meteo import SourceFetchResult, fetch_all_sources, make_cache_key
from app.risk_engine import LEVEL_ORDER, evaluate_all_risks
from app.simulations import build_simulated_sources

MAX_AGENT_TURNS = 8


def _cap_sms(text: str, limit: int = 159) -> str:
    clean = " ".join((text or "").split())
    if len(clean) <= limit:
        return clean
    return clean[: limit - 3].rstrip() + "..."


def _summarize_forecast(forecast_res: SourceFetchResult) -> dict[str, Any]:
    if not forecast_res.available or not forecast_res.payload:
        return {
            "available": False,
            "stale": forecast_res.stale,
            "fetched_at": forecast_res.fetched_at,
            "error": forecast_res.error,
        }
    p = forecast_res.payload
    curr = p.get("current") or {}
    daily = p.get("daily") or {}
    return {
        "available": True,
        "stale": forecast_res.stale,
        "fetched_at": forecast_res.fetched_at,
        "timezone": p.get("timezone"),
        "current": curr,
        "recent_3d_rain_sum_mm": (daily.get("rain_sum") or [])[-4:],
        "recent_3d_temp_max_c": (daily.get("temperature_2m_max") or [])[-4:],
        "recent_3d_et0_mm": (daily.get("et0_fao_evapotranspiration") or [])[-4:],
    }


def _summarize_air_quality(aq_res: SourceFetchResult) -> dict[str, Any]:
    if not aq_res.available or not aq_res.payload:
        return {
            "available": False,
            "stale": aq_res.stale,
            "fetched_at": aq_res.fetched_at,
            "error": aq_res.error,
        }
    p = aq_res.payload
    hourly = p.get("hourly") or {}
    return {
        "available": True,
        "stale": aq_res.stale,
        "fetched_at": aq_res.fetched_at,
        "current": p.get("current") or {},
        "last_6h_pm2_5": (hourly.get("pm2_5") or [])[-6:],
        "last_6h_pm10": (hourly.get("pm10") or [])[-6:],
    }


def _summarize_flood(flood_res: SourceFetchResult) -> dict[str, Any]:
    if not flood_res.available or not flood_res.payload:
        return {
            "available": False,
            "stale": flood_res.stale,
            "fetched_at": flood_res.fetched_at,
            "error": flood_res.error,
        }
    p = flood_res.payload
    daily = p.get("daily") or {}
    return {
        "available": True,
        "stale": flood_res.stale,
        "fetched_at": flood_res.fetched_at,
        "last_7d_river_discharge_m3s": (daily.get("river_discharge") or [])[-7:],
    }


def _build_tool_declarations() -> types.Tool:
    coord_props = {
        "lat": types.Schema(type=types.Type.NUMBER, description="Latitude in decimal degrees"),
        "lon": types.Schema(type=types.Type.NUMBER, description="Longitude in decimal degrees"),
    }
    lang_block_schema = types.Schema(
        type=types.Type.OBJECT,
        properties={
            "summary": types.Schema(type=types.Type.STRING),
            "why": types.Schema(type=types.Type.STRING),
            "residents": types.Schema(
                type=types.Type.ARRAY, items=types.Schema(type=types.Type.STRING)
            ),
            "commuters": types.Schema(
                type=types.Type.ARRAY, items=types.Schema(type=types.Type.STRING)
            ),
            "coordinators": types.Schema(
                type=types.Type.ARRAY, items=types.Schema(type=types.Type.STRING)
            ),
            "sms": types.Schema(
                type=types.Type.STRING,
                description="Concise SMS alert strictly under 160 characters",
            ),
        },
        required=["summary", "why", "residents", "commuters", "coordinators", "sms"],
    )

    return types.Tool(
        function_declarations=[
            types.FunctionDeclaration(
                name="get_weather",
                description="Fetch live (or SQLite cached) Open-Meteo weather forecast data including temperature, apparent temp, rain, wind, soil moisture, and ET0.",
                parameters=types.Schema(
                    type=types.Type.OBJECT,
                    properties=coord_props,
                    required=["lat", "lon"],
                ),
            ),
            types.FunctionDeclaration(
                name="get_air_quality",
                description="Fetch live (or SQLite cached) Open-Meteo Air Quality PM2.5 and PM10 readings.",
                parameters=types.Schema(
                    type=types.Type.OBJECT,
                    properties=coord_props,
                    required=["lat", "lon"],
                ),
            ),
            types.FunctionDeclaration(
                name="get_flood",
                description="Fetch live (or SQLite cached) Open-Meteo GloFAS river discharge readings.",
                parameters=types.Schema(
                    type=types.Type.OBJECT,
                    properties=coord_props,
                    required=["lat", "lon"],
                ),
            ),
            types.FunctionDeclaration(
                name="assess_risk",
                description="Run SurakshaSetu deterministic rule engine for Heat, Flood, Air Quality (CPCB 24h), and Drought/Water Stress. Returns authoritative risk levels and exact trigger numbers.",
                parameters=types.Schema(
                    type=types.Type.OBJECT,
                    properties=coord_props,
                    required=["lat", "lon"],
                ),
            ),
            types.FunctionDeclaration(
                name="get_community_reports",
                description="Retrieve recent resident/commuter/volunteer ground observations stored in SQLite for this location.",
                parameters=types.Schema(
                    type=types.Type.OBJECT,
                    properties=coord_props,
                    required=["lat", "lon"],
                ),
            ),
            types.FunctionDeclaration(
                name="draft_action_plan",
                description="Submit the final structured multilingual action plan JSON. Must cite exact numbers from assess_risk, keep SMS under 160 chars, and include en, hi, and mr translations.",
                parameters=types.Schema(
                    type=types.Type.OBJECT,
                    properties={
                        "summary": types.Schema(type=types.Type.STRING),
                        "why": types.Schema(
                            type=types.Type.STRING,
                            description="Numerical justification quoting exact metrics from assess_risk",
                        ),
                        "residents": types.Schema(
                            type=types.Type.ARRAY, items=types.Schema(type=types.Type.STRING)
                        ),
                        "commuters": types.Schema(
                            type=types.Type.ARRAY, items=types.Schema(type=types.Type.STRING)
                        ),
                        "coordinators": types.Schema(
                            type=types.Type.ARRAY, items=types.Schema(type=types.Type.STRING)
                        ),
                        "sms": types.Schema(
                            type=types.Type.STRING,
                            description="English SMS strictly under 160 characters",
                        ),
                        "confidence": types.Schema(
                            type=types.Type.STRING,
                            description="high, medium, or low",
                        ),
                        "languages": types.Schema(
                            type=types.Type.OBJECT,
                            properties={
                                "en": lang_block_schema,
                                "hi": lang_block_schema,
                                "mr": lang_block_schema,
                            },
                            required=["en", "hi", "mr"],
                        ),
                    },
                    required=[
                        "summary",
                        "why",
                        "residents",
                        "commuters",
                        "coordinators",
                        "sms",
                        "confidence",
                        "languages",
                    ],
                ),
            ),
        ]
    )


def _build_template_plan(
    location_name: str,
    risk_result: dict[str, Any],
    reports: list[dict[str, Any]],
) -> dict[str, Any]:
    """Deterministic per-hazard fallback template plan labeled 'template'."""
    hazards = risk_result["hazards"]
    overall_level = risk_result["overall_level"]

    # Pick dominant hazard (highest severity, tie-broken by priority)
    ranked = sorted(
        hazards.values(),
        key=lambda h: (LEVEL_ORDER.get(h["level"], -1), 1 if h["available"] else 0),
        reverse=True,
    )
    top = ranked[0]
    top_key = top["hazard"]

    why_parts = [f"{h['title']} [{h['level']}]: {h['trigger_summary']}" for h in ranked if h["available"]]
    if reports:
        why_parts.append(
            f"{len(reports)} local community report(s) logged (latest: {reports[0]['hazard']} - {reports[0]['observation']})"
        )
    why_text = " | ".join(why_parts) or "Live telemetry unavailable; default safety posture applied."

    templates_by_hazard: dict[str, dict[str, Any]] = {
        "heat": {
            "en": {
                "summary": f"{location_name}: Heat risk is {top['level']} ({top['trigger_summary']}).",
                "residents": [
                    top["guidance"]["resident"],
                    "Keep ORS/clean drinking water ready for elders and children.",
                ],
                "commuters": [
                    top["guidance"]["commuter"],
                    "Plan outdoor travel before 10:30 or after 17:00.",
                ],
                "coordinators": [
                    top["guidance"]["coordinator"],
                    "Verify shaded water points before issuing public alert.",
                ],
                "sms": f"SurakshaSetu {location_name}: Heat {top['level']}. Avoid sun 12-4pm, drink water/ORS. Verify local advisory.",
            },
            "hi": {
                "summary": f"{location_name}: गर्मी का जोखिम {top['level']} स्तर पर है ({top['trigger_summary']})।",
                "residents": [
                    "दोपहर 12 से 4 बजे तक धूप से बचें, पानी व ओआरएस पिएं और बुजुर्गों का ध्यान रखें।",
                    "घरों में हवादार व ठंडी जगह बनाए रखें।",
                ],
                "commuters": [
                    "यात्रा सुबह 10:30 से पहले या शाम 5 बजे के बाद करें और पानी साथ रखें।",
                ],
                "coordinators": [
                    "प्याऊ/ठंडे विश्राम स्थलों की जांच करें और चेतावनी जारी करने से पहले पुष्टि करें।",
                ],
                "sms": f"SurakshaSetu {location_name}: गर्मी {top['level']}। 12-4 बजे धूप से बचें, पानी/ORS लें।",
            },
            "mr": {
                "summary": f"{location_name}: उष्णतेचा धोका {top['level']} पातळीवर आहे ({top['trigger_summary']}).",
                "residents": [
                    "दुपारी १२ ते ४ उन्हात जाणे टाळा, पुरेसे पाणी व ओआरएस घ्या आणि ज्येष्ठांची काळजी घ्या.",
                ],
                "commuters": [
                    "प्रवास सकाळी १०:३० पूर्वी किंवा सायंकाळी ५ नंतर करा आणि पाण्याची बाटली सोबत ठेवा.",
                ],
                "coordinators": [
                    "पाणपोई व सावली केंद्रांची तपासणी करा आणि सूचना देण्यापूर्वी खात्री करा.",
                ],
                "sms": f"SurakshaSetu {location_name}: उष्णता {top['level']}. १२-४ ऊन टाळा, पाणी/ORS घ्या.",
            },
        },
        "flood": {
            "en": {
                "summary": f"{location_name}: Flood & waterlogging risk is {top['level']} ({top['trigger_summary']}).",
                "residents": [
                    top["guidance"]["resident"],
                    "Keep torch, charged phone, and essential medicines in a dry bag.",
                ],
                "commuters": [
                    top["guidance"]["commuter"],
                    "Avoid flooded underpasses and flowing causeways.",
                ],
                "coordinators": [
                    top["guidance"]["coordinator"],
                    "Inspect dewatering pumps and barricade waterlogged stretches.",
                ],
                "sms": f"SurakshaSetu {location_name}: Flood {top['level']}. Avoid waterlogged roads & riverbanks. Stay alert.",
            },
            "hi": {
                "summary": f"{location_name}: बाढ़/जलभराव जोखिम {top['level']} स्तर पर है ({top['trigger_summary']})।",
                "residents": [
                    "घर की नालियां साफ रखें, जरूरी सामान ऊंचे स्थान पर रखें और फोन चार्ज रखें।",
                ],
                "commuters": [
                    "जलभराव वाले अंडरपास व निचले पुलों से न गुजरें; सुरक्षित मार्ग चुनें।",
                ],
                "coordinators": [
                    "पंप, नालों और निचले इलाकों की जांच करें और पुष्टि के बाद ही अलर्ट जारी करें।",
                ],
                "sms": f"SurakshaSetu {location_name}: बाढ़ {top['level']}। जलभराव व नदी किनारे से दूर रहें।",
            },
            "mr": {
                "summary": f"{location_name}: पूर व पाणी साचण्याचा धोका {top['level']} पातळीवर आहे ({top['trigger_summary']}).",
                "residents": [
                    "घरातील निचरा मार्ग मोकळे ठेवा, मौल्यवान वस्तू उंचावर ठेवा आणि फोन चार्ज ठेवा.",
                ],
                "commuters": [
                    "पाणी साचलेले अंडरपास व नदीकाठचे रस्ते टाळा.",
                ],
                "coordinators": [
                    "पंप व सखल भागांची पाहणी करा आणि खात्री झाल्यावरच सूचना द्या.",
                ],
                "sms": f"SurakshaSetu {location_name}: पूर {top['level']}. पाणी साचलेले रस्ते व नदीकाठ टाळा.",
            },
        },
        "air_quality": {
            "en": {
                "summary": f"{location_name}: Air Quality risk is {top['level']} ({top['trigger_summary']}).",
                "residents": [
                    top["guidance"]["resident"],
                    "Avoid outdoor burning and limit heavy outdoor exertion.",
                ],
                "commuters": [
                    top["guidance"]["commuter"],
                    "Prefer enclosed transit and wear an N95 mask on dusty corridors.",
                ],
                "coordinators": [
                    top["guidance"]["coordinator"],
                    "Coordinate mask distribution and curb open waste burning.",
                ],
                "sms": f"SurakshaSetu {location_name}: AQI {top['level']}. Wear N95 outdoors; limit exertion for kids/elders.",
            },
            "hi": {
                "summary": f"{location_name}: वायु गुणवत्ता जोखिम {top['level']} स्तर पर है ({top['trigger_summary']})।",
                "residents": [
                    "बच्चों, बुजुर्गों और सांस के रोगियों को बाहर भारी व्यायाम से बचाएं; खिड़कियां बंद रखें।",
                ],
                "commuters": [
                    "भीड़भाड़ वाले मार्गों पर N95 मास्क पहनें और बंद वाहन को प्राथमिकता दें।",
                ],
                "coordinators": [
                    "खुले में कचरा जलाने पर रोक लगाएं और संवेदनशील समूहों को मास्क उपलब्ध कराएं।",
                ],
                "sms": f"SurakshaSetu {location_name}: हवा {top['level']}। बाहर N95 मास्क पहनें, घर के अंदर रहें।",
            },
            "mr": {
                "summary": f"{location_name}: हवा गुणवत्ता धोका {top['level']} पातळीवर आहे ({top['trigger_summary']}).",
                "residents": [
                    "लहान मुले, ज्येष्ठ व दम्याच्या रुग्णांनी बाहेरचा श्रम टाळावा; खिडक्या बंद ठेवाव्यात.",
                ],
                "commuters": [
                    "गर्दीच्या रस्त्यांवर N95 मास्क वापरा.",
                ],
                "coordinators": [
                    "उघड्यावर कचरा जाळणे थांबवा आणि क्षेत्रीय कर्मचाऱ्यांना मास्क द्या.",
                ],
                "sms": f"SurakshaSetu {location_name}: हवा {top['level']}. बाहेर N95 मास्क वापरा, काळजी घ्या.",
            },
        },
        "drought": {
            "en": {
                "summary": f"{location_name}: Drought & Water Stress risk is {top['level']} ({top['trigger_summary']}).",
                "residents": [
                    top["guidance"]["resident"],
                    "Prioritize safe drinking water storage and reuse greywater where safe.",
                ],
                "commuters": [
                    top["guidance"]["commuter"],
                    "Carry drinking water and report leaking public taps.",
                ],
                "coordinators": [
                    top["guidance"]["coordinator"],
                    "Review borewell levels and schedule ward tanker priorities.",
                ],
                "sms": f"SurakshaSetu {location_name}: Water Stress {top['level']}. Conserve water; check ward supply timings.",
            },
            "hi": {
                "summary": f"{location_name}: सूखा/जल संकट जोखिम {top['level']} स्तर पर है ({top['trigger_summary']})।",
                "residents": [
                    "पीने का पानी स्वच्छ ढंग से संचित करें और अनावश्यक पानी की बर्बादी रोकें।",
                ],
                "commuters": [
                    "यात्रा के दौरान पीने का पानी साथ रखें और लीकेज की सूचना दें।",
                ],
                "coordinators": [
                    "वार्ड के बोरवेल व टैंकर रोस्टर की समीक्षा करें और प्राथमिकता तय करें।",
                ],
                "sms": f"SurakshaSetu {location_name}: जल संकट {top['level']}। पानी बचाएं और सप्लाई समय जांचें।",
            },
            "mr": {
                "summary": f"{location_name}: दुष्काळ व पाणीटंचाई धोका {top['level']} पातळीवर आहे ({top['trigger_summary']}).",
                "residents": [
                    "पिण्याचे पाणी स्वच्छ साठवा, पाण्याचा अपव्यय टाळा आणि पुनर्वापर करा.",
                ],
                "commuters": [
                    "प्रवासात पिण्याचे पाणी सोबत ठेवा आणि गळतीची तक्रार नोंदवा.",
                ],
                "coordinators": [
                    "वॉर्डातील बोअरवेल व टँकर वेळापत्रकाचा आढावा घ्या.",
                ],
                "sms": f"SurakshaSetu {location_name}: पाणीटंचाई {top['level']}. पाणी जपून वापरा, वेळापत्रक तपासा.",
            },
        },
    }

    chosen = templates_by_hazard.get(top_key, templates_by_hazard["heat"])
    en_block = chosen["en"]
    hi_block = chosen["hi"]
    mr_block = chosen["mr"]

    # Attach exact numerical 'why' to each language block
    en_block = {**en_block, "why": why_text, "sms": _cap_sms(en_block["sms"])}
    hi_block = {**hi_block, "why": why_text, "sms": _cap_sms(hi_block["sms"])}
    mr_block = {**mr_block, "why": why_text, "sms": _cap_sms(mr_block["sms"])}

    confidence = "medium" if not risk_result["any_stale"] else "low"
    if overall_level == "Unavailable":
        confidence = "low"

    return {
        "plan_type": "template",
        "risk_level": overall_level,
        "hazard_levels": {k: v["level"] for k, v in hazards.items()},
        "dominant_hazard": top_key,
        "summary": en_block["summary"],
        "why": why_text,
        "actions": {
            "residents": en_block["residents"],
            "commuters": en_block["commuters"],
            "coordinators": en_block["coordinators"],
        },
        "sms": en_block["sms"],
        "confidence": confidence,
        "languages": {
            "en": en_block,
            "hi": hi_block,
            "mr": mr_block,
        },
    }


def _normalize_gemini_plan(
    raw: dict[str, Any],
    risk_result: dict[str, Any],
) -> dict[str, Any]:
    """Enforce schema invariants and lock deterministic risk levels."""
    overall_level = risk_result["overall_level"]
    hazard_levels = {k: v["level"] for k, v in risk_result["hazards"].items()}

    en_in = (raw.get("languages") or {}).get("en") or {}
    hi_in = (raw.get("languages") or {}).get("hi") or {}
    mr_in = (raw.get("languages") or {}).get("mr") or {}

    residents = list(raw.get("residents") or en_in.get("residents") or [])
    commuters = list(raw.get("commuters") or en_in.get("commuters") or [])
    coordinators = list(raw.get("coordinators") or en_in.get("coordinators") or [])
    summary = str(raw.get("summary") or en_in.get("summary") or "")
    why = str(raw.get("why") or en_in.get("why") or "")
    sms = _cap_sms(str(raw.get("sms") or en_in.get("sms") or summary))

    confidence = str(raw.get("confidence") or "medium").lower().strip()
    if confidence not in ("high", "medium", "low"):
        confidence = "medium"

    def _clean_lang(block: dict[str, Any], fallback_sms: str) -> dict[str, Any]:
        return {
            "summary": str(block.get("summary") or summary),
            "why": str(block.get("why") or why),
            "residents": list(block.get("residents") or residents),
            "commuters": list(block.get("commuters") or commuters),
            "coordinators": list(block.get("coordinators") or coordinators),
            "sms": _cap_sms(str(block.get("sms") or fallback_sms)),
        }

    return {
        "plan_type": "gemini",
        # Deterministic rule engine levels can NEVER be overridden by LLM
        "risk_level": overall_level,
        "hazard_levels": hazard_levels,
        "summary": summary,
        "why": why,
        "actions": {
            "residents": residents,
            "commuters": commuters,
            "coordinators": coordinators,
        },
        "sms": sms,
        "confidence": confidence,
        "languages": {
            "en": _clean_lang(en_in, sms),
            "hi": _clean_lang(hi_in, sms),
            "mr": _clean_lang(mr_in, sms),
        },
    }


async def _execute_tool(
    name: str,
    args: dict[str, Any],
    lat: float,
    lon: float,
    location_name: str,
    tool_state: dict[str, Any],
) -> dict[str, Any]:
    """Execute one of the 6 registered agent tools."""
    t_lat = float(args.get("lat", lat))
    t_lon = float(args.get("lon", lon))
    cache_key = make_cache_key(t_lat, t_lon)

    async def _ensure_sources() -> dict[str, SourceFetchResult]:
        if "sources" not in tool_state:
            sim_id = tool_state.get("simulation_scenario")
            if sim_id:
                _, sim_sources = build_simulated_sources(sim_id)
                tool_state["sources"] = sim_sources
            else:
                tool_state["sources"] = await fetch_all_sources(t_lat, t_lon)
        return tool_state["sources"]

    if name == "get_weather":
        sources = await _ensure_sources()
        return _summarize_forecast(sources["forecast"])

    if name == "get_air_quality":
        sources = await _ensure_sources()
        return _summarize_air_quality(sources["air_quality"])

    if name == "get_flood":
        sources = await _ensure_sources()
        return _summarize_flood(sources["flood"])

    if name == "assess_risk":
        sources = await _ensure_sources()
        risk_res = evaluate_all_risks(
            lat=t_lat,
            lon=t_lon,
            sources=sources,
            location_name=location_name,
        )
        tool_state["risk_result"] = risk_res
        return {
            "overall_level": risk_res["overall_level"],
            "any_stale": risk_res["any_stale"],
            "hazards": {
                k: {
                    "level": v["level"],
                    "available": v["available"],
                    "stale": v["stale"],
                    "trigger_summary": v["trigger_summary"],
                    "triggers": v["triggers"],
                    "data_source": v["data_source"],
                }
                for k, v in risk_res["hazards"].items()
            },
        }

    if name == "get_community_reports":
        reports = list_community_reports(cache_key, limit=10)
        tool_state["reports"] = reports
        return {"count": len(reports), "reports": reports}

    if name == "draft_action_plan":
        tool_state["drafted_raw"] = args
        return {
            "accepted": True,
            "note": "Draft captured. Deterministic risk levels will remain enforced by rule engine.",
        }

    return {"error": f"Unknown tool: {name}"}


async def _run_gemini_loop(
    client: genai.Client,
    model_name: str,
    run_id: str,
    lat: float,
    lon: float,
    location_name: str,
    tool_state: dict[str, Any],
    step_counter: list[int],
) -> dict[str, Any]:
    """Run manual tool-calling loop with the specified Gemini model."""
    tool_box = _build_tool_declarations()
    system_instruction = (
        "You are SurakshaSetu's hyperlocal community safety coordinator agent for India. "
        "Your job is to inspect live environmental telemetry, deterministic hazard risk levels, "
        "and community ground reports, then produce a clear, practical, calm action plan.\n"
        "STRICT RULES:\n"
        "1. Call get_weather, get_air_quality, get_flood, get_community_reports, and assess_risk.\n"
        "2. You can NEVER change the risk levels returned by assess_risk.\n"
        "3. Call draft_action_plan with structured JSON containing: summary, why (citing exact numbers from assess_risk), "
        "separate practical actions for residents, commuters, and coordinators, an English SMS strictly under 160 characters, "
        "confidence (high/medium/low), and full translations in English (en), Hindi (hi, Devanagari), and Marathi (mr, Devanagari) "
        "including localized <160 char SMS in each language.\n"
        "4. Never invent numbers not observed in tool outputs."
    )

    # Note: Do NOT set temperature, top_p, or top_k per user instruction.
    config = types.GenerateContentConfig(
        system_instruction=system_instruction,
        tools=[tool_box],
    )

    contents: list[types.Content] = [
        types.Content(
            role="user",
            parts=[
                types.Part.from_text(
                    text=(
                        f"Generate a coordinated community safety action plan for {location_name} "
                        f"(lat={lat}, lon={lon}). Gather telemetry, run assess_risk, check community "
                        "reports, and submit the multilingual plan via draft_action_plan."
                    )
                )
            ],
        )
    ]

    for turn in range(1, MAX_AGENT_TURNS + 1):
        step_counter[0] += 1
        append_agent_step(
            run_id=run_id,
            step_index=step_counter[0],
            step_type="model_turn",
            tool_name=model_name,
            input_data={"turn": turn},
            output_data={},
            note=f"Calling {model_name} (turn {turn})",
        )

        response = await client.aio.models.generate_content(
            model=model_name,
            contents=contents,
            config=config,
        )

        candidates = response.candidates or []
        if not candidates or not candidates[0].content:
            raise RuntimeError(f"{model_name} returned empty candidate")

        model_content = candidates[0].content
        contents.append(model_content)

        function_calls = [
            part.function_call
            for part in (model_content.parts or [])
            if part.function_call is not None
        ]

        if not function_calls:
            # Model finished without calling another tool
            if "drafted_raw" in tool_state:
                break
            # Try parsing text JSON if model emitted JSON directly
            text_out = (response.text or "").strip()
            if text_out.startswith("{"):
                tool_state["drafted_raw"] = json.loads(text_out)
                break
            raise RuntimeError(f"{model_name} ended without calling draft_action_plan")

        response_parts: list[types.Part] = []
        for fc in function_calls:
            fn_name = fc.name or ""
            fn_args = dict(fc.args or {})

            step_counter[0] += 1
            append_agent_step(
                run_id=run_id,
                step_index=step_counter[0],
                step_type="tool_call",
                tool_name=fn_name,
                input_data=fn_args,
                output_data={},
                note=f"Agent invoked {fn_name}",
            )

            result_obj = await _execute_tool(
                name=fn_name,
                args=fn_args,
                lat=lat,
                lon=lon,
                location_name=location_name,
                tool_state=tool_state,
            )

            step_counter[0] += 1
            append_agent_step(
                run_id=run_id,
                step_index=step_counter[0],
                step_type="tool_result",
                tool_name=fn_name,
                input_data={},
                output_data=result_obj,
                note=f"{fn_name} completed",
            )

            response_parts.append(
                types.Part.from_function_response(
                    name=fn_name,
                    response={"result": result_obj},
                )
            )

        contents.append(types.Content(role="user", parts=response_parts))

        if "drafted_raw" in tool_state and "risk_result" in tool_state:
            # Ensure one quick closure or immediately finalize cleanly
            break

    if "drafted_raw" not in tool_state:
        raise RuntimeError(f"{model_name} reached max turns without drafting plan")

    if "risk_result" not in tool_state:
        await _execute_tool("assess_risk", {"lat": lat, "lon": lon}, lat, lon, location_name, tool_state)

    return _normalize_gemini_plan(tool_state["drafted_raw"], tool_state["risk_result"])


async def run_agentic_plan(
    lat: float,
    lon: float,
    location_name: str,
    simulation_scenario: str | None = None,
) -> dict[str, Any]:
    """Run the full agentic workflow, falling back to secondary model then template."""
    is_simulated = bool(simulation_scenario)
    sim_label = ""
    tool_state: dict[str, Any] = {}
    if simulation_scenario:
        sc, sim_sources = build_simulated_sources(simulation_scenario)
        lat = sc.lat
        lon = sc.lon
        location_name = sc.location_name
        sim_label = sc.label
        tool_state["simulation_scenario"] = sc.id
        tool_state["sources"] = sim_sources

    cache_key = make_cache_key(lat, lon)
    run_id = create_agent_run(
        location_key=cache_key,
        location_name=location_name,
        lat=lat,
        lon=lon,
        model_used=GEMINI_MODEL,
        is_simulated=is_simulated,
        simulation_scenario=simulation_scenario or "",
    )
    step_counter = [0]

    step_counter[0] += 1
    append_agent_step(
        run_id=run_id,
        step_index=step_counter[0],
        step_type="start",
        tool_name="orchestrator",
        input_data={
            "location": location_name,
            "lat": lat,
            "lon": lon,
            "simulated": is_simulated,
            "simulation_scenario": simulation_scenario or "",
        },
        output_data={},
        note=(
            f"[SIMULATED: {sim_label}] Starting agent run (primary={GEMINI_MODEL}, fallback={GEMINI_FALLBACK_MODEL})"
            if is_simulated
            else f"Starting agent run (primary={GEMINI_MODEL}, fallback={GEMINI_FALLBACK_MODEL})"
        ),
    )

    models_to_try = [GEMINI_MODEL]
    if GEMINI_FALLBACK_MODEL and GEMINI_FALLBACK_MODEL != GEMINI_MODEL:
        models_to_try.append(GEMINI_FALLBACK_MODEL)

    plan_data: dict[str, Any] | None = None
    source_mode = "gemini"
    model_used = GEMINI_MODEL
    errors: list[str] = []

    if GEMINI_API_KEY:
        client = genai.Client(api_key=GEMINI_API_KEY)
        for candidate_model in models_to_try:
            try:
                model_used = candidate_model
                plan_data = await _run_gemini_loop(
                    client=client,
                    model_name=candidate_model,
                    run_id=run_id,
                    lat=lat,
                    lon=lon,
                    location_name=location_name,
                    tool_state=tool_state,
                    step_counter=step_counter,
                )
                break
            except Exception as exc:
                err_msg = f"{candidate_model} failed: {exc}"
                errors.append(err_msg)
                step_counter[0] += 1
                append_agent_step(
                    run_id=run_id,
                    step_index=step_counter[0],
                    step_type="error",
                    tool_name=candidate_model,
                    input_data={},
                    output_data={"error": str(exc)},
                    note=err_msg,
                )
    else:
        errors.append("GEMINI_API_KEY is not configured in .env")

    # Fallback to deterministic template if Gemini failed
    if plan_data is None:
        source_mode = "template"
        model_used = "template"
        if "risk_result" not in tool_state:
            step_counter[0] += 1
            append_agent_step(
                run_id=run_id,
                step_index=step_counter[0],
                step_type="tool_call",
                tool_name="assess_risk",
                input_data={"lat": lat, "lon": lon},
                output_data={},
                note="Template fallback invoking deterministic assess_risk",
            )
            risk_summary = await _execute_tool(
                "assess_risk", {"lat": lat, "lon": lon}, lat, lon, location_name, tool_state
            )
            step_counter[0] += 1
            append_agent_step(
                run_id=run_id,
                step_index=step_counter[0],
                step_type="tool_result",
                tool_name="assess_risk",
                input_data={},
                output_data=risk_summary,
                note="Deterministic risk assessment complete",
            )
        if "reports" not in tool_state:
            await _execute_tool(
                "get_community_reports",
                {"lat": lat, "lon": lon},
                lat,
                lon,
                location_name,
                tool_state,
            )

        plan_data = _build_template_plan(
            location_name=location_name,
            risk_result=tool_state["risk_result"],
            reports=tool_state.get("reports", []),
        )
        step_counter[0] += 1
        append_agent_step(
            run_id=run_id,
            step_index=step_counter[0],
            step_type="fallback_template",
            tool_name="template",
            input_data={"errors": errors},
            output_data={"plan_type": "template", "risk_level": plan_data["risk_level"]},
            note="Gemini unavailable; generated deterministic per-hazard template plan",
        )

    risk_result = tool_state["risk_result"]
    overall_level = risk_result["overall_level"]
    hazard_levels = {k: v["level"] for k, v in risk_result["hazards"].items()}

    step_counter[0] += 1
    append_agent_step(
        run_id=run_id,
        step_index=step_counter[0],
        step_type="final_plan",
        tool_name=source_mode,
        input_data={},
        output_data={
            "overall_level": overall_level,
            "source_mode": source_mode,
            "model_used": model_used,
            "sms_length": len(plan_data["sms"]),
        },
        note=(
            "Saved as PENDING (requires coordinator PIN approval)"
            if overall_level in ("Warning", "Severe")
            else "Saved and published (Normal/Watch)"
        ),
    )

    finalize_agent_run(
        run_id=run_id,
        source_mode=source_mode,
        model_used=model_used,
        status="completed",
        overall_level=overall_level,
        error_message="; ".join(errors),
    )

    saved_plan = save_action_plan(
        run_id=run_id,
        location_key=cache_key,
        location_name=location_name,
        lat=lat,
        lon=lon,
        overall_level=overall_level,
        hazard_levels=hazard_levels,
        plan_data=plan_data,
        source_mode=source_mode,
        model_used=model_used,
        is_simulated=is_simulated,
        simulation_scenario=simulation_scenario or "",
    )

    risk_result["simulated"] = is_simulated
    risk_result["simulation_scenario"] = simulation_scenario or ""
    risk_result["simulation_label"] = sim_label

    return {
        "plan_record": saved_plan,
        "risk": risk_result,
        "fallback_errors": errors,
        "simulated": is_simulated,
        "simulation_scenario": simulation_scenario or "",
        "simulation_label": sim_label,
    }
