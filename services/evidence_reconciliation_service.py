from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from difflib import SequenceMatcher
from typing import Any

from sqlalchemy.orm import Session

from database.models import AuditLog, Evidence, Finding, Publication, Trial, TrialPublication


NCT_PATTERN = re.compile(r"NCT\d{8}", re.IGNORECASE)
STOPWORDS = {
    "a", "an", "and", "the", "of", "to", "in", "for", "with", "on",
    "by", "from", "as", "at", "or", "is", "are", "role", "study",
    "trial", "effect", "effects", "using", "use",
}


def _tokens(value: str) -> set[str]:
    return {
        token for token in re.findall(r"[a-z0-9]+", (value or "").casefold())
        if len(token) > 2 and token not in STOPWORDS
    }


def _title_similarity(left: str, right: str) -> tuple[float, int]:
    a, b = _tokens(left), _tokens(right)
    overlap = len(a & b)
    jaccard = overlap / max(1, len(a | b))
    sequence = SequenceMatcher(
        None,
        " ".join(sorted(a)),
        " ".join(sorted(b)),
    ).ratio()
    return round(max(jaccard, sequence * 0.75), 4), overlap


class EvidenceReconciliationService:
    """
    Reconcile newly retrieved PubMed candidates with trial findings.

    This service classifies evidence; it never changes human review status,
    deletes evidence, or marks a research-integrity signal as confirmed.
    """

    VERSION = "1.0"

    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    def _classify_candidate(
        self,
        finding: Finding,
        trial: Trial | None,
        evidence: Evidence,
    ) -> dict[str, Any]:
        metadata = evidence.metadata_json or {}
        pmid = str(metadata.get("pmid") or evidence.source_id or "")
        publication = self.db.get(Publication, pmid) if pmid else None

        title = (
            (publication.title if publication else "")
            or str(metadata.get("title") or "")
        )
        abstract = (
            (publication.abstract if publication else "")
            or str(metadata.get("abstract") or "")
            or evidence.excerpt
        )
        trial_ids = {
            str(item).upper()
            for item in (
                (publication.trial_ids_mentioned if publication else None)
                or metadata.get("trial_ids_mentioned")
                or []
            )
        }
        full_text = f"{title}\n{abstract}"
        explicit_ids = {
            item.upper() for item in NCT_PATTERN.findall(full_text)
        } | trial_ids
        nct_id = (finding.nct_id or "").upper()

        link = None
        if nct_id:
            link = (
                self.db.query(TrialPublication)
                .filter_by(nct_id=nct_id, pmid=pmid)
                .one_or_none()
            )

        if nct_id and nct_id in explicit_ids:
            classification = "explicit_trial_identifier_match"
            confidence = 1.0
            rationale = "The publication metadata or text explicitly contains this trial's NCT identifier."
        elif link and link.match_method == "nct_identifier":
            classification = "explicit_trial_identifier_match"
            confidence = 1.0
            rationale = "An existing publication link was created from an explicit NCT identifier."
        else:
            similarity, overlap = _title_similarity(
                trial.title if trial else finding.title,
                title,
            )
            if overlap >= 3 and similarity >= 0.22:
                classification = "potential_trial_publication"
                confidence = min(0.79, max(0.35, similarity))
                rationale = (
                    f"Title/topic overlap suggests a possible relationship "
                    f"({overlap} shared terms; similarity {similarity:.2f}); "
                    "the trial identifier was not explicitly established."
                )
            else:
                classification = "unrelated_or_unsupported_candidate"
                confidence = 0.10
                rationale = (
                    "The retrieved record does not contain the trial identifier "
                    "and has insufficient title/topic overlap for a supported link."
                )

        return {
            "pmid": pmid,
            "title": title,
            "doi": (publication.doi if publication else metadata.get("doi", "")),
            "publication_url": (
                publication.source_url if publication else evidence.source_url
            ),
            "classification": classification,
            "classification_confidence": round(confidence, 4),
            "explicit_nct_ids_found": sorted(explicit_ids),
            "matcher_link": {
                "exists": link is not None,
                "method": link.match_method if link else None,
                "confidence": link.match_confidence if link else None,
                "identifier_basis": bool(link and link.match_method == "nct_identifier"),
            },
            "rationale": rationale,
        }

    def reconcile_investigation(self, investigation_id: str) -> dict[str, Any]:
        try:
            parsed_id = uuid.UUID(str(investigation_id))
        except (ValueError, TypeError, AttributeError) as exc:
            raise ValueError("Invalid investigation UUID.") from exc

        findings = (
            self.db.query(Finding)
            .filter(Finding.investigation_id == parsed_id)
            .order_by(Finding.created_at.asc())
            .all()
        )
        results: list[dict[str, Any]] = []

        try:
            for finding in findings:
                trial = (
                    self.db.get(Trial, finding.nct_id.upper())
                    if finding.nct_id else None
                )
                candidate_rows = (
                    self.db.query(Evidence)
                    .filter(
                        Evidence.finding_id == finding.id,
                        Evidence.source_type == "pubmed_publication_candidate",
                    )
                    .order_by(Evidence.observed_at.desc())
                    .all()
                )

                # Keep one latest candidate observation per PMID.
                candidates_by_pmid: dict[str, Evidence] = {}
                for row in candidate_rows:
                    pmid = str((row.metadata_json or {}).get("pmid") or row.source_id)
                    if pmid and pmid not in candidates_by_pmid:
                        candidates_by_pmid[pmid] = row

                candidates = [
                    self._classify_candidate(finding, trial, row)
                    for row in candidates_by_pmid.values()
                ]
                explicit = [
                    item for item in candidates
                    if item["classification"] == "explicit_trial_identifier_match"
                ]
                potential = [
                    item for item in candidates
                    if item["classification"] == "potential_trial_publication"
                ]
                unrelated = [
                    item for item in candidates
                    if item["classification"] == "unrelated_or_unsupported_candidate"
                ]

                latest_verification = (
                    (finding.evidence_summary or {}).get("latest_verification", {})
                    if isinstance(finding.evidence_summary, dict) else {}
                )
                registry = latest_verification.get("registry", {}) if isinstance(latest_verification, dict) else {}
                registry_known = registry.get("results_status_known")
                results_posted = registry.get("results_posted_observed")

                if explicit:
                    current_explanation = (
                        f"ClinicalTrials.gov verification records the registry results indicator as "
                        f"{'posted' if results_posted is True else 'not posted' if results_posted is False else 'unknown'}. "
                        f"MOSAIC also identified {len(explicit)} publication(s) explicitly associated "
                        f"with {finding.nct_id} by trial identifier. A journal publication and registry "
                        f"results posting are distinct reporting channels; the registry signal therefore "
                        f"requires human review rather than automatic dismissal."
                    )
                    reconciled_title = (
                        f"Registry results status reviewed; linked publication identified for {finding.nct_id}"
                    )
                    disposition = "explicit_publication_found_registry_status_separate"
                elif potential:
                    current_explanation = (
                        f"ClinicalTrials.gov verification records the registry results indicator as "
                        f"{'not posted' if results_posted is False else 'posted' if results_posted is True else 'unknown'}. "
                        f"PubMed retrieval produced {len(potential)} potentially related publication candidate(s), "
                        f"but no explicit NCT identifier link was established. These candidates require "
                        f"manual verification before they can be treated as trial publications."
                    )
                    reconciled_title = (
                        f"Registry results status reviewed; potential publication candidate for {finding.nct_id}"
                    )
                    disposition = "potential_publication_candidate_requires_review"
                else:
                    current_explanation = (
                        f"ClinicalTrials.gov verification records the registry results indicator as "
                        f"{'not posted' if results_posted is False else 'posted' if results_posted is True else 'unknown'}. "
                        f"No publication in the retrieved candidate set could be confidently linked to "
                        f"{finding.nct_id}. This is not proof that no publication exists; the recorded "
                        f"PubMed queries and retrieval limits define the coverage of this check."
                    )
                    reconciled_title = (
                        f"Registry results status reviewed; no linked publication established for {finding.nct_id}"
                    )
                    disposition = "no_confident_publication_link_in_retrieved_set"

                old_summary = finding.evidence_summary or {}
                if not isinstance(old_summary, dict):
                    old_summary = {"previous_evidence_summary": str(old_summary)}
                previous_history = old_summary.get("reconciliation_history", [])
                if not isinstance(previous_history, list):
                    previous_history = []

                record = {
                    "reconciliation_id": str(uuid.uuid4()),
                    "version": self.VERSION,
                    "reconciled_at": self._now(),
                    "finding_id": str(finding.id),
                    "nct_id": finding.nct_id,
                    "previous_title": finding.title,
                    "previous_explanation": finding.explanation,
                    "previous_review_status": finding.review_status,
                    "registry_results_status_known": registry_known,
                    "registry_results_posted": results_posted,
                    "disposition": disposition,
                    "candidate_counts": {
                        "total": len(candidates),
                        "explicit_matches": len(explicit),
                        "potential_matches": len(potential),
                        "unrelated_or_unsupported": len(unrelated),
                    },
                    "publications": candidates,
                    "summary": current_explanation,
                    "human_review_required": True,
                }

                updated = dict(old_summary)
                updated["reconciliation_history"] = [*previous_history, record]
                updated["latest_reconciliation"] = record
                finding.evidence_summary = updated
                finding.title = reconciled_title
                finding.explanation = current_explanation

                self.db.add(AuditLog(
                    action="finding_evidence_reconciled",
                    entity_type="finding",
                    entity_id=str(finding.id),
                    actor="system",
                    details={
                        "reconciliation_id": record["reconciliation_id"],
                        "version": self.VERSION,
                        "disposition": disposition,
                        "candidate_counts": record["candidate_counts"],
                        "review_status_preserved": finding.review_status,
                    },
                ))

                results.append({
                    "finding_id": str(finding.id),
                    "nct_id": finding.nct_id,
                    "disposition": disposition,
                    "candidate_counts": record["candidate_counts"],
                    "review_status_preserved": finding.review_status,
                })

            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        totals = {
            "explicit_matches": sum(x["candidate_counts"]["explicit_matches"] for x in results),
            "potential_matches": sum(x["candidate_counts"]["potential_matches"] for x in results),
            "unrelated_or_unsupported": sum(x["candidate_counts"]["unrelated_or_unsupported"] for x in results),
        }
        return {
            "investigation_id": str(parsed_id),
            "reconciliation_version": self.VERSION,
            "findings_reconciled": len(results),
            "totals": totals,
            "results": results,
            "message": (
                "Evidence reconciled. Existing review decisions and historical "
                "reassessments were preserved; no finding was automatically confirmed."
            ),
        }
