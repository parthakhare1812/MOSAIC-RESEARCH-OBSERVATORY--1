from __future__ import annotations

import os
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Query, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import func, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from config.settings import settings
from database.connection import engine, get_db
from database.database_manager import DatabaseManager
from database.models import (
    AuditLog, Evidence, Finding, Investigation, MemoryEntry, Publication,
    Review, Trial, TrialPublication,
)
from intelligence.report_generator import ReportGenerator
from memory.memory_manager import MemoryManager
from review.human_review import HumanReviewManager
from services.evidence_reconciliation_service import EvidenceReconciliationService
from services.evidence_verification_service import EvidenceVerificationService
from services.investigation_service import InvestigationService
from services.reassessment_service import ReassessmentService
from api.schemas import (
    EvidenceOut, FindingOut, InvestigationCreate, InvestigationOut,
    Paginated, ReviewCreate,
)


def _uuid(value: str, label: str) -> uuid.UUID:
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError, AttributeError) as exc:
        raise HTTPException(status_code=422, detail=f"{label} must be a valid UUID") from exc


def _page(limit: int, offset: int) -> tuple[int, int]:
    if limit < 1 or limit > 500:
        raise HTTPException(status_code=422, detail="limit must be between 1 and 500")
    if offset < 0:
        raise HTTPException(status_code=422, detail="offset cannot be negative")
    return limit, offset


def _finding_dict(row: Finding) -> dict[str, Any]:
    return {
        "id": str(row.id),
        "investigation_id": str(row.investigation_id),
        "agent_name": row.agent_name,
        "category": row.category,
        "severity": row.severity,
        "confidence": row.confidence,
        "title": row.title,
        "explanation": row.explanation,
        "nct_id": row.nct_id,
        "source_url": row.source_url,
        "evidence_summary": row.evidence_summary or {},
        "review_status": row.review_status,
        "created_at": row.created_at,
    }


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Intentionally do not create, migrate, reset, or otherwise mutate the schema at startup.
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Local clinical-trial intelligence API. Outputs are research-integrity "
        "signals for human assessment, not findings of misconduct."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# CORS is opt-in. Keep the API local unless a trusted frontend origin is explicitly configured.
_cors_origins = [
    value.strip()
    for value in os.getenv("MOSAIC_CORS_ORIGINS", "").split(",")
    if value.strip()
]
if _cors_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=_cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "Accept"],
    )


@app.exception_handler(SQLAlchemyError)
async def database_exception_handler(request, exc: SQLAlchemyError):
    return JSONResponse(
        status_code=503,
        content={"detail": "Database operation failed. Check local PostgreSQL and application logs."},
    )


@app.get("/", tags=["system"])
def root():
    return {
        "service": settings.app_name,
        "version": settings.app_version,
        "status": "running",
        "api_docs": "/docs",
        "local_only": True,
    }


@app.get("/health", tags=["system"])
def health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {
            "status": "healthy",
            "database": "connected",
            "environment": settings.environment,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail={
            "status": "unhealthy", "database": "unavailable"
        }) from exc


@app.get("/ready", tags=["system"])
def readiness(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        required = {
            "investigations", "findings", "evidence", "reviews",
            "audit_logs", "trials", "publications", "trial_publications",
            "memory_entries",
        }
        actual = set(DatabaseManager.table_names())
        missing = sorted(required - actual)
        if missing:
            raise HTTPException(status_code=503, detail={
                "status": "not_ready", "missing_tables": missing
            })
        return {"status": "ready", "database": "connected"}
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database readiness check failed") from exc


@app.get("/database/status", tags=["system"])
def database_status():
    if not DatabaseManager.check_connection():
        raise HTTPException(status_code=503, detail="Local PostgreSQL is unavailable")
    try:
        return {"connected": True, "tables": DatabaseManager.table_names()}
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Could not inspect database schema") from exc


@app.post("/investigations", response_model=InvestigationOut, status_code=status.HTTP_201_CREATED, tags=["investigations"])
def create_investigation(payload: InvestigationCreate, db: Session = Depends(get_db)):
    try:
        row = InvestigationService(db).run(payload.query, payload.limit)
        db.refresh(row)
        return row
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/investigations", response_model=Paginated, tags=["investigations"])
def list_investigations(
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    total = db.query(func.count(Investigation.id)).scalar() or 0
    rows = (
        db.query(Investigation)
        .order_by(Investigation.created_at.desc())
        .offset(offset).limit(limit).all()
    )
    return {"items": rows, "total": total, "limit": limit, "offset": offset}


@app.get("/investigations/{investigation_id}", tags=["investigations"])
def get_investigation(investigation_id: str, db: Session = Depends(get_db)):
    parsed = _uuid(investigation_id, "investigation_id")
    row = db.get(Investigation, parsed)
    if row is None:
        raise HTTPException(status_code=404, detail="Investigation not found")
    findings = (
        db.query(Finding).filter(Finding.investigation_id == parsed)
        .order_by(Finding.created_at.asc()).all()
    )
    return {
        "investigation": InvestigationOut.model_validate(row).model_dump(mode="json"),
        "findings": [_finding_dict(item) for item in findings],
        "finding_count": len(findings),
    }


@app.get("/investigations/{investigation_id}/findings", response_model=Paginated, tags=["findings"])
def list_investigation_findings(
    investigation_id: str,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    review_status: str | None = None,
    category: str | None = None,
    db: Session = Depends(get_db),
):
    parsed = _uuid(investigation_id, "investigation_id")
    if db.get(Investigation, parsed) is None:
        raise HTTPException(status_code=404, detail="Investigation not found")
    query = db.query(Finding).filter(Finding.investigation_id == parsed)
    if review_status:
        query = query.filter(Finding.review_status == review_status)
    if category:
        query = query.filter(Finding.category == category)
    total = query.count()
    rows = query.order_by(Finding.created_at.desc()).offset(offset).limit(limit).all()
    return {"items": [_finding_dict(row) for row in rows], "total": total, "limit": limit, "offset": offset}


@app.get("/findings", response_model=Paginated, tags=["findings"])
def list_findings(
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    review_status: str | None = None,
    severity: str | None = None,
    category: str | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(Finding)
    if review_status:
        query = query.filter(Finding.review_status == review_status)
    if severity:
        query = query.filter(Finding.severity == severity)
    if category:
        query = query.filter(Finding.category == category)
    total = query.count()
    rows = query.order_by(Finding.created_at.desc()).offset(offset).limit(limit).all()
    return {"items": [_finding_dict(row) for row in rows], "total": total, "limit": limit, "offset": offset}


@app.get("/findings/{finding_id}", tags=["findings"])
def get_finding(finding_id: str, db: Session = Depends(get_db)):
    parsed = _uuid(finding_id, "finding_id")
    row = db.get(Finding, parsed)
    if row is None:
        raise HTTPException(status_code=404, detail="Finding not found")
    return _finding_dict(row)


@app.get("/findings/{finding_id}/evidence", response_model=Paginated, tags=["evidence"])
def list_finding_evidence(
    finding_id: str,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    parsed = _uuid(finding_id, "finding_id")
    if db.get(Finding, parsed) is None:
        raise HTTPException(status_code=404, detail="Finding not found")
    query = db.query(Evidence).filter(Evidence.finding_id == parsed)
    total = query.count()
    rows = query.order_by(Evidence.observed_at.desc()).offset(offset).limit(limit).all()
    return {
        "items": [EvidenceOut.model_validate(row).model_dump(mode="json") for row in rows],
        "total": total, "limit": limit, "offset": offset,
    }


@app.post("/findings/{finding_id}/review", tags=["review"])
def submit_review(finding_id: str, payload: ReviewCreate, db: Session = Depends(get_db)):
    try:
        finding = HumanReviewManager(db).submit_decision(
            finding_id=finding_id,
            decision=payload.decision,
            notes=payload.notes,
            reviewer=payload.reviewer,
        )
        reviews = (
            db.query(Review).filter(Review.finding_id == finding.id)
            .order_by(Review.created_at.desc()).all()
        )
        return {
            "finding": _finding_dict(finding),
            "latest_review": {
                "id": str(reviews[0].id),
                "decision": reviews[0].decision,
                "reviewer": reviews[0].reviewer,
                "notes": reviews[0].notes,
                "created_at": reviews[0].created_at.isoformat(),
            } if reviews else None,
        }
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/findings/{finding_id}/reviews", tags=["review"])
def finding_review_history(finding_id: str, db: Session = Depends(get_db)):
    parsed = _uuid(finding_id, "finding_id")
    if db.get(Finding, parsed) is None:
        raise HTTPException(status_code=404, detail="Finding not found")
    rows = db.query(Review).filter(Review.finding_id == parsed).order_by(Review.created_at.asc()).all()
    return {"items": [{
        "id": str(r.id), "decision": r.decision, "reviewer": r.reviewer,
        "notes": r.notes, "created_at": r.created_at.isoformat(),
    } for r in rows], "total": len(rows)}


@app.post("/investigations/{investigation_id}/verify", tags=["evidence"])
def verify_investigation(investigation_id: str, max_records_per_query: int = Query(100, ge=1, le=500), db: Session = Depends(get_db)):
    _uuid(investigation_id, "investigation_id")
    try:
        return EvidenceVerificationService(db).verify_investigation(investigation_id, max_records_per_query)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/investigations/{investigation_id}/reconcile", tags=["evidence"])
def reconcile_investigation(investigation_id: str, db: Session = Depends(get_db)):
    _uuid(investigation_id, "investigation_id")
    try:
        return EvidenceReconciliationService(db).reconcile_investigation(investigation_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/investigations/{investigation_id}/reassess", tags=["intelligence"])
def reassess_investigation(investigation_id: str, db: Session = Depends(get_db)):
    _uuid(investigation_id, "investigation_id")
    try:
        return ReassessmentService(db).reassess_investigation(investigation_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/investigations/{investigation_id}/report", tags=["reports"])
def investigation_report(
    investigation_id: str,
    format: str = Query("json", pattern="^(json|markdown)$"),
    db: Session = Depends(get_db),
):
    parsed = _uuid(investigation_id, "investigation_id")
    investigation = db.get(Investigation, parsed)
    if investigation is None:
        raise HTTPException(status_code=404, detail="Investigation not found")
    findings = db.query(Finding).filter(Finding.investigation_id == parsed).order_by(Finding.created_at.asc()).all()
    finding_ids = [row.id for row in findings]
    reviews = db.query(Review).filter(Review.finding_id.in_(finding_ids)).all() if finding_ids else []
    evidence = db.query(Evidence).filter(Evidence.finding_id.in_(finding_ids)).all() if finding_ids else []
    audit = db.query(AuditLog).filter(
        AuditLog.entity_type == "investigation",
        AuditLog.entity_id == str(parsed),
    ).all()
    if finding_ids:
        audit += db.query(AuditLog).filter(
            AuditLog.entity_type == "finding",
            AuditLog.entity_id.in_([str(value) for value in finding_ids]),
        ).all()
    generator = ReportGenerator()
    report = generator.build_report(investigation, findings, reviews, audit, evidence)
    if format == "markdown":
        return Response(content=generator.to_markdown(report), media_type="text/markdown; charset=utf-8")
    return report


@app.get("/memory", tags=["memory"])
def inspect_memory(
    layer: str | None = Query(None, pattern="^(episodic|procedural|semantic)$"),
    limit: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db),
):
    try:
        entries = MemoryManager(db).inspect(layer, limit)
        if isinstance(entries, dict):
            return {
                key: [_memory_item(item) for item in value]
                for key, value in entries.items()
            }
        return {"layer": layer, "items": [_memory_item(item) for item in entries]}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


def _memory_item(item: Any) -> dict[str, Any]:
    if isinstance(item, dict):
        return item
    return {
        "id": str(getattr(item, "id", "")),
        "layer": getattr(item, "layer", None),
        "memory_key": getattr(item, "memory_key", None),
        "content": getattr(item, "content", None),
        "metadata": getattr(item, "metadata_json", {}) or {},
        "created_at": getattr(item, "created_at", None).isoformat()
        if getattr(item, "created_at", None) else None,
    }


@app.get("/audit-logs", tags=["audit"])
def list_audit_logs(
    entity_type: str | None = None,
    entity_id: str | None = None,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    query = db.query(AuditLog)
    if entity_type:
        query = query.filter(AuditLog.entity_type == entity_type)
    if entity_id:
        query = query.filter(AuditLog.entity_id == entity_id)
    total = query.count()
    rows = query.order_by(AuditLog.created_at.desc()).offset(offset).limit(limit).all()
    return {"items": [{
        "id": str(r.id), "action": r.action, "entity_type": r.entity_type,
        "entity_id": r.entity_id, "actor": r.actor, "details": r.details or {},
        "created_at": r.created_at.isoformat(),
    } for r in rows], "total": total, "limit": limit, "offset": offset}


@app.get("/reference-data/counts", tags=["reference data"])
def reference_counts(db: Session = Depends(get_db)):
    return {
        "trials": db.query(func.count(Trial.nct_id)).scalar() or 0,
        "publications": db.query(func.count(Publication.pmid)).scalar() or 0,
        "trial_publication_links": db.query(func.count(TrialPublication.id)).scalar() or 0,
    }
