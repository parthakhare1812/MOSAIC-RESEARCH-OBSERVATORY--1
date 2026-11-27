from __future__ import annotations

import logging
import re
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from database.models import (
    AuditLog,
    Evidence,
    Finding,
    Investigation,
    Trial,
    TrialPublication,
)
from ingestion.clinicaltrials import fetch_trial_by_nct, upsert_trials
from ingestion.pubmed import fetch_pubmed_queries, upsert_publications
from matching.publication_matcher import PublicationMatcher

logger = logging.getLogger(__name__)

NCT_PATTERN = re.compile(r"^NCT\d{8}$", re.IGNORECASE)


class EvidenceVerificationService:
    """
    Refresh registry records and search PubMed for existing findings.

    Verification observations are appended to Evidence records and to
    Finding.evidence_summary. Existing reassessment history and human
    review decisions are preserved.
    """

    VERSION = "1.1"
    MAX_QUERIES_PER_FINDING = 4
    DEFAULT_MAX_RECORDS_PER_QUERY = 50

    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def _now() -> datetime:
        return datetime.now(timezone.utc)

    @staticmethod
    def _iso_now() -> str:
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _safe_text(value: Any, limit: int = 500) -> str:
        if value is None:
            return ""
        return str(value).strip()[:limit]

    @staticmethod
    def _quote_pubmed_phrase(value: str) -> str:
        cleaned = re.sub(r"\s+", " ", (value or "")).strip()
        cleaned = cleaned.replace('"', "")
        return f'"{cleaned}"'

    def _get_trial(self, nct_id: str) -> Trial | None:
        return self.db.get(Trial, nct_id.upper())

    def _build_pubmed_queries(self, trial: Trial) -> list[str]:
        """
        Generate a bounded set of targeted searches.

        These searches are discovery strategies, not an exhaustive literature
        search. Each exact query is retained in verification history.
        """
        queries: list[str] = []

        nct_id = (trial.nct_id or "").strip().upper()
        if NCT_PATTERN.fullmatch(nct_id):
            queries.append(f'"{nct_id}"[All Fields]')

        title = self._safe_text(trial.title, 250)
        if len(title) >= 15:
            queries.append(f'{self._quote_pubmed_phrase(title)}[Title]')

        sponsor = ""
        if trial.sponsor:
            sponsor = self._safe_text(trial.sponsor.name, 150)

        interventions = [
            self._safe_text(item, 100)
            for item in (trial.interventions or [])
            if self._safe_text(item, 100)
        ]

        if sponsor and title:
            queries.append(
                f'{self._quote_pubmed_phrase(sponsor)}[Affiliation] '
                f'AND {self._quote_pubmed_phrase(title)}[Title/Abstract]'
            )

        if title and interventions:
            queries.append(
                f'{self._quote_pubmed_phrase(title)}[Title/Abstract] '
                f'AND {self._quote_pubmed_phrase(interventions[0])}[Title/Abstract]'
            )

        return list(dict.fromkeys(queries))[:self.MAX_QUERIES_PER_FINDING]

    def _save_evidence(
        self,
        finding: Finding,
        source_type: str,
        source_id: str,
        source_url: str,
        excerpt: str,
        metadata: dict[str, Any],
        observed_at: datetime,
    ) -> Evidence:
        record = Evidence(
            finding_id=finding.id,
            source_type=source_type,
            source_id=source_id or "",
            source_url=source_url or "",
            excerpt=excerpt or "",
            metadata_json=metadata,
            observed_at=observed_at,
        )
        self.db.add(record)
        return record

    def _append_verification_history(
        self,
        finding: Finding,
        record: dict[str, Any],
    ) -> None:
        existing = finding.evidence_summary or {}
        if not isinstance(existing, dict):
            existing = {"previous_evidence_summary": str(existing)}

        updated = dict(existing)
        history = updated.get("verification_history", [])
        if not isinstance(history, list):
            history = []

        history = [*history, record]
        updated["verification_history"] = history
        updated["latest_verification"] = record
        finding.evidence_summary = updated

    def _verify_registry(
        self,
        finding: Finding,
        verification_id: str,
    ) -> dict[str, Any]:
        nct_id = (finding.nct_id or "").strip().upper()

        if not NCT_PATTERN.fullmatch(nct_id):
            return {
                "attempted": False,
                "status": "not_applicable",
                "reason": "Finding does not contain a valid NCT identifier.",
            }

        retrieved_at = self._now()

        try:
            record = fetch_trial_by_nct(nct_id)
            upsert_trials(self.db, [record])

            metadata = (
                record.get("raw_record", {}).get("_mosaic_metadata", {})
            )
            results_status_known = bool(
                metadata.get("results_status_known", False)
            )
            observed_results_posted = metadata.get(
                "results_posted_observed"
            )

            self._save_evidence(
                finding=finding,
                source_type="clinicaltrials_registry_verification",
                source_id=nct_id,
                source_url=record.get("source_url", ""),
                excerpt=(
                    f"Registry status: {record.get('overall_status', 'UNKNOWN')}. "
                    f"Results-posted field observed: {results_status_known}. "
                    f"Results-posted value: {observed_results_posted}."
                ),
                metadata={
                    "verification_id": verification_id,
                    "registry": "ClinicalTrials.gov",
                    "nct_id": nct_id,
                    "retrieved_at": retrieved_at.isoformat(),
                    "registry_updated_at": record.get("source_updated_at", ""),
                    "overall_status": record.get("overall_status", "UNKNOWN"),
                    "results_status_known": results_status_known,
                    "results_posted_observed": observed_results_posted,
                    "title": record.get("title", ""),
                    "source_url": record.get("source_url", ""),
                    "interpretation": (
                        "The registry results indicator was observed."
                        if results_status_known
                        else (
                            "The registry response did not contain the "
                            "results indicator; its status is unknown."
                        )
                    ),
                },
                observed_at=retrieved_at,
            )

            return {
                "attempted": True,
                "status": "retrieved",
                "nct_id": nct_id,
                "retrieved_at": retrieved_at.isoformat(),
                "registry_updated_at": record.get("source_updated_at", ""),
                "overall_status": record.get("overall_status", "UNKNOWN"),
                "results_status_known": results_status_known,
                "results_posted_observed": observed_results_posted,
                "source_url": record.get("source_url", ""),
            }

        except Exception as exc:
            logger.exception("Registry verification failed for %s", nct_id)

            self._save_evidence(
                finding=finding,
                source_type="clinicaltrials_registry_verification_error",
                source_id=nct_id,
                source_url=f"https://clinicaltrials.gov/study/{nct_id}",
                excerpt=f"Registry retrieval failed: {type(exc).__name__}",
                metadata={
                    "verification_id": verification_id,
                    "nct_id": nct_id,
                    "retrieved_at": retrieved_at.isoformat(),
                    "error_type": type(exc).__name__,
                    "error_message": str(exc)[:1000],
                    "verification_status": "failed",
                },
                observed_at=retrieved_at,
            )

            return {
                "attempted": True,
                "status": "failed",
                "nct_id": nct_id,
                "error_type": type(exc).__name__,
                "error": str(exc)[:1000],
            }

    def _verify_publications(
        self,
        finding: Finding,
        trial: Trial,
        verification_id: str,
        max_records_per_query: int,
    ) -> dict[str, Any]:
        queries = self._build_pubmed_queries(trial)

        if not queries:
            return {
                "status": "not_attempted",
                "reason": "No usable trial metadata was available to build searches.",
                "query_runs": [],
                "publications_found": 0,
            }

        search_started_at = self._now()

        try:
            search_result = fetch_pubmed_queries(
                queries,
                max_records_per_query=max_records_per_query,
            )

            # fetch_pubmed_queries returns normalized dictionaries, not ORM
            # Publication objects. Keep dictionary access consistent below.
            publications = search_result.get("publications", [])
            if not isinstance(publications, list):
                raise TypeError(
                    "PubMed search result 'publications' must be a list."
                )

            normalized_publications: list[dict[str, Any]] = []
            for item in publications:
                if isinstance(item, dict):
                    normalized_publications.append(item)
                else:
                    raise TypeError(
                        "Expected each PubMed publication to be a dictionary; "
                        f"received {type(item).__name__}."
                    )

            if normalized_publications:
                upsert_publications(self.db, normalized_publications)

            matching_result = PublicationMatcher(self.db).match_all()
            query_runs = search_result.get("query_runs", [])

            for index, query_run in enumerate(query_runs, start=1):
                query = query_run.get("query", "")
                query_retrieved_at = query_run.get("retrieved_at")

                self._save_evidence(
                    finding=finding,
                    source_type="pubmed_search",
                    source_id=f"{verification_id}:query:{index}",
                    source_url="https://pubmed.ncbi.nlm.nih.gov/",
                    excerpt=(
                        f"PubMed query returned "
                        f"{query_run.get('fetched_record_count', 0)} "
                        f"fetched records."
                    ),
                    metadata={
                        "verification_id": verification_id,
                        "query": query,
                        "retrieved_at": query_retrieved_at,
                        "reported_result_count": query_run.get(
                            "reported_result_count", 0
                        ),
                        "returned_pmid_count": query_run.get(
                            "returned_pmid_count", 0
                        ),
                        "fetched_record_count": query_run.get(
                            "fetched_record_count", 0
                        ),
                        "pmids": query_run.get("pmids", []),
                        "source": "PubMed E-utilities",
                    },
                    observed_at=search_started_at,
                )

            linked_rows = (
                self.db.query(TrialPublication)
                .filter(TrialPublication.nct_id == trial.nct_id)
                .all()
            )

            linked_pmids = {
                str(row.pmid): {
                    "match_method": row.match_method,
                    "match_confidence": row.match_confidence,
                    "verified": row.verified,
                }
                for row in linked_rows
            }

            publication_map = {
                str(publication.get("pmid")): publication
                for publication in normalized_publications
                if publication.get("pmid")
            }

            newly_fetched_linked_pmids = 0

            for pmid, publication in publication_map.items():
                match = linked_pmids.get(pmid)
                if match is not None:
                    newly_fetched_linked_pmids += 1

                raw_record = publication.get("raw_record") or {}
                if not isinstance(raw_record, dict):
                    raw_record = {}

                self._save_evidence(
                    finding=finding,
                    source_type="pubmed_publication_candidate",
                    source_id=pmid,
                    source_url=publication.get("source_url", ""),
                    excerpt=(
                        f"Title: {publication.get('title', '')}\n"
                        f"Abstract: {str(publication.get('abstract', '') or '')[:3000]}"
                    ),
                    metadata={
                        "verification_id": verification_id,
                        "pmid": pmid,
                        "doi": publication.get("doi", ""),
                        "publication_date": publication.get(
                            "publication_date", ""
                        ),
                        "journal": publication.get("journal", ""),
                        "authors": publication.get("authors", []),
                        "trial_ids_mentioned": publication.get(
                            "trial_ids_mentioned", []
                        ),
                        "matched_to_current_trial": match is not None,
                        "match_method": (
                            match.get("match_method") if match else None
                        ),
                        "match_confidence": (
                            match.get("match_confidence") if match else None
                        ),
                        "match_verified": (
                            match.get("verified") if match else False
                        ),
                        "search_provenance": raw_record.get(
                            "_mosaic_search_provenance", {}
                        ),
                    },
                    observed_at=search_started_at,
                )

            return {
                "status": "completed",
                "queries_executed": queries,
                "query_runs": query_runs,
                "publications_found": len(normalized_publications),
                "linked_publications": newly_fetched_linked_pmids,
                "previously_linked_publications_total": len(linked_pmids),
                "matching_result": matching_result,
                "search_started_at": search_started_at.isoformat(),
                "search_completed_at": search_result.get(
                    "search_completed_at"
                ),
                "interpretation": (
                    "Search results are limited to the queries and retrieval "
                    "limits recorded here. No result is not proof that no "
                    "publication exists."
                ),
            }

        except Exception as exc:
            logger.exception(
                "PubMed verification failed for finding %s",
                finding.id,
            )

            self._save_evidence(
                finding=finding,
                source_type="pubmed_verification_error",
                source_id=trial.nct_id,
                source_url="https://pubmed.ncbi.nlm.nih.gov/",
                excerpt=f"PubMed verification failed: {type(exc).__name__}",
                metadata={
                    "verification_id": verification_id,
                    "queries_attempted": queries,
                    "error_type": type(exc).__name__,
                    "error_message": str(exc)[:1000],
                    "verification_status": "failed",
                },
                observed_at=search_started_at,
            )

            return {
                "status": "failed",
                "queries_attempted": queries,
                "error_type": type(exc).__name__,
                "error": str(exc)[:1000],
            }

    def verify_investigation(
        self,
        investigation_id: str,
        max_records_per_query: int = DEFAULT_MAX_RECORDS_PER_QUERY,
    ) -> dict[str, Any]:
        """Verify all NCT-linked findings in one investigation."""
        try:
            parsed_id = uuid.UUID(str(investigation_id))
        except (ValueError, TypeError, AttributeError) as exc:
            raise ValueError(
                "Invalid investigation ID. Expected a valid UUID."
            ) from exc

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
                "findings_examined": 0,
                "findings_verified": 0,
                "findings_partially_verified": 0,
                "findings_incomplete_or_skipped": 0,
                "results": [],
                "message": "No findings were available for verification.",
            }

        if not 1 <= max_records_per_query <= 500:
            raise ValueError(
                "max_records_per_query must be between 1 and 500."
            )

        results: list[dict[str, Any]] = []

        for finding in findings:
            verification_id = str(uuid.uuid4())
            started_at = self._iso_now()

            result: dict[str, Any] = {
                "finding_id": str(finding.id),
                "title": finding.title,
                "nct_id": finding.nct_id,
                "verification_id": verification_id,
                "started_at": started_at,
                "review_status_preserved": finding.review_status,
            }

            if not finding.nct_id:
                result["status"] = "skipped"
                result["reason"] = "Finding has no NCT identifier."
                result["registry"] = {"status": "not_applicable"}
                result["pubmed"] = {"status": "not_attempted"}
            else:
                registry_result = self._verify_registry(
                    finding,
                    verification_id,
                )
                result["registry"] = registry_result

                trial = self._get_trial(finding.nct_id)

                if trial is None:
                    result["pubmed"] = {
                        "status": "not_attempted",
                        "reason": (
                            "No local trial record was available after "
                            "registry retrieval."
                        ),
                    }
                else:
                    result["pubmed"] = self._verify_publications(
                        finding=finding,
                        trial=trial,
                        verification_id=verification_id,
                        max_records_per_query=max_records_per_query,
                    )

                registry_success = (
                    registry_result.get("status") == "retrieved"
                )
                pubmed_success = (
                    result["pubmed"].get("status") == "completed"
                )

                if registry_success and pubmed_success:
                    result["status"] = "completed"
                elif registry_success or pubmed_success:
                    result["status"] = "partial"
                else:
                    result["status"] = "incomplete"

            result["completed_at"] = self._iso_now()

            self._append_verification_history(finding, result)

            self.db.add(
                AuditLog(
                    action="finding_evidence_verified",
                    entity_type="finding",
                    entity_id=str(finding.id),
                    actor="system",
                    details={
                        "verification_id": verification_id,
                        "verification_version": self.VERSION,
                        "verification_status": result.get("status"),
                        "registry_status": result.get(
                            "registry", {}
                        ).get("status"),
                        "pubmed_status": result.get(
                            "pubmed", {}
                        ).get("status"),
                        "review_status_preserved": finding.review_status,
                    },
                )
            )

            results.append(result)

            try:
                self.db.commit()
            except Exception:
                self.db.rollback()
                logger.exception(
                    "Failed to persist verification for finding %s",
                    finding.id,
                )
                raise

        completed = sum(
            item.get("status") == "completed"
            for item in results
        )
        partial = sum(
            item.get("status") == "partial"
            for item in results
        )
        incomplete = len(results) - completed - partial

        return {
            "investigation_id": str(parsed_id),
            "verification_version": self.VERSION,
            "findings_examined": len(results),
            "findings_verified": completed,
            "findings_partially_verified": partial,
            "findings_incomplete_or_skipped": incomplete,
            "results": results,
            "message": (
                "Evidence verification finished. Registry and publication "
                "verification statuses are reported separately. Verification "
                "observations were stored separately from human review and "
                "reassessment history. Findings have not been automatically "
                "confirmed."
            ),
        }
