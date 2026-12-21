"""FastAPI application for SurakshaSetu."""

from __future__ import annotations

import hmac
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.agent import _cap_sms, run_agentic_plan
from app.config import (
    COORDINATOR_PIN,
    PRESET_LOCATIONS,
    PROTOTYPE_THRESHOLDS_NOTICE,
)
from app.db import (
    add_community_report,
    add_safety_checkin,
    apply_coordinator_plan_decision,
    get_action_plan,
    init_db,
    list_action_plans,
    list_community_reports,
    list_coordinator_reviews,
    list_plan_audit_log,
    list_safety_checkins,
    record_coordinator_review,
)
from app.open_meteo import fetch_all_sources, make_cache_key
from app.risk_engine import evaluate_all_risks
from app.simulations import build_simulated_sources, list_simulation_scenarios

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="SurakshaSetu",
    description="Hyperlocal community safety & agentic human-in-the-loop readiness API",
    version="0.2.0",
    lifespan=lifespan,
)

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


class CoordinatorReviewIn(BaseModel):
    lat: float = Field(..., ge=-90.0, le=90.0)
    lon: float = Field(..., ge=-180.0, le=180.0)
    location_name: str = Field(..., min_length=1, max_length=120)
    hazard: Literal["heat", "flood", "air_quality", "drought", "overall"]
    risk_level: str = Field(..., min_length=1, max_length=32)
    action_text: str = Field(..., min_length=1, max_length=500)
    decision: Literal["approved", "held", "escalated"]
    coordinator_note: str = Field(default="", max_length=500)


class CommunityReportIn(BaseModel):
    lat: float = Field(..., ge=-90.0, le=90.0)
    lon: float = Field(..., ge=-180.0, le=180.0)
    location_name: str = Field(..., min_length=1, max_length=120)
    reporter_name: str = Field(..., min_length=1, max_length=80)
    reporter_role: Literal["resident", "commuter", "volunteer", "coordinator"] = "resident"
    hazard: Literal[
        "flooded_road",
        "water_shortage",
        "smoke",
        "heat_illness",
        "other",
        "heat",
        "flood",
        "air_quality",
        "drought",
        "general",
    ]
    observation: str = Field(..., min_length=3, max_length=400)
    severity_hint: Literal["low", "moderate", "urgent"] = "moderate"


class SafetyCheckinIn(BaseModel):
    lat: float = Field(..., ge=-90.0, le=90.0)
    lon: float = Field(..., ge=-180.0, le=180.0)
    location_name: str = Field(..., min_length=1, max_length=120)
    person_name: str = Field(default="Resident", min_length=1, max_length=80)
    status: Literal["safe", "need_help"]
    note: str = Field(default="", max_length=300)


class PinVerifyIn(BaseModel):
    pin: str = Field(..., min_length=1, max_length=64)


class AgentPlanRequest(BaseModel):
    lat: float = Field(..., ge=-90.0, le=90.0)
    lon: float = Field(..., ge=-180.0, le=180.0)
    name: str | None = Field(default=None, max_length=120)
    simulation_scenario: str | None = Field(default=None, max_length=64)


class PlanDecisionIn(BaseModel):
    pin: str = Field(..., min_length=1, max_length=64)
    coordinator_name: str = Field(..., min_length=1, max_length=80)
    reason: str = Field(..., min_length=2, max_length=400)
    decision: Literal["approve", "edit", "reject"]
    edited_summary: str | None = Field(default=None, max_length=600)
    edited_sms: str | None = Field(default=None, max_length=200)


def _match_preset_name(lat: float, lon: float) -> str | None:
    for loc in PRESET_LOCATIONS:
        if abs(loc.lat - lat) < 0.01 and abs(loc.lon - lon) < 0.01:
            return f"{loc.name} ({loc.region})"
    return None


def _verify_coordinator_pin(submitted_pin: str) -> None:
    if not COORDINATOR_PIN:
        raise HTTPException(
            status_code=503,
            detail="COORDINATOR_PIN is not configured on the server (.env).",
        )
    if not hmac.compare_digest(submitted_pin.strip(), COORDINATOR_PIN):
        raise HTTPException(status_code=403, detail="Invalid coordinator PIN.")


@app.get("/")
async def index() -> FileResponse:
    index_path = STATIC_DIR / "index.html"
    if not index_path.exists():
        raise HTTPException(status_code=404, detail="Frontend static/index.html not found")
    return FileResponse(index_path)


@app.get("/sw.js")
async def service_worker() -> FileResponse:
    sw_path = STATIC_DIR / "sw.js"
    if not sw_path.exists():
        raise HTTPException(status_code=404, detail="Service worker not found")
    return FileResponse(sw_path, media_type="application/javascript")


@app.post("/api/coordinator/verify")
async def verify_coordinator(body: PinVerifyIn) -> dict[str, Any]:
    _verify_coordinator_pin(body.pin)
    return {"verified": True}


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "app": "SurakshaSetu"}


@app.get("/api/locations")
async def get_locations() -> dict[str, object]:
    return {
        "prototype_thresholds_notice": PROTOTYPE_THRESHOLDS_NOTICE,
        "locations": [
            {
                "id": loc.id,
                "name": loc.name,
                "region": loc.region,
                "lat": loc.lat,
                "lon": loc.lon,
                "primary_hazards": list(loc.primary_hazards),
            }
            for loc in PRESET_LOCATIONS
        ],
    }


@app.get("/api/simulations")
async def get_simulations() -> dict[str, Any]:
    return {"scenarios": list_simulation_scenarios()}


@app.get("/api/risk")
async def get_risk(
    lat: float = Query(..., ge=-90.0, le=90.0, description="Latitude in decimal degrees"),
    lon: float = Query(..., ge=-180.0, le=180.0, description="Longitude in decimal degrees"),
    name: str | None = Query(default=None, description="Optional display name for location"),
    simulation_scenario: str | None = Query(default=None, description="Optional simulation scenario ID"),
) -> dict[str, object]:
    is_simulated = bool(simulation_scenario)
    sim_label = ""
    if simulation_scenario:
        try:
            sc, sources = build_simulated_sources(simulation_scenario)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        lat = sc.lat
        lon = sc.lon
        resolved_name = sc.location_name
        sim_label = sc.label
    else:
        sources = await fetch_all_sources(lat=lat, lon=lon)
        resolved_name = name or _match_preset_name(lat, lon)

    result = evaluate_all_risks(
        lat=lat,
        lon=lon,
        sources=sources,
        location_name=resolved_name,
    )
    location_key = make_cache_key(lat, lon)
    all_plans = list_action_plans(
        location_key=location_key,
        limit=10,
        is_simulated=is_simulated,
        simulation_scenario=simulation_scenario,
    )
    approved_plans = [
        p for p in all_plans if p["status"] in ("APPROVED", "EDITED_APPROVED") and p["published"]
    ]
    result["simulated"] = is_simulated
    result["simulation_scenario"] = simulation_scenario or ""
    result["simulation_label"] = sim_label
    result["recent_coordinator_reviews"] = list_coordinator_reviews(
        location_key=location_key, limit=10
    )
    result["recent_plans"] = all_plans
    result["approved_plans"] = approved_plans
    result["community_reports"] = list_community_reports(location_key=location_key, limit=15)
    result["safety_checkins"] = list_safety_checkins(location_key=location_key, limit=15)
    result["audit_log"] = list_plan_audit_log(
        location_key=location_key,
        limit=15,
        is_simulated=is_simulated,
        simulation_scenario=simulation_scenario,
    )
    return result


@app.post("/api/agent/plan")
async def generate_agent_plan(body: AgentPlanRequest) -> dict[str, Any]:
    resolved_name = (
        body.name
        or _match_preset_name(body.lat, body.lon)
        or f"Custom ({body.lat:.4f}, {body.lon:.4f})"
    )
    try:
        outcome = await run_agentic_plan(
            lat=body.lat,
            lon=body.lon,
            location_name=resolved_name,
            simulation_scenario=body.simulation_scenario,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return outcome


@app.get("/api/plans/approved")
async def get_approved_plans(
    lat: float | None = Query(default=None, ge=-90.0, le=90.0),
    lon: float | None = Query(default=None, ge=-180.0, le=180.0),
    limit: int = Query(default=10, ge=1, le=50),
    simulation_scenario: str | None = Query(default=None),
) -> dict[str, Any]:
    location_key = make_cache_key(lat, lon) if lat is not None and lon is not None else None
    is_sim = bool(simulation_scenario)
    plans = list_action_plans(
        location_key=location_key,
        limit=limit,
        is_simulated=is_sim,
        simulation_scenario=simulation_scenario,
    )
    approved = [
        p for p in plans if p["status"] in ("APPROVED", "EDITED_APPROVED") and p["published"]
    ]
    return {"plans": approved, "simulated": is_sim}


@app.get("/api/plans")
async def get_plans(
    lat: float | None = Query(default=None, ge=-90.0, le=90.0),
    lon: float | None = Query(default=None, ge=-180.0, le=180.0),
    limit: int = Query(default=10, ge=1, le=50),
    simulation_scenario: str | None = Query(default=None),
) -> dict[str, Any]:
    location_key = make_cache_key(lat, lon) if lat is not None and lon is not None else None
    is_sim = bool(simulation_scenario)
    return {
        "plans": list_action_plans(
            location_key=location_key,
            limit=limit,
            is_simulated=is_sim,
            simulation_scenario=simulation_scenario,
        ),
        "simulated": is_sim,
    }


@app.get("/api/plans/{plan_id}")
async def get_single_plan(plan_id: str) -> dict[str, Any]:
    plan = get_action_plan(plan_id)
    if plan is None:
        raise HTTPException(status_code=404, detail="Action plan not found")
    return {"plan_record": plan}


@app.post("/api/plans/{plan_id}/decision")
async def decide_on_plan(plan_id: str, body: PlanDecisionIn) -> dict[str, Any]:
    _verify_coordinator_pin(body.pin)
    existing = get_action_plan(plan_id)
    if existing is None:
        raise HTTPException(status_code=404, detail="Action plan not found")

    edited_fields: dict[str, Any] | None = None
    if body.decision == "edit":
        edited_fields = {}
        current_plan = existing["plan"]
        if body.edited_summary and body.edited_summary.strip():
            edited_fields["summary"] = body.edited_summary.strip()
        if body.edited_sms and body.edited_sms.strip():
            edited_fields["sms"] = _cap_sms(body.edited_sms.strip())
        # Keep English language block aligned with coordinator edits
        langs = dict(current_plan.get("languages") or {})
        if "en" in langs:
            en_block = dict(langs["en"])
            if "summary" in edited_fields:
                en_block["summary"] = edited_fields["summary"]
            if "sms" in edited_fields:
                en_block["sms"] = edited_fields["sms"]
            langs["en"] = en_block
            edited_fields["languages"] = langs

    updated = apply_coordinator_plan_decision(
        plan_id=plan_id,
        decision=body.decision,
        coordinator_name=body.coordinator_name,
        reason=body.reason,
        edited_plan=edited_fields,
    )
    return {"status": "updated", "plan_record": updated}


@app.get("/api/audit-log")
async def get_audit_log(
    lat: float | None = Query(default=None, ge=-90.0, le=90.0),
    lon: float | None = Query(default=None, ge=-180.0, le=180.0),
    limit: int = Query(default=25, ge=1, le=100),
    simulation_scenario: str | None = Query(default=None),
) -> dict[str, Any]:
    location_key = make_cache_key(lat, lon) if lat is not None and lon is not None else None
    is_sim = bool(simulation_scenario)
    return {
        "audit_log": list_plan_audit_log(
            location_key=location_key,
            limit=limit,
            is_simulated=is_sim,
            simulation_scenario=simulation_scenario,
        ),
        "simulated": is_sim,
    }


@app.post("/api/reports")
async def create_report(body: CommunityReportIn) -> dict[str, Any]:
    location_key = make_cache_key(body.lat, body.lon)
    saved = add_community_report(
        location_key=location_key,
        location_name=body.location_name,
        reporter_name=body.reporter_name,
        reporter_role=body.reporter_role,
        hazard=body.hazard,
        observation=body.observation,
        severity_hint=body.severity_hint,
    )
    return {"status": "recorded", "report": saved}


@app.get("/api/reports")
async def get_reports(
    lat: float = Query(..., ge=-90.0, le=90.0),
    lon: float = Query(..., ge=-180.0, le=180.0),
    limit: int = Query(default=15, ge=1, le=50),
) -> dict[str, Any]:
    location_key = make_cache_key(lat, lon)
    return {"reports": list_community_reports(location_key=location_key, limit=limit)}


@app.post("/api/checkins")
async def create_checkin(body: SafetyCheckinIn) -> dict[str, Any]:
    location_key = make_cache_key(body.lat, body.lon)
    saved = add_safety_checkin(
        location_key=location_key,
        location_name=body.location_name,
        person_name=body.person_name,
        status=body.status,
        note=body.note,
    )
    return {"status": "recorded", "checkin": saved}


@app.get("/api/checkins")
async def get_checkins(
    lat: float = Query(..., ge=-90.0, le=90.0),
    lon: float = Query(..., ge=-180.0, le=180.0),
    limit: int = Query(default=20, ge=1, le=50),
) -> dict[str, Any]:
    location_key = make_cache_key(lat, lon)
    return {"checkins": list_safety_checkins(location_key=location_key, limit=limit)}


@app.post("/api/reviews")
async def create_review(body: CoordinatorReviewIn) -> dict[str, object]:
    location_key = make_cache_key(body.lat, body.lon)
    saved = record_coordinator_review(
        location_key=location_key,
        location_name=body.location_name,
        hazard=body.hazard,
        risk_level=body.risk_level,
        action_text=body.action_text,
        decision=body.decision,
        coordinator_note=body.coordinator_note,
    )
    return {"status": "recorded", "review": saved}


@app.get("/api/reviews")
async def get_reviews(
    lat: float | None = Query(default=None, ge=-90.0, le=90.0),
    lon: float | None = Query(default=None, ge=-180.0, le=180.0),
    limit: int = Query(default=20, ge=1, le=100),
) -> dict[str, object]:
    location_key = (
        make_cache_key(lat, lon) if lat is not None and lon is not None else None
    )
    return {
        "reviews": list_coordinator_reviews(location_key=location_key, limit=limit)
    }
