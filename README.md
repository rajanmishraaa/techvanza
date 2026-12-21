# SurakshaSetu

Hyperlocal community safety and human-verified emergency readiness platform for India (Delhi-NCR, North Maharashtra, and Palghar/MMR). SurakshaSetu turns hyperlocal environmental signals into deterministic hazard levels and coordinated, multilingual, practical action plans while keeping humans strictly in control of critical advisories.

---

## Architecture

SurakshaSetu runs with zero frontend build step and zero Node.js dependency:

1. **Backend (`app/main.py`, Python FastAPI)**
   - Serves the mobile-first plain HTML/CSS/JS frontend (`static/`) and Service Worker (`/sw.js`).
   - Exposes REST endpoints for risk assessment, agentic planning, community ground reports, safety check-ins, simulations, and PIN-gated coordinator approvals.

2. **Deterministic Risk Engine (`app/risk_engine.py` + `app/config.py`)**
   - Evaluates **Extreme Heat**, **Flood & Waterlogging**, **Air Quality (CPCB 24h)**, and **Drought / Water Stress** into four levels (`Normal`, `Watch`, `Warning`, `Severe`, or `Unavailable` when uncached/offline).
   - **Rule-engine authority**: The LLM can never modify the risk level computed by the deterministic rule engine.
   - All thresholds are centralized in `app/config.py` and explicitly labeled as **prototype thresholds**.

3. **Agentic Action-Planning Layer (`app/agent.py`, `google-genai` SDK)**
   - Uses `GEMINI_API_KEY` from `.env`, primary `GEMINI_MODEL` (default `gemini-3.8-flash`), and fallback `GEMINI_FALLBACK_MODEL` (default `gemini-3.5-flash-lite`) without overriding `temperature`, `top_p`, or `top_k`.
   - Manual tool-calling loop with 6 tools: `get_weather`, `get_air_quality`, `get_flood`, `assess_risk`, `get_community_reports`, and `draft_action_plan`.
   - Logs every step (`model_turn`, `tool_call`, `tool_result`, `error`, `fallback_template`, `final_plan`) to SQLite (`agent_runs`, `agent_steps`).
   - Outputs structured JSON: `summary`, `why` (citing exact numbers), separate actions for `residents`, `commuters`, and `coordinators`, an SMS under 160 characters, `confidence`, and translations in **English (`en`)**, **Hindi (`hi`)**, and **Marathi (`mr`)**.
   - If Gemini is unavailable or fails, falls back to a deterministic per-hazard template labeled `"template"`.

4. **Storage & Offline Resilience (`app/db.py`, `static/sw.js`)**
   - **SQLite (`surakshasetu.db`)**: caches last-good Open-Meteo payloads (`api_cache` with timestamps and `stale` fallback), community ground reports, `"I'm safe"` / `"Need help"` check-ins, agent traces, action plans, and the coordinator audit log.
   - **Service Worker (`/sw.js`) + `localStorage`**: caches app shell, last risk snapshot, and approved alerts; shows `"Offline, last updated <timestamp>"` offline and queues reports/check-ins for automatic sync when connectivity returns.

5. **Simulation Mode (`app/simulations.py`)**
   - Four synthetic scenarios (**Delhi Heatwave**, **Delhi Severe Smog**, **North Maharashtra Drought**, **Flash Flood (Virar)**) feed Open-Meteo-shaped payloads through the exact same risk engine and agent loop.
   - Marked everywhere with **`SIMULATED DATA`** banners and stored separately (`is_simulated = 1`) from live alerts and live cache.

---

## Data Sources

- **Open-Meteo Forecast API** (no API key): `temperature_2m`, `apparent_temperature`, `rain`, `wind_speed_10m`, `soil_moisture_0_to_7cm`, `et0_fao_evapotranspiration` (`past_days=30`, `forecast_days=3`).
- **Open-Meteo Air Quality API** (no API key): `pm2_5`, `pm10` (trailing 24-hour averages evaluated against Indian CPCB breakpoints).
- **Open-Meteo Flood API / GloFAS** (no API key): daily `river_discharge` (`past_days=30`, `forecast_days=3`).
- **OpenStreetMap + Leaflet**: interactive hyperlocal map tiles.
- **Community Ground Reports & Check-ins**: resident-submitted observations (`flooded_road`, `water_shortage`, `smoke`, `heat_illness`, `other`) and safety check-ins, always marked **`UNVERIFIED`** until coordinator review.

---

## Human-in-the-Loop Design

- **No silent auto-broadcasting of emergencies**: Every `Warning` or `Severe` plan is stored as `PENDING` (`published = False`) and is hidden from the Resident view until a coordinator acts.
- **Server-checked PIN gate**: Coordinator console unlock and plan decisions (`Approve`, `Edit`, `Reject`) require `COORDINATOR_PIN` from `.env`, verified server-side with `hmac.compare_digest`.
- **Immutable Audit Log**: Every plan creation, approval, edit, or rejection records coordinator name, reason, status transition, and UTC timestamp in SQLite (`plan_audit_log`).
- **Unverified Crowd Signals**: Community reports and `"Need help"` / `"I'm safe"` check-ins are surfaced to coordinators tagged **`UNVERIFIED`** to prevent rumor-driven panic.
- **Emergency Escape Hatch**: Resident view always keeps a prominent `tel:112` emergency call link alongside 3 short role-based action steps and Web Speech read-aloud (`en-IN`, `hi-IN`, `mr-IN`).

---

## Limitations

- **Prototype Thresholds**: Heat, flood, drought, and CPCB-mapped risk bands in `app/config.py` are simplified prototype thresholds for demonstration — not official IMD, CWC, CPCB, or NDMA statutory warnings.
- **Model vs. Station Resolution**: Open-Meteo and GloFAS provide gridded model estimates; coastal or dense urban cells may have `null` GloFAS river discharge (handled transparently as rainfall-only checks without inventing numbers).
- **Offline Map Tiles**: While app shell, risk snapshots, approved alerts, and queued reports work offline via `/sw.js` and `localStorage`, uncached OpenStreetMap raster tiles require network connectivity.
- **Hackathon Scope**: PIN authentication is single-shared-secret prototype gating rather than full multi-user RBAC/OAuth, and SMS/WhatsApp sharing uses client-side copy/intent links rather than a paid telecom SMS gateway.

---

## Quick Start

```bash
pip install -r requirements.txt
cp .env.example .env
# Edit .env to set GEMINI_API_KEY and COORDINATOR_PIN
uvicorn app.main:app --reload --port 8000
```

Open `http://127.0.0.1:8000` in your browser.
