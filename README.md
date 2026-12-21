# SurakshaSetu

Hyperlocal community safety and emergency readiness platform for India (Delhi-NCR, North Maharashtra, and Virar). Turns live hyperlocal environmental signals into transparent, deterministic risk levels and coordinated human-in-the-loop community action.

## Architecture

- **Backend**: Python FastAPI (`app/main.py`)
- **Storage**: SQLite (`surakshasetu.db`) for caching live Open-Meteo responses with timestamps and stale-data fallback
- **Live Data Sources (Open-Meteo, no API key required)**:
  - Forecast API: temperature, apparent temperature, rain, wind speed, soil moisture, ET0 (`past_days=30`, `forecast_days=3`)
  - Air Quality API: PM2.5, PM10
  - Flood API: river discharge
- **Deterministic Risk Engine (`app/risk_engine.py`, thresholds in `app/config.py`)**:
  - Heat (simplified IMD-style prototype thresholds)
  - Air Quality (Indian CPCB PM2.5 / PM10 24h average breakpoints — prototype thresholds)
  - Flood (river discharge & heavy rain — prototype thresholds)
  - Drought / Water Stress (30-day water balance `rain - ET0` & soil moisture — prototype thresholds)
- **Frontend**: Plain HTML/CSS/JS served directly by FastAPI (no Node, no build step)

## Quick Start

```bash
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

Open `http://127.0.0.1:8000` in your browser.

## API

- `GET /api/locations` — Preset monitored locations
- `GET /api/risk?lat=<lat>&lon=<lon>` — Live (or cached stale) Open-Meteo metrics + deterministic risk assessment for Heat, Flood, Air Quality, and Drought/Water Stress.
