# MOSAIC backend completion overlay

This package is an overlay for the existing MOSAIC repository reviewed in the project source batches.

## Included
- Full FastAPI application with investigation, finding, evidence, review, verification, reconciliation, reassessment, report, memory, audit and reference-count endpoints.
- Pydantic request/response models.
- Stable pagination envelope for list endpoints.
- Optional explicit CORS origins via `MOSAIC_CORS_ORIGINS`.
- `/health` and `/ready` checks.
- Frontend API contract and safety semantics.
- Dependency compatibility pin for Click 8.1.8.

## Apply
1. Back up the source repository (not the database) before replacing files.
2. Copy `api/main.py` and `api/schemas.py` into the existing project, replacing `api/main.py`.
3. Merge `requirements-api.txt` into `requirements.txt`. Keep existing project dependencies; ensure `click==8.1.8` is pinned.
4. Copy the docs folder.
5. Do not run table reset/drop commands.
6. Do not run schema creation automatically from API startup. Existing schema and records are left untouched.

## Start
```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/docs`.

## Optional CORS
For a local frontend served from a separate origin, set only the exact development origin(s), e.g.:
```powershell
$env:MOSAIC_CORS_ORIGINS="http://localhost:5173"
```
Restart the API after setting it. CORS is not authentication.

## Important limitations before calling the backend production-ready
This API exposes the current service layer; it does not magically resolve every domain-level limitation discovered in the review. In particular:
- The current schema stores `Trial.results_posted` as a boolean, while ingestion metadata separately captures whether that value was actually known. UI and analysis must consult provenance metadata and not interpret a bare false as confirmed absence.
- The current verification service has broad external-retrieval exception handling and per-finding persistence. It needs a further transaction-boundary hardening pass before unattended batch operation.
- Current agent heuristics are useful triage signals, not adjudications. Publication matching and candidate discovery remain incomplete; absence of a match in the retrieved sample is not proof that no publication exists.
- Procedural memory is persisted but current agents do not yet use reviewer feedback as a fully validated policy-learning mechanism.
- The source review identified missing service-level integration tests. Run the existing suite and add PostgreSQL-backed integration coverage before declaring release acceptance.
- No auth layer is included. Keep this API bound to loopback (`127.0.0.1`) on a trusted machine.

This is an API/frontend-integration completion layer, not a claim that every remaining backend validation item has already passed.
