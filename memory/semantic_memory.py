from __future__ import annotations

from typing import Any
from sqlalchemy.orm import Session

from config.settings import settings
from database.models import MemoryEntry


class SemanticMemory:
    """Stores reusable research knowledge and optional vector embeddings."""

    LAYER = "semantic"

    def __init__(self, db: Session):
        self.db = db
        self._model = None

    def _embedding_model(self):
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer
            except ImportError as exc:
                raise RuntimeError(
                    "Install sentence-transformers to generate semantic embeddings."
                ) from exc
            self._model = SentenceTransformer(settings.embedding_model)
        return self._model

    def embed(self, text: str) -> list[float]:
        vector = self._embedding_model().encode(text, normalize_embeddings=True)
        return vector.tolist()

    def store(
        self, key: str, content: str, metadata: dict[str, Any] | None = None,
        generate_embedding: bool = True,
    ):
        vector = self.embed(content) if generate_embedding else None
        entry = MemoryEntry(
            layer=self.LAYER,
            memory_key=key,
            content=content,
            metadata_json=metadata or {},
            embedding=vector,
        )
        self.db.add(entry)
        self.db.flush()
        return entry

    def search(self, query: str, limit: int = 10, use_vector: bool = True):
        bounded_limit = max(1, min(limit, 100))
        base = self.db.query(MemoryEntry).filter(MemoryEntry.layer == self.LAYER)

        if use_vector:
            query_vector = self.embed(query)
            return (
                base.filter(MemoryEntry.embedding.is_not(None))
                .order_by(MemoryEntry.embedding.cosine_distance(query_vector))
                .limit(bounded_limit)
                .all()
            )

        # Fallback keyword retrieval when embeddings are unavailable or not requested.
        return (
            base.filter(MemoryEntry.content.ilike(f"%{query}%"))
            .order_by(MemoryEntry.created_at.desc())
            .limit(bounded_limit)
            .all()
        )
