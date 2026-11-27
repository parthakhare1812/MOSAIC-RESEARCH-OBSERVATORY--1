from __future__ import annotations

from typing import Any
from sqlalchemy.orm import Session

from database.models import MemoryEntry


class EpisodicMemory:
    """Stores past investigation episodes and their outcomes."""

    LAYER = "episodic"

    def __init__(self, db: Session):
        self.db = db

    def store(self, investigation_id: str, content: str, metadata: dict[str, Any] | None = None):
        entry = MemoryEntry(
            layer=self.LAYER,
            memory_key=str(investigation_id),
            content=content,
            metadata_json=metadata or {},
        )
        self.db.add(entry)
        self.db.flush()
        return entry

    def retrieve(self, limit: int = 50) -> list[MemoryEntry]:
        return (
            self.db.query(MemoryEntry)
            .filter(MemoryEntry.layer == self.LAYER)
            .order_by(MemoryEntry.created_at.desc())
            .limit(max(1, min(limit, 500)))
            .all()
        )
