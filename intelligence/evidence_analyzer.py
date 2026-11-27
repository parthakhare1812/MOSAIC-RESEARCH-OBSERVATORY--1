from __future__ import annotations

import re
from typing import Any


class EvidenceAnalyzer:
    """Analyze evidence completeness while separating unknown from negative evidence."""

    REQUIRED_FIELDS = ("source_url", "category", "title", "explanation")

    def analyze(self, finding: Any) -> dict[str, Any]:
        get = lambda key, default=None: self._get(finding, key, default)
        evidence = get("evidence")
        if evidence is None:
            evidence = get("evidence_summary", {})
        if not isinstance(evidence, dict):
            evidence = {}

        verification = evidence.get("latest_verification")
        if not isinstance(verification, dict):
            verification = {}
        reconciliation = evidence.get("latest_reconciliation")
        if not isinstance(reconciliation, dict):
            reconciliation = {}

        missing = [field for field in self.REQUIRED_FIELDS if get(field, "") in (None, "", {})]
        warnings: list[str] = []
        checks: dict[str, Any] = {}

        source_url = get("source_url", "")
        checks["source_reference"] = "provided" if source_url else "missing"
        if not source_url:
            warnings.append("No source reference URL was supplied.")

        checks["structured_evidence"] = "available" if evidence else "missing"
        if not evidence:
            warnings.append("No structured evidence payload was supplied.")

        nct_id = get("nct_id")
        if nct_id and re.fullmatch(r"NCT\d{8}", str(nct_id).upper()):
            checks["nct_identifier"] = "valid_format"
        elif nct_id:
            checks["nct_identifier"] = "invalid_format"
            missing.append("valid_nct_id_format")
            warnings.append("The supplied NCT identifier has an invalid format.")
        else:
            checks["nct_identifier"] = "not_supplied"

        registry = verification.get("registry")
        if isinstance(registry, dict) and registry.get("results_status_known") is True:
            posted = registry.get("results_posted_observed")
            if posted is True:
                checks["registry_results"] = "posted"
            elif posted is False:
                checks["registry_results"] = "not_posted"
                warnings.append("The latest registry retrieval records results as not posted; verify the original record and applicable reporting requirements.")
            else:
                checks["registry_results"] = "unknown"
        else:
            legacy = evidence.get("results_posted")
            checks["registry_results"] = "posted" if legacy is True else "not_posted" if legacy is False else "unknown"
            warnings.append("Latest independently retrieved registry results status is unavailable.")

        classifications = reconciliation.get("publication_classifications")
        counts = reconciliation.get("candidate_counts")
        if isinstance(classifications, list) and isinstance(counts, dict):
            explicit = int(counts.get("explicit_matches", 0) or 0)
            potential = int(counts.get("potential_matches", 0) or 0)
            unsupported = int(counts.get("unrelated_or_unsupported", 0) or 0)
            checks["publication_reconciliation"] = {
                "status": reconciliation.get("disposition", "completed"),
                "explicit_matches": explicit,
                "potential_matches": potential,
                "unsupported_candidates": unsupported,
                "candidate_count": int(counts.get("total", len(classifications)) or 0),
            }
            if potential:
                warnings.append("Potential publication candidates require manual verification; title/topic similarity is not proof of a trial link.")
            if not explicit and not potential:
                warnings.append("No confident publication link was established in the retrieved candidate set; this does not prove that no publication exists.")
            if explicit:
                warnings.append("An explicit trial-identifier publication link exists. This does not establish that registry results have been posted.")
        else:
            old_match = evidence.get("pubmed_nct_identifier_match")
            checks["publication_reconciliation"] = {"status": "not_reconciled"}
            if old_match is False:
                warnings.append("No explicit NCT identifier match was recorded in the supplied dataset; this does not establish that no publication exists.")
            else:
                warnings.append("Publication reconciliation has not been recorded.")

        pubmed = verification.get("pubmed")
        query_runs = pubmed.get("query_runs") if isinstance(pubmed, dict) else None
        if isinstance(query_runs, list):
            fetched = sum(int(x.get("fetched_count", 0) or 0) for x in query_runs if isinstance(x, dict))
            checks["publication_coverage"] = {
                "status": pubmed.get("status", "unknown"),
                "query_count": len(query_runs),
                "records_fetched": fetched,
                "exhaustive": False,
            }
        else:
            checks["publication_coverage"] = {
                "status": "legacy_or_unknown",
                "records_fetched": evidence.get("publications_examined"),
                "exhaustive": False,
            }
            warnings.append("Recorded publication searches do not establish exhaustive coverage.")

        checks["alternative_identifiers"] = "checked" if evidence.get("alternative_identifiers_checked") is True else "not_confirmed"
        if checks["alternative_identifiers"] != "checked":
            warnings.append("Alternative trial identifiers have not been confirmed as checked.")

        checks["source_verification"] = "verified" if evidence.get("source_verified") is True else "not_independently_verified"
        if checks["source_verification"] != "verified":
            warnings.append("Independent source verification has not been recorded.")

        review_status = get("review_status", "pending")
        checks["human_review"] = review_status
        if review_status != "confirmed":
            warnings.append("This signal has not been confirmed by a human reviewer.")

        return {
            "complete": not list(dict.fromkeys(missing)),
            "missing_fields": list(dict.fromkeys(missing)),
            "warnings": list(dict.fromkeys(warnings)),
            "checks": checks,
            "evidence": evidence,
            "source_url": source_url,
            "review_status": review_status,
            "human_verification_required": True,
            "interpretation": (
                "Evidence completeness and publication matching do not establish misconduct "
                "or the absence of published results. Verify original sources and search coverage."
            ),
        }

    def compare_registry_and_publication(self, registry_data: dict[str, Any], publication_data: dict[str, Any]) -> dict[str, Any]:
        fields = ("title", "completion_date", "primary_outcomes", "adverse_events")
        differences = {
            field: {"registry": registry_data.get(field), "publication": publication_data.get(field)}
            for field in fields
            if registry_data.get(field) is not None
            and publication_data.get(field) is not None
            and registry_data.get(field) != publication_data.get(field)
        }
        return {
            "differences": differences,
            "difference_count": len(differences),
            "interpretation": "Differences require contextual review and may reflect reporting scope, dates, definitions, amendments or incomplete source coverage.",
            "human_verification_required": True,
        }

    @staticmethod
    def _get(obj: Any, key: str, default: Any = None) -> Any:
        return obj.get(key, default) if isinstance(obj, dict) else getattr(obj, key, default)
