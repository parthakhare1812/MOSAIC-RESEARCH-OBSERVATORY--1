# MOSAIC frontend API contract

Base URL for local development: `http://127.0.0.1:8000`

Interactive API schema: `/docs`

## System
- `GET /` service metadata
- `GET /health` process + database connectivity
- `GET /ready` required-table readiness check
- `GET /database/status` table inventory

## Investigations
- `POST /investigations` body: `{"query":"diabetes","limit":100}`
- `GET /investigations?limit=50&offset=0`
- `GET /investigations/{investigation_id}`
- `GET /investigations/{investigation_id}/findings`
- `POST /investigations/{investigation_id}/verify`
- `POST /investigations/{investigation_id}/reconcile`
- `POST /investigations/{investigation_id}/reassess`
- `GET /investigations/{investigation_id}/report?format=json|markdown`

## Findings and review
- `GET /findings?review_status=pending&limit=50&offset=0`
- `GET /findings/{finding_id}`
- `GET /findings/{finding_id}/evidence`
- `GET /findings/{finding_id}/reviews`
- `POST /findings/{finding_id}/review`

Review request:
```json
{
  "decision": "needs_more_evidence",
  "notes": "Check alternative identifiers and additional PubMed records.",
  "reviewer": "local_user"
}
```

Allowed decisions: `confirmed`, `rejected`, `needs_more_evidence`.

## Supporting data
- `GET /memory?layer=episodic&limit=50`
- `GET /audit-logs?entity_type=finding&entity_id={finding_id}`
- `GET /reference-data/counts`

## Response conventions
- List endpoints return `{items, total, limit, offset}`.
- UUID path parameters are validated; invalid UUIDs return HTTP 422.
- Missing resources return HTTP 404.
- Validation errors return HTTP 422.
- Database unavailability returns HTTP 503.
- Reports support JSON and Markdown.
- Datetimes are ISO-8601.

## Frontend safety and interpretation
- Treat `confidence` as an evidence-quality heuristic, never a misconduct probability.
- Preserve source URLs, evidence excerpts, source IDs, review history and audit history in UI.
- Show `pending`, `confirmed`, `rejected`, and `needs_more_evidence` as review states, not truth labels.
- Clearly distinguish registry results status from publication evidence.
- Never auto-change a human review decision when verifying, reconciling or reassessing.
- Display a clear note that all signals require human interpretation and are not determinations of misconduct.
- The backend is designed for localhost use. Do not expose it to the public internet without authentication, authorization, CSRF protections where applicable, rate limits, TLS and a security review.
