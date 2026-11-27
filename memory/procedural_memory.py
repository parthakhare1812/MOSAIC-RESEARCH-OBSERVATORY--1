from __future__ import annotations

from typing import Any
from sqlalchemy.orm import Session

from database.models import Finding, MemoryEntry, Review


class ProceduralMemory:
    """Stores human-reviewed procedural feedback for future agent improvement."""

    LAYER = "procedural"

    def __init__(self, db: Session):
        self.db = db

    def store_rule_feedback(
        self, agent_name: str, category: str, decision: str,
        notes: str = "", metadata: dict[str, Any] | None = None,
    ):
        if decision not in {"confirmed", "rejected", "needs_more_evidence"}:
            raise ValueError("Unsupported review decision.")
        content = (
            f"Human review for agent '{agent_name}', category '{category}': "
            f"{decision}. Reviewer notes: {notes or 'None supplied'}"
        )
        entry = MemoryEntry(
            layer=self.LAYER,
            memory_key=f"{agent_name}:{category}",
            content=content,
            metadata_json={
                **(metadata or {}),
                "agent_name": agent_name,
                "category": category,
                "decision": decision,
                "reviewer_notes": notes,
            },
        )
        self.db.add(entry)
        self.db.flush()
        return entry

    def learn_from_review(
        self, finding: Finding, decision: str, notes: str = "",
        reviewer: str = "local_user",
    ):
        review = Review(
            finding_id=finding.id,
            reviewer=reviewer,
            decision=decision,
            notes=notes,
        )
        self.db.add(review)
        entry = self.store_rule_feedback(
            finding.agent_name,
            finding.category,
            decision,
            notes,
            {"finding_id": str(finding.id), "reviewer": reviewer},
        )
        return review, entry

    def retrieve_feedback(self, agent_name: str | None = None, limit: int = 100):
        query = self.db.query(MemoryEntry).filter(MemoryEntry.layer == self.LAYER)
        if agent_name:
            query = query.filter(MemoryEntry.metadata_json["agent_name"].astext == agent_name)
        return query.order_by(MemoryEntry.created_at.desc()).limit(max(1, min(limit, 500))).all()
