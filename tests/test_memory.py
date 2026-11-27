from intelligence.confidence_scorer import ConfidenceScorer
from intelligence.evidence_analyzer import EvidenceAnalyzer
from intelligence.report_generator import ReportGenerator


def test_confidence_scorer_requires_human_review():
    finding = {
        "confidence": 0.8,
        "severity": "medium",
        "source_url": "https://example.org/source",
        "evidence": {"nct_id": "NCT12345678"},
    }
    result = ConfidenceScorer().score(finding)
    assert 0 <= result.score <= 1
    assert result.requires_human_review is True


def test_evidence_analyzer_reports_missing_source():
    result = EvidenceAnalyzer().analyze({
        "category": "test",
        "title": "Test",
        "explanation": "Test explanation",
        "source_url": "",
        "evidence": {},
    })
    assert "source_url" in result["missing_fields"]
    assert result["human_verification_required"] is True


def test_report_generator_builds_markdown():
    investigation = {"id": "abc", "query": "cancer", "summary": "Test"}
    finding = {
        "id": "f1",
        "agent_name": "Broken Promises",
        "category": "overdue_results",
        "severity": "high",
        "confidence": 0.8,
        "title": "Trial results overdue",
        "explanation": "Check the source record.",
        "source_url": "https://example.org",
        "review_status": "pending",
    }
    generator = ReportGenerator()
    report = generator.build_report(investigation, [finding])
    markdown = generator.to_markdown(report)
    assert "MOSAIC Investigation Report" in markdown
    assert "Trial results overdue" in markdown
