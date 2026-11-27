
from __future__ import annotations

import logging
from typing import Any

from sqlalchemy.orm import Session

from ingestion.clinicaltrials import fetch_trials, upsert_trials
from ingestion.pubmed import fetch_pubmed, upsert_publications

logger = logging.getLogger(__name__)


class IngestionPipeline:
    """Coordinates local ingestion from ClinicalTrials.gov and PubMed."""

    def __init__(self, db: Session):
        self.db = db

    def ingest_trials(
        self,
        query: str,
        page_size: int = 50,
        max_pages: int = 2,
    ) -> dict[str, Any]:
        records = fetch_trials(query, page_size, max_pages)
        saved = upsert_trials(self.db, records)

        return {
            "source": "ClinicalTrials.gov",
            "query": query,
            "fetched": len(records),
            "saved": saved,
        }

    def ingest_pubmed(
        self,
        query: str,
        max_records: int = 50,
    ) -> dict[str, Any]:
        records = fetch_pubmed(query, max_records)
        saved = upsert_publications(self.db, records)

        return {
            "source": "PubMed",
            "query": query,
            "fetched": len(records),
            "saved": saved,
        }

    def ingest_publications(
        self,
        query: str,
        max_records: int = 50,
    ) -> dict[str, Any]:
        """Backward-compatible method used by the existing CLI."""
        return self.ingest_pubmed(query, max_records)

    def ingest_both(
        self,
        trial_query: str,
        pubmed_query: str,
        page_size: int = 50,
        max_pages: int = 2,
        max_publications: int = 50,
    ) -> dict[str, Any]:
        """Run both source ingestions and report independent outcomes."""
        results: dict[str, Any] = {}

        try:
            results["trials"] = self.ingest_trials(
                trial_query,
                page_size,
                max_pages,
            )
        except Exception as exc:
            self.db.rollback()
            logger.exception("ClinicalTrials.gov ingestion failed")
            results["trials"] = {"error": str(exc)}

        try:
            results["pubmed"] = self.ingest_pubmed(
                pubmed_query,
                max_publications,
            )
        except Exception as exc:
            self.db.rollback()
            logger.exception("PubMed ingestion failed")
            results["pubmed"] = {"error": str(exc)}

        results["success"] = (
            "error" not in results.get("trials", {})
            and "error" not in results.get("pubmed", {})
        )

        return results
