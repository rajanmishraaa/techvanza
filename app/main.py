"""FastAPI application for SurakshaSetu."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.config import PRESET_LOCATIONS, PROTOTYPE_THRESHOLDS_NOTICE
from app.db import init_db, list_coordinator_reviews, record_coordinator_review
from app.open_meteo import fetch_all_sources, make_cache_key
from app.risk_engine import evaluate_all_risks

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="SurakshaSetu",
    description="Hyperlocal community safety & human-in-the-loop hazard readiness API",
    version="0.1.0",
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


def _match_preset_name(lat: float, lon: float) -> str | None:
    for loc in PRESET_LOCATIONS:
        if abs(loc.lat - lat) < 0.01 and abs(loc.lon - lon) < 0.01:
            return f"{loc.name} ({loc.region})"
    return None


@app.get("/")
async def index() -> FileResponse:
    index_path = STATIC_DIR / "index.html"
    if not index_path.exists():
        raise HTTPException(status_code=404, detail="Frontend static/index.html not found")
    return FileResponse(index_path)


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


@app.get("/api/risk")
async def get_risk(
    lat: float = Query(..., ge=-90.0, le=90.0, description="Latitude in decimal degrees"),
    lon: float = Query(..., ge=-180.0, le=180.0, description="Longitude in decimal degrees"),
    name: str | None = Query(default=None, description="Optional display name for location"),
) -> dict[str, object]:
    sources = await fetch_all_sources(lat=lat, lon=lon)
    resolved_name = name or _match_preset_name(lat, lon)
    result = evaluate_all_risks(
        lat=lat,
        lon=lon,
        sources=sources,
        location_name=resolved_name,
    )
    location_key = make_cache_key(lat, lon)
    result["recent_coordinator_reviews"] = list_coordinator_reviews(
        location_key=location_key, limit=10
    )
    return result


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
