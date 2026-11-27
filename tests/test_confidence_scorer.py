
from intelligence.confidence_scorer import ConfidenceScorer


def test_complete_evidence_scores_higher_than_incomplete_evidence():
    scorer = ConfidenceScorer()

    incomplete = {
        "source_url": "",
        "evidence": {},
    }

    complete = {
        "source_url": "https://clinicaltrials.gov/study/NCT00000001",
        "evidence": {
            "results_posted": False,
            "pubmed_nct_identifier_match": False,
            "publications_examined": 25,
            "alternative_identifiers_checked": True,
            "source_verified": True,
        },
    }

    incomplete_result = scorer.score(incomplete)
    complete_result = scorer.score(complete)

    assert complete_result.score > incomplete_result.score
    assert incomplete_result.requires_human_review is True
    assert complete_result.requires_human_review is True


def test_missing_evidence_does_not_receive_full_score():
    scorer = ConfidenceScorer()

    result = scorer.score({
        "source_url": "",
        "evidence": {},
    })

    assert result.score == 0.0
    assert result.band == "low"


def test_false_registry_status_is_recorded_evidence():
    scorer = ConfidenceScorer()

    result = scorer.score({
        "source_url": "",
        "evidence": {
            "results_posted": False,
        },
    })

    assert result.score == 0.35
    assert any(
        "Registry results status is recorded as False" in item
        for item in result.rationale
    )


def test_all_integrity_findings_require_human_review():
    scorer = ConfidenceScorer()

    result = scorer.score({
        "source_url": "https://example.com",
        "evidence": {},
    })

    assert result.requires_human_review is True
