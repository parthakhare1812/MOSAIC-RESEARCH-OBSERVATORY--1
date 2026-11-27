
from datetime import date, timedelta
from types import SimpleNamespace

from agents.base_agent import AgentContext
from agents.broken_promises import BrokenPromisesAgent
from agents.missing_results import MissingResultsAgent
from agents.pattern_finder import PatternFinderAgent
from agents.side_effect_checker import SideEffectCheckerAgent
from agents.timeline_analyst import TimelineAnalystAgent
from agents.track_record import TrackRecordAgent


def make_trial(**overrides):
    values = {
        "nct_id": "NCT00000001",
        "title": "Example trial",
        "overall_status": "COMPLETED",
        "sponsor": SimpleNamespace(name="Example Sponsor"),
        "start_date": "2020-01-01",
        "primary_completion_date": "2021-01-01",
        "completion_date": (date.today() - timedelta(days=500)).isoformat(),
        "results_posted": False,
        "conditions": ["Example condition"],
        "adverse_events": {},
        "source_url": "https://clinicaltrials.gov/study/NCT00000001",
    }

    values.update(overrides)

    if "raw_record" not in overrides:
        observed = values.get("results_posted")

        values["raw_record"] = {
            "_mosaic_metadata": {
                "results_status_known": isinstance(observed, bool),
                "results_posted_observed": (
                    observed if isinstance(observed, bool) else None
                ),
            }
        }

    return SimpleNamespace(**values)


def test_broken_promises_flags_old_completed_trial():
    findings = BrokenPromisesAgent().analyze(
        AgentContext(trials=[make_trial()])
    )

    assert findings
    assert findings[0].category == "overdue_results"


def test_broken_promises_ignores_posted_results():
    findings = BrokenPromisesAgent().analyze(
        AgentContext(trials=[make_trial(results_posted=True)])
    )

    assert findings == []


def test_broken_promises_ignores_unknown_results_status():
    trial = make_trial(
        raw_record={
            "_mosaic_metadata": {
                "results_status_known": False,
                "results_posted_observed": None,
            }
        }
    )

    findings = BrokenPromisesAgent().analyze(
        AgentContext(trials=[trial])
    )

    assert findings == []


def test_missing_results_flags_unlinked_trial():
    findings = MissingResultsAgent().analyze(
        AgentContext(trials=[make_trial()])
    )

    assert len(findings) == 1


def test_missing_results_accepts_nct_mentioned_in_publication():
    publication = {
        "pmid": "123",
        "trial_ids_mentioned": ["NCT00000001"],
    }

    findings = MissingResultsAgent().analyze(
        AgentContext(
            trials=[make_trial()],
            publications=[publication],
        )
    )

    assert findings == []


def test_missing_results_ignores_unknown_results_status():
    trial = make_trial(
        raw_record={
            "_mosaic_metadata": {
                "results_status_known": False,
                "results_posted_observed": None,
            }
        }
    )

    findings = MissingResultsAgent().analyze(
        AgentContext(trials=[trial])
    )

    assert findings == []


def test_missing_results_accepts_reconciled_trial_publication_link():
    publication = SimpleNamespace(
        pmid="123",
        trial_ids_mentioned=[],
    )

    trial_publication = SimpleNamespace(
        publication=publication,
    )

    trial = make_trial(
        trial_publications=[trial_publication]
    )

    findings = MissingResultsAgent().analyze(
        AgentContext(trials=[trial])
    )

    assert findings == []


def test_pattern_finder_requires_minimum_sample():
    trials = [
        make_trial(nct_id=f"NCT{i:08d}")
        for i in range(5)
    ]

    findings = PatternFinderAgent().analyze(
        AgentContext(trials=trials)
    )

    assert len(findings) == 1


def test_side_effect_checker_only_flags_present_module():
    trial = make_trial(
        adverse_events={
            "seriousEvents": [
                {"event": "headache"}
            ]
        }
    )

    findings = SideEffectCheckerAgent().analyze(
        AgentContext(trials=[trial])
    )

    assert findings


def test_timeline_analyst_handles_completed_trial():
    findings = TimelineAnalystAgent().analyze(
        AgentContext(trials=[make_trial()])
    )

    assert isinstance(findings, list)


def test_track_record_handles_trial_sample():
    findings = TrackRecordAgent().analyze(
        AgentContext(trials=[make_trial()])
    )

    assert isinstance(findings, list)
