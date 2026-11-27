from intelligence.confidence_scorer import ConfidenceScorer
from intelligence.evidence_analyzer import EvidenceAnalyzer


def _finding(evidence, review_status="pending"):
    return {
        "source_url": "https://clinicaltrials.gov/study/NCT12345678",
        "category": "no_results_located",
        "title": "Example finding",
        "explanation": "Example explanation",
        "nct_id": "NCT12345678",
        "review_status": review_status,
        "evidence": evidence,
    }


def test_reconciliation_increases_evidence_quality_coverage_score():
    base = {
        "latest_verification": {
            "registry": {"results_status_known": True, "results_posted_observed": False},
            "pubmed": {"status": "completed", "query_runs": [{"fetched_count": 2}]},
        }
    }
    reconciled = {
        **base,
        "latest_reconciliation": {
            "reconciliation_id": "r-1",
            "disposition": "explicit_publication_found_registry_status_separate",
            "candidate_counts": {
                "total": 1, "explicit_matches": 1,
                "potential_matches": 0, "unrelated_or_unsupported": 0,
            },
            "publication_classifications": [{"pmid": "123"}],
        },
    }
    scorer = ConfidenceScorer()
    assert scorer.score(_finding(reconciled)).score > scorer.score(_finding(base)).score


def test_potential_publication_requires_manual_review_warning():
    evidence = {
        "latest_reconciliation": {
            "disposition": "potential_publication_candidate_requires_review",
            "candidate_counts": {
                "total": 1, "explicit_matches": 0,
                "potential_matches": 1, "unrelated_or_unsupported": 0,
            },
            "publication_classifications": [{"pmid": "123"}],
        }
    }
    result = EvidenceAnalyzer().analyze(_finding(evidence))
    assert any("Potential publication candidates require manual verification" in x for x in result["warnings"])
    assert result["human_verification_required"] is True


def test_explicit_publication_does_not_imply_registry_results_posted():
    evidence = {
        "latest_verification": {
            "registry": {"results_status_known": True, "results_posted_observed": False},
            "pubmed": {"status": "completed", "query_runs": []},
        },
        "latest_reconciliation": {
            "disposition": "explicit_publication_found_registry_status_separate",
            "candidate_counts": {
                "total": 1, "explicit_matches": 1,
                "potential_matches": 0, "unrelated_or_unsupported": 0,
            },
            "publication_classifications": [{"pmid": "123"}],
        },
    }
    result = EvidenceAnalyzer().analyze(_finding(evidence))
    assert result["checks"]["registry_results"] == "not_posted"
    assert result["checks"]["publication_reconciliation"]["explicit_matches"] == 1
    assert any("does not establish that registry results have been posted" in x for x in result["warnings"])


def test_reconciliation_counts_must_be_consistent_for_score_credit():
    evidence = {
        "latest_reconciliation": {
            "disposition": "completed",
            "candidate_counts": {
                "total": 3, "explicit_matches": 1,
                "potential_matches": 1, "unrelated_or_unsupported": 0,
            },
            "publication_classifications": [],
        }
    }
    assessment = ConfidenceScorer().score(_finding(evidence))
    assert not any("Reconciliation classified" in x for x in assessment.rationale)


def test_review_status_is_reflected_and_never_used_as_score_boost():
    evidence = {"latest_reconciliation": {
        "disposition": "completed",
        "candidate_counts": {
            "total": 0, "explicit_matches": 0,
            "potential_matches": 0, "unrelated_or_unsupported": 0,
        },
        "publication_classifications": [],
    }}
    scorer = ConfidenceScorer()
    pending = scorer.score(_finding(evidence, "pending"))
    confirmed = scorer.score(_finding(evidence, "confirmed"))
    assert pending.score == confirmed.score
    assert EvidenceAnalyzer().analyze(_finding(evidence, "needs_more_evidence"))["checks"]["human_review"] == "needs_more_evidence"
