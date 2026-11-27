# MOSAIC — The Research Observatory

A distinctive research-observatory interface for MOSAIC: evidence constellations, research expeditions, a signal atlas, peer-review desk and field records. Built on React + TypeScript for the existing local FastAPI backend.

## Placement

Extract this package so the project looks like:

```text
MOSAIC/
├── api/
├── agents/
├── database/
├── services/
├── tests/
└── frontend/
    ├── package.json
    ├── index.html
    ├── vite.config.ts
    └── src/
```

This package does not overwrite backend files, `.env`, PostgreSQL data, or the Python virtual environment.

## Requirements

- Node.js 20.19+ or 22.12+
- Existing MOSAIC Python environment and FastAPI backend

## Configure

Copy `.env.example` to `.env` if you need a non-default API address:

```powershell
Copy-Item .env.example .env
```

Default API URL is `http://127.0.0.1:8000`.

## Run

Terminal 1 — start the existing backend from the MOSAIC root:

```powershell
cd "C:\Users\Partha\Desktop\MOSAIC"
.\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Terminal 2 — start the frontend:

```powershell
cd "C:\Users\Partha\Desktop\MOSAIC\frontend"
npm install
npm run dev
```

Open `http://127.0.0.1:5173`.

## Production build

```powershell
npm run build
npm run preview
```

## Features

- Research Observatory home with a live evidence-constellation motif and research metrics
- Research Expeditions with investigation history and new investigation form
- Evidence verification, publication reconciliation and reassessment actions
- Signal Atlas with findings explorer and filters
- Human review queue and review decision submission
- Investigation report retrieval and JSON export
- Audit activity, memory layers and system diagnostics
- Responsive desktop/tablet/mobile layout

## API integration

The API base URL is configured through `VITE_API_BASE_URL`. The client expects the current MOSAIC routes:

- `GET /health`, `/ready`, `/database/status`
- `GET/POST /investigations`
- `GET /findings`, `/findings/{id}`, `/findings/{id}/evidence`, `/findings/{id}/reviews`
- `POST /findings/{id}/review`
- `POST /investigations/{id}/verify`, `/reconcile`, `/reassess`
- `GET /investigations/{id}/report`
- `GET /memory`, `/audit-logs`, `/reference-data/counts`

The UI tolerates common `items`, `results`, and wrapped response shapes for list endpoints. If an action returns a backend validation error, the message is shown as a toast rather than pretending the operation succeeded.

## Important

The frontend does not run database initialization, migrations, resets, ingestion, or destructive operations. It uses the backend's existing API. Review decisions and evidence workflow actions are writes and are clearly initiated by the user.

MOSAIC research signals are not determinations of misconduct.


## Visual direction

The interface intentionally avoids generic SaaS dashboard styling. Its design language draws from scientific field journals, observatory instruments and editorial research publications: deep botanical-ink surfaces, mineral green accents, orbital evidence diagrams, field-note labels and a restrained typographic hierarchy.
