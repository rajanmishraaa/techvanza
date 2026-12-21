"""SQLite cache, agent trace logs, community reports, and plan audit storage."""

from __future__ import annotations

import json
import sqlite3
import uuid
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


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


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
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS community_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                location_key TEXT NOT NULL,
                location_name TEXT NOT NULL,
                reporter_name TEXT NOT NULL,
                reporter_role TEXT NOT NULL,
                hazard TEXT NOT NULL,
                observation TEXT NOT NULL,
                severity_hint TEXT NOT NULL,
                verification_status TEXT NOT NULL DEFAULT 'UNVERIFIED',
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS safety_checkins (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                location_key TEXT NOT NULL,
                location_name TEXT NOT NULL,
                person_name TEXT NOT NULL,
                status TEXT NOT NULL,
                note TEXT DEFAULT '',
                verification_status TEXT NOT NULL DEFAULT 'UNVERIFIED',
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS agent_runs (
                run_id TEXT PRIMARY KEY,
                location_key TEXT NOT NULL,
                location_name TEXT NOT NULL,
                lat REAL NOT NULL,
                lon REAL NOT NULL,
                source_mode TEXT NOT NULL,
                model_used TEXT NOT NULL,
                status TEXT NOT NULL,
                overall_level TEXT NOT NULL,
                is_simulated INTEGER NOT NULL DEFAULT 0,
                simulation_scenario TEXT DEFAULT '',
                error_message TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                completed_at TEXT
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS agent_steps (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT NOT NULL,
                step_index INTEGER NOT NULL,
                step_type TEXT NOT NULL,
                tool_name TEXT DEFAULT '',
                input_json TEXT DEFAULT '{}',
                output_json TEXT DEFAULT '{}',
                note TEXT DEFAULT '',
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS action_plans (
                plan_id TEXT PRIMARY KEY,
                run_id TEXT NOT NULL,
                location_key TEXT NOT NULL,
                location_name TEXT NOT NULL,
                lat REAL NOT NULL,
                lon REAL NOT NULL,
                overall_level TEXT NOT NULL,
                hazard_levels_json TEXT NOT NULL,
                plan_json TEXT NOT NULL,
                source_mode TEXT NOT NULL,
                model_used TEXT NOT NULL,
                status TEXT NOT NULL,
                published INTEGER NOT NULL,
                coordinator_name TEXT DEFAULT '',
                coordinator_reason TEXT DEFAULT '',
                is_simulated INTEGER NOT NULL DEFAULT 0,
                simulation_scenario TEXT DEFAULT '',
                reviewed_at TEXT,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS plan_audit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                plan_id TEXT NOT NULL,
                location_key TEXT NOT NULL,
                action TEXT NOT NULL,
                coordinator_name TEXT NOT NULL,
                reason TEXT NOT NULL,
                previous_status TEXT NOT NULL,
                new_status TEXT NOT NULL,
                is_simulated INTEGER NOT NULL DEFAULT 0,
                simulation_scenario TEXT DEFAULT '',
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()
        # Safe migrations for existing SQLite databases
        _ensure_column(conn, "community_reports", "verification_status", "TEXT NOT NULL DEFAULT 'UNVERIFIED'")
        for tbl in ("agent_runs", "action_plans", "plan_audit_log"):
            _ensure_column(conn, tbl, "is_simulated", "INTEGER NOT NULL DEFAULT 0")
            _ensure_column(conn, tbl, "simulation_scenario", "TEXT DEFAULT ''")
        conn.commit()


def _ensure_column(conn: sqlite3.Connection, table: str, column: str, ddl_type: str) -> None:
    cols = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    if column not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {ddl_type}")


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
    ts = fetched_at or _utc_now()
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
    ts = _utc_now()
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
                "SELECT * FROM coordinator_reviews WHERE location_key = ? ORDER BY id DESC LIMIT ?",
                (location_key, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM coordinator_reviews ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
    return [dict(row) for row in rows]


# ---------------------------------------------------------------------------
# Community Ground Reports
# ---------------------------------------------------------------------------

def add_community_report(
    location_key: str,
    location_name: str,
    reporter_name: str,
    reporter_role: str,
    hazard: str,
    observation: str,
    severity_hint: str = "moderate",
    db_path: str = DB_PATH,
) -> dict[str, Any]:
    ts = _utc_now()
    with _connect(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO community_reports
                (location_key, location_name, reporter_name, reporter_role, hazard, observation, severity_hint, verification_status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'UNVERIFIED', ?)
            """,
            (
                location_key,
                location_name,
                reporter_name.strip(),
                reporter_role,
                hazard,
                observation.strip(),
                severity_hint,
                ts,
            ),
        )
        conn.commit()
        report_id = cur.lastrowid
    return {
        "id": report_id,
        "location_key": location_key,
        "location_name": location_name,
        "reporter_name": reporter_name.strip(),
        "reporter_role": reporter_role,
        "hazard": hazard,
        "observation": observation.strip(),
        "severity_hint": severity_hint,
        "verification_status": "UNVERIFIED",
        "created_at": ts,
    }


def list_community_reports(
    location_key: str,
    limit: int = 15,
    db_path: str = DB_PATH,
) -> list[dict[str, Any]]:
    with _connect(db_path) as conn:
        rows = conn.execute(
            """
            SELECT * FROM community_reports
            WHERE location_key = ?
            ORDER BY id DESC LIMIT ?
            """,
            (location_key, limit),
        ).fetchall()
    return [dict(row) for row in rows]


def add_safety_checkin(
    location_key: str,
    location_name: str,
    person_name: str,
    status: str,
    note: str = "",
    db_path: str = DB_PATH,
) -> dict[str, Any]:
    ts = _utc_now()
    with _connect(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO safety_checkins
                (location_key, location_name, person_name, status, note, verification_status, created_at)
            VALUES (?, ?, ?, ?, ?, 'UNVERIFIED', ?)
            """,
            (
                location_key,
                location_name,
                person_name.strip() or "Resident",
                status,
                note.strip(),
                ts,
            ),
        )
        conn.commit()
        checkin_id = cur.lastrowid
    return {
        "id": checkin_id,
        "location_key": location_key,
        "location_name": location_name,
        "person_name": person_name.strip() or "Resident",
        "status": status,
        "note": note.strip(),
        "verification_status": "UNVERIFIED",
        "created_at": ts,
    }


def list_safety_checkins(
    location_key: str,
    limit: int = 20,
    db_path: str = DB_PATH,
) -> list[dict[str, Any]]:
    with _connect(db_path) as conn:
        rows = conn.execute(
            """
            SELECT * FROM safety_checkins
            WHERE location_key = ?
            ORDER BY id DESC LIMIT ?
            """,
            (location_key, limit),
        ).fetchall()
    return [dict(row) for row in rows]


# ---------------------------------------------------------------------------
# Agent Trace & Action Plan Persistence
# ---------------------------------------------------------------------------

def create_agent_run(
    location_key: str,
    location_name: str,
    lat: float,
    lon: float,
    model_used: str,
    is_simulated: bool = False,
    simulation_scenario: str = "",
    db_path: str = DB_PATH,
) -> str:
    run_id = uuid.uuid4().hex[:12]
    ts = _utc_now()
    with _connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO agent_runs
                (run_id, location_key, location_name, lat, lon, source_mode, model_used, status, overall_level, is_simulated, simulation_scenario, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                run_id,
                location_key,
                location_name,
                lat,
                lon,
                "gemini",
                model_used,
                "running",
                "Pending",
                1 if is_simulated else 0,
                simulation_scenario,
                ts,
            ),
        )
        conn.commit()
    return run_id


def append_agent_step(
    run_id: str,
    step_index: int,
    step_type: str,
    tool_name: str = "",
    input_data: Any = None,
    output_data: Any = None,
    note: str = "",
    db_path: str = DB_PATH,
) -> None:
    ts = _utc_now()
    in_json = json.dumps(input_data if input_data is not None else {}, default=str)
    out_json = json.dumps(output_data if output_data is not None else {}, default=str)
    with _connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO agent_steps
                (run_id, step_index, step_type, tool_name, input_json, output_json, note, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (run_id, step_index, step_type, tool_name, in_json, out_json, note, ts),
        )
        conn.commit()


def finalize_agent_run(
    run_id: str,
    source_mode: str,
    model_used: str,
    status: str,
    overall_level: str,
    error_message: str = "",
    db_path: str = DB_PATH,
) -> None:
    ts = _utc_now()
    with _connect(db_path) as conn:
        conn.execute(
            """
            UPDATE agent_runs
            SET source_mode = ?, model_used = ?, status = ?, overall_level = ?,
                error_message = ?, completed_at = ?
            WHERE run_id = ?
            """,
            (source_mode, model_used, status, overall_level, error_message, ts, run_id),
        )
        conn.commit()


def get_agent_trace(run_id: str, db_path: str = DB_PATH) -> list[dict[str, Any]]:
    with _connect(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM agent_steps WHERE run_id = ? ORDER BY step_index ASC, id ASC",
            (run_id,),
        ).fetchall()
    steps = []
    for row in rows:
        item = dict(row)
        item["input"] = json.loads(item.pop("input_json") or "{}")
        item["output"] = json.loads(item.pop("output_json") or "{}")
        steps.append(item)
    return steps


def save_action_plan(
    run_id: str,
    location_key: str,
    location_name: str,
    lat: float,
    lon: float,
    overall_level: str,
    hazard_levels: dict[str, str],
    plan_data: dict[str, Any],
    source_mode: str,
    model_used: str,
    is_simulated: bool = False,
    simulation_scenario: str = "",
    db_path: str = DB_PATH,
) -> dict[str, Any]:
    """Save generated plan; Warning and Severe plans MUST start PENDING and unpublished."""
    plan_id = f"plan_{uuid.uuid4().hex[:10]}"
    ts = _utc_now()
    sim_flag = 1 if is_simulated else 0
    requires_gate = overall_level in ("Warning", "Severe")
    status = "PENDING" if requires_gate else "PUBLISHED"
    published = 0 if requires_gate else 1
    audit_action = "CREATED_PENDING" if requires_gate else "AUTO_PUBLISHED"
    prefix = f"[SIMULATED:{simulation_scenario}] " if is_simulated else ""
    audit_reason = (
        f"{prefix}Deterministic rule engine set {overall_level}; held PENDING for coordinator sign-off."
        if requires_gate
        else f"{prefix}Deterministic rule engine set {overall_level}; routine advisory published."
    )

    with _connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO action_plans
                (plan_id, run_id, location_key, location_name, lat, lon, overall_level,
                 hazard_levels_json, plan_json, source_mode, model_used, status, published,
                 is_simulated, simulation_scenario, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                plan_id,
                run_id,
                location_key,
                location_name,
                lat,
                lon,
                overall_level,
                json.dumps(hazard_levels),
                json.dumps(plan_data),
                source_mode,
                model_used,
                status,
                published,
                sim_flag,
                simulation_scenario,
                ts,
            ),
        )
        conn.execute(
            """
            INSERT INTO plan_audit_log
                (plan_id, location_key, action, coordinator_name, reason, previous_status, new_status,
                 is_simulated, simulation_scenario, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                plan_id,
                location_key,
                audit_action,
                "system",
                audit_reason,
                "NEW",
                status,
                sim_flag,
                simulation_scenario,
                ts,
            ),
        )
        conn.commit()
    return get_action_plan(plan_id, db_path=db_path)  # type: ignore[return-value]


def _hydrate_plan_row(row: sqlite3.Row, db_path: str = DB_PATH) -> dict[str, Any]:
    item = dict(row)
    item["hazard_levels"] = json.loads(item.pop("hazard_levels_json") or "{}")
    item["plan"] = json.loads(item.pop("plan_json") or "{}")
    item["published"] = bool(item["published"])
    item["is_simulated"] = bool(item.get("is_simulated", 0))
    item["trace"] = get_agent_trace(item["run_id"], db_path=db_path)
    return item


def get_action_plan(plan_id: str, db_path: str = DB_PATH) -> dict[str, Any] | None:
    with _connect(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM action_plans WHERE plan_id = ?",
            (plan_id,),
        ).fetchone()
    if row is None:
        return None
    hydrated = _hydrate_plan_row(row, db_path=db_path)
    hydrated["audit_log"] = list_plan_audit_log(
        plan_id=plan_id,
        is_simulated=hydrated["is_simulated"],
        db_path=db_path,
    )
    return hydrated


def list_action_plans(
    location_key: str | None = None,
    limit: int = 10,
    is_simulated: bool = False,
    simulation_scenario: str | None = None,
    db_path: str = DB_PATH,
) -> list[dict[str, Any]]:
    sim_flag = 1 if is_simulated else 0
    with _connect(db_path) as conn:
        if is_simulated and simulation_scenario:
            rows = conn.execute(
                "SELECT * FROM action_plans WHERE is_simulated = 1 AND simulation_scenario = ? ORDER BY created_at DESC LIMIT ?",
                (simulation_scenario, limit),
            ).fetchall()
        elif location_key:
            rows = conn.execute(
                "SELECT * FROM action_plans WHERE location_key = ? AND is_simulated = ? ORDER BY created_at DESC LIMIT ?",
                (location_key, sim_flag, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM action_plans WHERE is_simulated = ? ORDER BY created_at DESC LIMIT ?",
                (sim_flag, limit),
            ).fetchall()
    return [_hydrate_plan_row(r, db_path=db_path) for r in rows]


def apply_coordinator_plan_decision(
    plan_id: str,
    decision: str,
    coordinator_name: str,
    reason: str,
    edited_plan: dict[str, Any] | None = None,
    db_path: str = DB_PATH,
) -> dict[str, Any] | None:
    """Approve, edit-and-approve, or reject a plan with mandatory audit logging."""
    existing = get_action_plan(plan_id, db_path=db_path)
    if existing is None:
        return None

    ts = _utc_now()
    prev_status = existing["status"]
    plan_to_save = existing["plan"]
    sim_flag = 1 if existing.get("is_simulated") else 0
    sim_scenario = existing.get("simulation_scenario", "")

    if decision == "approve":
        new_status = "APPROVED"
        published = 1
        audit_action = "APPROVED"
    elif decision == "edit":
        new_status = "EDITED_APPROVED"
        published = 1
        audit_action = "EDITED_APPROVED"
        if edited_plan:
            plan_to_save = {**plan_to_save, **edited_plan}
    elif decision == "reject":
        new_status = "REJECTED"
        published = 0
        audit_action = "REJECTED"
    else:
        raise ValueError(f"Unsupported coordinator decision: {decision}")

    with _connect(db_path) as conn:
        conn.execute(
            """
            UPDATE action_plans
            SET status = ?, published = ?, plan_json = ?, coordinator_name = ?,
                coordinator_reason = ?, reviewed_at = ?
            WHERE plan_id = ?
            """,
            (
                new_status,
                published,
                json.dumps(plan_to_save),
                coordinator_name.strip(),
                reason.strip(),
                ts,
                plan_id,
            ),
        )
        conn.execute(
            """
            INSERT INTO plan_audit_log
                (plan_id, location_key, action, coordinator_name, reason, previous_status, new_status,
                 is_simulated, simulation_scenario, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                plan_id,
                existing["location_key"],
                audit_action,
                coordinator_name.strip(),
                reason.strip(),
                prev_status,
                new_status,
                sim_flag,
                sim_scenario,
                ts,
            ),
        )
        conn.commit()
    return get_action_plan(plan_id, db_path=db_path)


def list_plan_audit_log(
    plan_id: str | None = None,
    location_key: str | None = None,
    limit: int = 30,
    is_simulated: bool = False,
    simulation_scenario: str | None = None,
    db_path: str = DB_PATH,
) -> list[dict[str, Any]]:
    sim_flag = 1 if is_simulated else 0
    with _connect(db_path) as conn:
        if plan_id:
            rows = conn.execute(
                "SELECT * FROM plan_audit_log WHERE plan_id = ? ORDER BY id DESC LIMIT ?",
                (plan_id, limit),
            ).fetchall()
        elif is_simulated and simulation_scenario:
            rows = conn.execute(
                "SELECT * FROM plan_audit_log WHERE is_simulated = 1 AND simulation_scenario = ? ORDER BY id DESC LIMIT ?",
                (simulation_scenario, limit),
            ).fetchall()
        elif location_key:
            rows = conn.execute(
                "SELECT * FROM plan_audit_log WHERE location_key = ? AND is_simulated = ? ORDER BY id DESC LIMIT ?",
                (location_key, sim_flag, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM plan_audit_log WHERE is_simulated = ? ORDER BY id DESC LIMIT ?",
                (sim_flag, limit),
            ).fetchall()
    return [dict(row) for row in rows]
