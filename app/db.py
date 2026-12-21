"""SQLite cache and human-in-the-loop coordinator log storage for SurakshaSetu."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.config import DB_PATH


@dataclass(frozen=True)
class CachedPayload:
    cache_key: str
    source: str
    lat: float
    lon: float
    payload: dict[str, Any]
    fetched_at: str


def _connect(db_path: str = DB_PATH) -> sqlite3.Connection:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: str = DB_PATH) -> None:
    """Create SQLite tables if they do not exist."""
    with _connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS api_cache (
                cache_key TEXT NOT NULL,
                source TEXT NOT NULL,
                lat REAL NOT NULL,
                lon REAL NOT NULL,
                payload_json TEXT NOT NULL,
                fetched_at TEXT NOT NULL,
                PRIMARY KEY (cache_key, source)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS coordinator_reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                location_key TEXT NOT NULL,
                location_name TEXT NOT NULL,
                hazard TEXT NOT NULL,
                risk_level TEXT NOT NULL,
                action_text TEXT NOT NULL,
                decision TEXT NOT NULL,
                coordinator_note TEXT DEFAULT '',
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


def save_cached_response(
    cache_key: str,
    source: str,
    lat: float,
    lon: float,
    payload: dict[str, Any],
    fetched_at: str | None = None,
    db_path: str = DB_PATH,
) -> str:
    """Upsert the last known good API payload into SQLite and return its timestamp."""
    ts = fetched_at or datetime.now(timezone.utc).isoformat()
    payload_json = json.dumps(payload, separators=(",", ":"))
    with _connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO api_cache (cache_key, source, lat, lon, payload_json, fetched_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(cache_key, source) DO UPDATE SET
                lat = excluded.lat,
                lon = excluded.lon,
                payload_json = excluded.payload_json,
                fetched_at = excluded.fetched_at
            """,
            (cache_key, source, lat, lon, payload_json, ts),
        )
        conn.commit()
    return ts


def get_cached_response(
    cache_key: str,
    source: str,
    db_path: str = DB_PATH,
) -> CachedPayload | None:
    """Retrieve the last known good API payload from SQLite, if present."""
    with _connect(db_path) as conn:
        row = conn.execute(
            """
            SELECT cache_key, source, lat, lon, payload_json, fetched_at
            FROM api_cache
            WHERE cache_key = ? AND source = ?
            """,
            (cache_key, source),
        ).fetchone()
    if row is None:
        return None
    return CachedPayload(
        cache_key=row["cache_key"],
        source=row["source"],
        lat=row["lat"],
        lon=row["lon"],
        payload=json.loads(row["payload_json"]),
        fetched_at=row["fetched_at"],
    )


def record_coordinator_review(
    location_key: str,
    location_name: str,
    hazard: str,
    risk_level: str,
    action_text: str,
    decision: str,
    coordinator_note: str = "",
    db_path: str = DB_PATH,
) -> dict[str, Any]:
    """Persist a human coordinator's approval or hold decision."""
    ts = datetime.now(timezone.utc).isoformat()
    with _connect(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO coordinator_reviews
                (location_key, location_name, hazard, risk_level, action_text, decision, coordinator_note, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                location_key,
                location_name,
                hazard,
                risk_level,
                action_text,
                decision,
                coordinator_note.strip(),
                ts,
            ),
        )
        conn.commit()
        review_id = cursor.lastrowid
    return {
        "id": review_id,
        "location_key": location_key,
        "location_name": location_name,
        "hazard": hazard,
        "risk_level": risk_level,
        "action_text": action_text,
        "decision": decision,
        "coordinator_note": coordinator_note.strip(),
        "created_at": ts,
    }


def list_coordinator_reviews(
    location_key: str | None = None,
    limit: int = 20,
    db_path: str = DB_PATH,
) -> list[dict[str, Any]]:
    """Return recent human coordinator review decisions."""
    with _connect(db_path) as conn:
        if location_key:
            rows = conn.execute(
                """
                SELECT * FROM coordinator_reviews
                WHERE location_key = ?
                ORDER BY id DESC LIMIT ?
                """,
                (location_key, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT * FROM coordinator_reviews
                ORDER BY id DESC LIMIT ?
                """,
                (limit,),
            ).fetchall()
    return [dict(row) for row in rows]
