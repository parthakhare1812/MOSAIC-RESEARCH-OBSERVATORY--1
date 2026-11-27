from __future__ import annotations

from typing import Any
from sqlalchemy.orm import Session

from database.models import MemoryEntry
from memory.episodic_memory import EpisodicMemory
from memory.procedural_memory import ProceduralMemory
from memory.semantic_memory import SemanticMemory


class MemoryManager:
    """Single entry point coordinating MOSAIC's three memory layers."""

    def __init__(self, db: Session):
        self.db = db
        self.episodic = EpisodicMemory(db)
        self.procedural = ProceduralMemory(db)
        self.semantic = SemanticMemory(db)

    def record_investigation(
        self, investigation_id: str, summary: str, metadata: dict[str, Any] | None = None
    ):
        return self.episodic.store(investigation_id, summary, metadata)

    def record_review(self, finding, decision: str, notes: str = "", reviewer: str = "local_user"):
        return self.procedural.learn_from_review(finding, decision, notes, reviewer)

    def add_knowledge(
        self, key: str, content: str, metadata: dict[str, Any] | None = None,
        generate_embedding: bool = True,
    ):
        return self.semantic.store(key, content, metadata, generate_embedding)

    def inspect(self, layer: str | None = None, limit: int = 50):
        if layer == "episodic":
            return self.episodic.retrieve(limit)
        if layer == "procedural":
            return self.procedural.retrieve_feedback(limit=limit)
        if layer == "semantic":
            return (
                self.db.query(MemoryEntry)
                .filter(MemoryEntry.layer == "semantic")
                .order_by(MemoryEntry.created_at.desc())
                .limit(max(1, min(limit, 500)))
                .all()
            )
        if layer is not None:
            raise ValueError("layer must be episodic, procedural, semantic, or None")
        return {
            "episodic": self.episodic.retrieve(limit),
            "procedural": self.procedural.retrieve_feedback(limit=limit),
            "semantic": (
                self.db.query(MemoryEntry)
                .filter(MemoryEntry.layer == "semantic")
                .order_by(MemoryEntry.created_at.desc())
                .limit(max(1, min(limit, 500)))
                .all()
            ),
        }

    def search_semantic(self, query: str, limit: int = 10, use_vector: bool = True):
        return self.semantic.search(query, limit, use_vector)
