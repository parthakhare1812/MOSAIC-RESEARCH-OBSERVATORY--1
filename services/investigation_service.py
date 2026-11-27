
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import or_
from sqlalchemy.orm import Session

from database.models import Finding, Investigation, Publication, Trial
from intelligence.confidence_scorer import ConfidenceScorer
from intelligence.evidence_analyzer import EvidenceAnalyzer
from memory.memory_manager import MemoryManager
from orchestration.supervisor import MOSAICSupervisor

logger = logging.getLogger(__name__)


class InvestigationService:
    """
    Coordinates local record retrieval, agent execution,
    evidence assessment and result persistence.
    """

    def __init__(
        self,
        db: Session,
        supervisor: MOSAICSupervisor | None = None,
    ):
        self.db = db
        self.supervisor = supervisor or MOSAICSupervisor()
        self.confidence_scorer = ConfidenceScorer()
        self.evidence_analyzer = EvidenceAnalyzer()
        self.memory = MemoryManager(db)

    def _load_trials(self, query: str, limit: int) -> list[Trial]:
        base = self.db.query(Trial)
        normalized = query.strip()

        if normalized and normalized.casefold() not in {"all", "*"}:
            pattern = f"%{normalized}%"
            base = base.filter(
                or_(
                    Trial.nct_id.ilike(pattern),
                    Trial.title.ilike(pattern),
                    Trial.brief_summary.ilike(pattern),
                )
            )

        return (
            base.order_by(Trial.ingested_at.desc())
            .limit(limit)
            .all()
        )

    def _load_publications(
        self,
        query: str,
        limit: int,
    ) -> list[Publication]:
        base = self.db.query(Publication)
        normalized = query.strip()

        if normalized and normalized.casefold() not in {"all", "*"}:
            pattern = f"%{normalized}%"
            base = base.filter(
                or_(
                    Publication.title.ilike(pattern),
                    Publication.abstract.ilike(pattern),
                    Publication.pmid.ilike(pattern),
                    Publication.doi.ilike(pattern),
                )
            )

        return (
            base.order_by(Publication.ingested_at.desc())
            .limit(limit * 3)
            .all()
        )

    def run(self, query: str, limit: int = 100) -> Investigation:
        if not query or not query.strip():
            raise ValueError("Investigation query cannot be empty.")

        if not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000.")

        investigation = Investigation(
            query=query.strip(),
            status="running",
            summary="Investigation is running.",
        )

        try:
            self.db.add(investigation)
            self.db.flush()

            trials = self._load_trials(query, limit)
            publications = self._load_publications(query, limit)

            result = self.supervisor.run(
                trials=trials,
                publications=publications,
                investigation_id=str(investigation.id),
            )

            finding_count = 0

            for item in result.get("findings", []):
                raw_evidence = item.get("evidence") or {}

                if not isinstance(raw_evidence, dict):
                    raw_evidence = {}

                assessment = self.confidence_scorer.score(item)

                evidence_analysis = self.evidence_analyzer.analyze(item)

                persisted_evidence = {
                    **raw_evidence,
                    "confidence_score": assessment.score,
                    "confidence_band": assessment.band,
                    "confidence_rationale": assessment.rationale,
                    "confidence_type": "evidence_quality_heuristic",
                    "requires_human_review": True,
                    "evidence_analysis": evidence_analysis,
                }

                finding = Finding(
                    investigation_id=investigation.id,
                    agent_name=item["agent_name"],
                    category=item["category"],
                    severity=item.get("severity", "low"),
                    confidence=assessment.score,
                    title=item["title"],
                    explanation=item["explanation"],
                    nct_id=item.get("nct_id"),
                    source_url=item.get("source_url", ""),
                    evidence_summary=persisted_evidence,
                    review_status="pending",
                )

                self.db.add(finding)
                finding_count += 1

            investigation.status = "completed"
            investigation.records_examined = (
                len(trials) + len(publications)
            )

            investigation.summary = (
                f"Examined {len(trials)} trial record(s) and "
                f"{len(publications)} publication record(s); "
                f"generated {finding_count} research signal(s)."
            )

            investigation.completed_at = datetime.now(timezone.utc)

            self.memory.record_investigation(
                str(investigation.id),
                investigation.summary,
                {
                    "query": query,
                    "trial_count": len(trials),
                    "publication_count": len(publications),
                    "finding_count": finding_count,
                    "agent_errors": result.get("agent_errors", {}),
                },
            )

            self.db.commit()
            self.db.refresh(investigation)

            return investigation

        except Exception:
            self.db.rollback()
            logger.exception("MOSAIC investigation failed")
            raise


def run_investigation(
    db: Session,
    query: str,
    limit: int = 100,
) -> Investigation:
    """Convenience function used by the CLI and API."""
    return InvestigationService(db).run(query, limit)


def investigation_to_dict(
    investigation: Investigation,
) -> dict[str, Any]:
    return {
        "id": str(investigation.id),
        "query": investigation.query,
        "status": investigation.status,
        "summary": investigation.summary,
        "records_examined": investigation.records_examined,
        "created_at": (
            investigation.created_at.isoformat()
            if investigation.created_at
            else None
        ),
        "completed_at": (
            investigation.completed_at.isoformat()
            if investigation.completed_at
            else None
        ),
        "findings": [
            {
                "id": str(f.id),
                "agent_name": f.agent_name,
                "category": f.category,
                "severity": f.severity,
                "confidence": f.confidence,
                "title": f.title,
                "explanation": f.explanation,
                "nct_id": f.nct_id,
                "source_url": f.source_url,
                "evidence": f.evidence_summary,
                "review_status": f.review_status,
            }
            for f in investigation.findings
        ],
    }
