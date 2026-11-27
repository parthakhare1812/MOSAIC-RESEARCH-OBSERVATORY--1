from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from database.models import AuditLog, Finding, Investigation
from intelligence.confidence_scorer import ConfidenceScorer
from intelligence.evidence_analyzer import EvidenceAnalyzer

logger = logging.getLogger(__name__)


class ReassessmentService:
    """Reassess findings using latest verification and reconciliation evidence."""

    VERSION = "2.0"

    def __init__(self, db: Session):
        self.db = db
        self.scorer = ConfidenceScorer()
        self.analyzer = EvidenceAnalyzer()

    def reassess_investigation(self, investigation_id: str) -> dict[str, Any]:
        try:
            parsed_id = uuid.UUID(str(investigation_id))
        except (ValueError, TypeError, AttributeError) as exc:
            raise ValueError("Invalid investigation ID. Expected a valid UUID.") from exc

        investigation = self.db.get(Investigation, parsed_id)
        if investigation is None:
            raise LookupError("Investigation not found.")

        findings = (
            self.db.query(Finding)
            .filter(Finding.investigation_id == parsed_id)
            .order_by(Finding.created_at.asc())
            .all()
        )
        if not findings:
            return {
                "investigation_id": str(parsed_id),
                "findings_reassessed": 0,
                "results": [],
                "message": "No findings were available for reassessment.",
            }

        reassessed_at = datetime.now(timezone.utc).isoformat()
        results = []
        try:
            for finding in findings:
                original = finding.evidence_summary or {}
                if not isinstance(original, dict):
                    original = {}
                assessment_input = {
                    "source_url": finding.source_url,
                    "category": finding.category,
                    "title": finding.title,
                    "explanation": finding.explanation,
                    "nct_id": finding.nct_id,
                    "review_status": finding.review_status,
                    "evidence": original,
                }
                assessment = self.scorer.score(assessment_input)
                analysis = self.analyzer.analyze(assessment_input)

                history = original.get("reassessment_history", [])
                if not isinstance(history, list):
                    history = []
                previous_latest = original.get("latest_reassessment")
                previous_score = (
                    previous_latest.get("evidence_quality_score")
                    if isinstance(previous_latest, dict)
                    else finding.confidence
                )
                record = {
                    "reassessment_id": str(uuid.uuid4()),
                    "version": self.VERSION,
                    "reassessed_at": reassessed_at,
                    "previous_evidence_quality_score": previous_score,
                    "previous_stored_confidence": finding.confidence,
                    "evidence_quality_score": assessment.score,
                    "evidence_quality_band": assessment.band,
                    "confidence_type": "evidence_quality_heuristic",
                    "confidence_rationale": assessment.rationale,
                    "requires_human_review": True,
                    "evidence_analysis": analysis,
                    "review_status_at_reassessment": finding.review_status,
                    "evidence_basis": {
                        "verification_id": (original.get("latest_verification") or {}).get("verification_id")
                        if isinstance(original.get("latest_verification"), dict) else None,
                        "reconciliation_id": (original.get("latest_reconciliation") or {}).get("reconciliation_id")
                        if isinstance(original.get("latest_reconciliation"), dict) else None,
                        "reconciliation_disposition": (original.get("latest_reconciliation") or {}).get("disposition")
                        if isinstance(original.get("latest_reconciliation"), dict) else None,
                    },
                }
                updated = dict(original)
                updated["reassessment_history"] = [*history, record]
                updated["latest_reassessment"] = record
                finding.evidence_summary = updated

                self.db.add(AuditLog(
                    action="finding_reassessed",
                    entity_type="finding",
                    entity_id=str(finding.id),
                    actor="system",
                    details={
                        "reassessment_id": record["reassessment_id"],
                        "version": self.VERSION,
                        "previous_evidence_quality_score": previous_score,
                        "new_evidence_quality_score": assessment.score,
                        "new_evidence_quality_band": assessment.band,
                        "review_status_preserved": finding.review_status,
                        "evidence_basis": record["evidence_basis"],
                    },
                ))
                results.append({
                    "finding_id": str(finding.id),
                    "title": finding.title,
                    "previous_evidence_quality_score": previous_score,
                    "evidence_quality_score": assessment.score,
                    "evidence_quality_band": assessment.band,
                    "review_status": finding.review_status,
                    "missing_fields": analysis["missing_fields"],
                    "warning_count": len(analysis["warnings"]),
                    "evidence_basis": record["evidence_basis"],
                })
            self.db.commit()
        except Exception:
            self.db.rollback()
            logger.exception("Evidence-aware reassessment failed for %s", parsed_id)
            raise

        return {
            "investigation_id": str(parsed_id),
            "reassessment_version": self.VERSION,
            "reassessed_at": reassessed_at,
            "findings_reassessed": len(results),
            "results": results,
            "message": "Evidence-aware reassessment completed. Previous scores, review decisions and audit history were preserved.",
        }
