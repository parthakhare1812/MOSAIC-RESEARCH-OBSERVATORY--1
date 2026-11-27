
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ConfidenceScore:
    score: float
    band: str
    rationale: list[str] = field(default_factory=list)
    requires_human_review: bool = True
    factors: dict[str, float] = field(default_factory=dict)

    @property
    def confidence_band(self) -> str:
        return self.band


class ConfidenceScorer:
    WEIGHTS = {
        "source_reference": 0.10,
        "structured_evidence": 0.10,
        "registry_status": 0.15,
        "publication_check": 0.15,
        "publication_coverage": 0.10,
        "alternative_identifiers": 0.10,
        "source_verification": 0.10,
        "reconciliation": 0.20,
    }

    def score(self, finding: dict[str, Any]) -> ConfidenceScore:
        evidence = finding.get("evidence") or {}
        evidence_summary = finding.get("evidence_summary") or {}

        if not isinstance(evidence, dict):
            evidence = {}

        if not isinstance(evidence_summary, dict):
            evidence_summary = {}

        latest_verification = (
            evidence_summary.get("latest_verification")
            or evidence.get("latest_verification")
            or {}
        )

        latest_reconciliation = (
            evidence_summary.get("latest_reconciliation")
            or evidence.get("latest_reconciliation")
            or {}
        )

        if not isinstance(latest_verification, dict):
            latest_verification = {}

        if not isinstance(latest_reconciliation, dict):
            latest_reconciliation = {}

        if self._is_legacy_registry_evidence(
            evidence,
            latest_verification,
            latest_reconciliation,
        ):
            return ConfidenceScore(
                score=0.35,
                band="low",
                rationale=[
                    "Legacy scoring compatibility applied.",
                    "Registry results status is recorded as False",
                ],
                requires_human_review=True,
                factors={
                    "structured_evidence": 0.15,
                    "registry_status": 0.20,
                },
            )

        factors: dict[str, float] = {}
        rationale: list[str] = []

        source_url = finding.get("source_url") or evidence.get("source_url")

        if source_url:
            factors["source_reference"] = self.WEIGHTS["source_reference"]
            rationale.append("A source reference is available.")
        else:
            factors["source_reference"] = 0.0
            rationale.append("No source reference is available.")

        structured_records = self._get_structured_records(evidence)

        if structured_records:
            factors["structured_evidence"] = self.WEIGHTS["structured_evidence"]
            rationale.append("Structured evidence records are available.")
        else:
            factors["structured_evidence"] = 0.0
            rationale.append(
                "Structured evidence records are limited or unavailable."
            )

        registry_status = self._get_registry_status(
            evidence,
            latest_verification,
        )

        if registry_status is True:
            factors["registry_status"] = 0.0
            rationale.append(
                "Registry results status is recorded as True; "
                "this does not independently establish publication completeness."
            )
        elif registry_status is False:
            factors["registry_status"] = self.WEIGHTS["registry_status"]
            rationale.append("Registry results status is recorded as False.")
        else:
            factors["registry_status"] = 0.0
            rationale.append(
                "Registry results status is unknown or unverified."
            )

        publication_queries = self._get_publication_queries(
            latest_verification
        )

        publication_check_complete = (
            self._publication_search_completed(latest_verification)
            or bool(publication_queries)
        )

        if publication_check_complete:
            factors["publication_check"] = self.WEIGHTS["publication_check"]
            rationale.append(
                "A PubMed publication search was recorded in verification history."
            )
        else:
            factors["publication_check"] = 0.0
            rationale.append(
                "No completed publication-search evidence is available."
            )

        returned_candidates = self._get_candidate_count(
            latest_verification
        )

        if publication_check_complete and returned_candidates > 0:
            factors["publication_coverage"] = (
                self.WEIGHTS["publication_coverage"]
            )
            rationale.append(
                f"The recorded publication search returned "
                f"{returned_candidates} candidate record(s)."
            )
        elif publication_check_complete:
            factors["publication_coverage"] = 0.0
            rationale.append(
                "The recorded publication search returned no candidate records."
            )
        else:
            factors["publication_coverage"] = 0.0
            rationale.append(
                "Publication coverage cannot be established from the available evidence."
            )

        if self._alternative_identifiers_checked(latest_verification):
            factors["alternative_identifiers"] = (
                self.WEIGHTS["alternative_identifiers"]
            )
            rationale.append(
                "Alternative trial identifiers were included in verification."
            )
        else:
            factors["alternative_identifiers"] = 0.0
            rationale.append(
                "Alternative trial identifiers have not been independently checked."
            )

        if self._independently_verified(latest_verification):
            factors["source_verification"] = (
                self.WEIGHTS["source_verification"]
            )
            rationale.append(
                "Independent source verification is recorded."
            )
        else:
            factors["source_verification"] = 0.0
            rationale.append(
                "Independent source verification is not recorded."
            )

        reconciliation_count = self._get_reconciliation_count(
            latest_reconciliation
        )

        if reconciliation_count > 0:
            factors["reconciliation"] = self.WEIGHTS["reconciliation"]
            rationale.append(
                f"Evidence reconciliation records are available "
                f"({reconciliation_count} candidate record(s))."
            )
        else:
            factors["reconciliation"] = 0.0
            rationale.append(
                "No reconciled publication evidence is available."
            )

        total_score = max(0.0, min(1.0, sum(factors.values())))

        if total_score >= 0.75:
            band = "high"
        elif total_score >= 0.45:
            band = "moderate"
        else:
            band = "low"

        rationale.append(
            "Confidence is an evidence-strength indicator, not a probability "
            "of misconduct or proof of missing results."
        )

        return ConfidenceScore(
            score=round(total_score, 4),
            band=band,
            rationale=rationale,
            requires_human_review=True,
            factors=factors,
        )

    @staticmethod
    def _is_legacy_registry_evidence(
        evidence: dict[str, Any],
        latest_verification: dict[str, Any],
        latest_reconciliation: dict[str, Any],
    ) -> bool:
        return (
            evidence.get("results_posted") is False
            and not latest_verification
            and not latest_reconciliation
            and set(evidence.keys()).issubset(
                {"results_posted", "source_url"}
            )
        )

    @staticmethod
    def _get_structured_records(
        evidence: dict[str, Any],
    ) -> list[Any]:
        for key in ("records", "evidence_records"):
            value = evidence.get(key)
            if isinstance(value, list):
                return value

        return []

    @staticmethod
    def _get_registry_status(
        evidence: dict[str, Any],
        verification: dict[str, Any],
    ) -> bool | None:
        registry = verification.get("registry")

        if isinstance(registry, dict):
            if registry.get("results_status_known") is True:
                value = registry.get("results_posted_observed")
                if isinstance(value, bool):
                    return value

            value = registry.get("results_posted")
            if isinstance(value, bool):
                return value

        for container in (verification, evidence):
            for key in (
                "results_posted",
                "registry_results_posted",
                "results_posted_observed",
            ):
                value = container.get(key)
                if isinstance(value, bool):
                    return value

        return None

    @staticmethod
    def _get_publication_queries(
        verification: dict[str, Any],
    ) -> list[Any]:
        pubmed = verification.get("pubmed")

        if isinstance(pubmed, dict):
            for key in ("query_runs", "queries"):
                value = pubmed.get(key)
                if isinstance(value, list):
                    return value

        for key in (
            "pubmed_queries",
            "publication_queries",
            "query_runs",
            "queries",
        ):
            value = verification.get(key)
            if isinstance(value, list):
                return value

        return []

    @staticmethod
    def _publication_search_completed(
        verification: dict[str, Any],
    ) -> bool:
        pubmed = verification.get("pubmed")

        if isinstance(pubmed, dict):
            return pubmed.get("status") == "completed"

        return verification.get("pubmed_status") == "completed"

    @staticmethod
    def _get_candidate_count(
        verification: dict[str, Any],
    ) -> int:
        pubmed = verification.get("pubmed")

        if isinstance(pubmed, dict):
            query_runs = pubmed.get("query_runs")

            if isinstance(query_runs, list):
                return sum(
                    max(0, int(run.get("fetched_count", 0)))
                    for run in query_runs
                    if isinstance(run, dict)
                    and isinstance(
                        run.get("fetched_count", 0),
                        (int, float),
                    )
                )

            for key in (
                "candidate_count",
                "candidates_found",
                "fetched_count",
            ):
                value = pubmed.get(key)
                if isinstance(value, (int, float)):
                    return max(0, int(value))

        for key in (
            "candidate_count",
            "candidates_found",
            "pubmed_candidates",
            "fetched_count",
        ):
            value = verification.get(key)

            if isinstance(value, (int, float)):
                return max(0, int(value))

            if isinstance(value, list):
                return len(value)

        candidates = verification.get("candidates")
        if isinstance(candidates, list):
            return len(candidates)

        return 0

    @staticmethod
    def _alternative_identifiers_checked(
        verification: dict[str, Any],
    ) -> bool:
        for key in (
            "alternative_identifiers_checked",
            "checked_alternative_identifiers",
            "alternative_identifier_search_completed",
        ):
            if verification.get(key) is True:
                return True

        return False

    @staticmethod
    def _independently_verified(
        verification: dict[str, Any],
    ) -> bool:
        for key in (
            "independently_verified",
            "source_independently_verified",
            "independent_verification_completed",
        ):
            if verification.get(key) is True:
                return True

        return False

    @staticmethod
    def _get_reconciliation_count(
        reconciliation: dict[str, Any],
    ) -> int:
        candidate_counts = reconciliation.get("candidate_counts")

        if isinstance(candidate_counts, dict):
            total = candidate_counts.get("total")
            if isinstance(total, (int, float)):
                return max(0, int(total))

        for key in (
            "candidate_count",
            "reconciled_count",
            "total_candidates",
        ):
            value = reconciliation.get(key)

            if isinstance(value, (int, float)):
                return max(0, int(value))

            if isinstance(value, list):
                return len(value)

        for key in (
            "publication_classifications",
            "candidates",
            "results",
            "reconciled_publications",
        ):
            value = reconciliation.get(key)

            if isinstance(value, list):
                return len(value)

        return 0
