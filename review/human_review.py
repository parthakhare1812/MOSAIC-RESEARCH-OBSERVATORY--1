from __future__ import annotations

from typing import Any
from sqlalchemy.orm import Session

from database.models import AuditLog, Finding
from memory.memory_manager import MemoryManager
from config.settings import settings


VALID_DECISIONS = {"confirmed", "rejected", "needs_more_evidence"}


class HumanReviewManager:
    """Applies human review decisions, records audit history and updates procedural memory."""

    def __init__(self, db: Session):
        self.db = db
        self.memory = MemoryManager(db)

    def requires_review(self, confidence: float) -> bool:
        # Signals above or below the threshold are still reviewable; this method
        # identifies the configured escalation boundary for the terminal/API layer.
        return confidence < settings.confidence_review_threshold

    def pending_findings(self, limit: int = 50) -> list[Finding]:
        return (
            self.db.query(Finding)
            .filter(Finding.review_status == "pending")
            .order_by(Finding.created_at.asc())
            .limit(max(1, min(limit, 500)))
            .all()
        )

    def submit_decision(
        self, finding_id: str, decision: str, notes: str = "",
        reviewer: str = "local_user",
    ) -> Finding:
        if decision not in VALID_DECISIONS:
            raise ValueError(f"Decision must be one of: {', '.join(sorted(VALID_DECISIONS))}")

        finding = self.db.get(Finding, finding_id)
        if finding is None:
            raise LookupError(f"Finding '{finding_id}' was not found.")

        previous_status = finding.review_status
        finding.review_status = decision

        try:
            self.memory.record_review(finding, decision, notes, reviewer)
            self.db.add(AuditLog(
                action="finding_reviewed",
                entity_type="finding",
                entity_id=str(finding.id),
                actor=reviewer,
                details={
                    "previous_status": previous_status,
                    "new_status": decision,
                    "notes": notes,
                },
            ))
            self.db.commit()
            self.db.refresh(finding)
            return finding
        except Exception:
            self.db.rollback()
            raise
