from datetime import date, timedelta
from types import SimpleNamespace

from orchestration.supervisor import MOSAICSupervisor


def make_trial():
    return SimpleNamespace(
        nct_id="NCT12345678",
        title="Test trial",
        overall_status="COMPLETED",
        sponsor=SimpleNamespace(name="Example Sponsor"),
        start_date="2020-01-01",
        primary_completion_date="2020-06-01",
        completion_date=(date.today() - timedelta(days=600)).isoformat(),
        results_posted=False,
        raw_record={"_mosaic_metadata": {"results_status_known": True, "results_posted_observed": False}},
        conditions=["Test condition"],
        adverse_events={},
        source_url="https://clinicaltrials.gov/study/NCT12345678",
    )


def test_supervisor_runs_six_agents_and_returns_findings():
    result = MOSAICSupervisor().run([make_trial()], [], "test-investigation")
    assert "findings" in result
    assert "agent_errors" in result
    assert any(x["agent_name"] == "Broken Promises" for x in result["findings"])
    assert len(result["agent_errors"]) == 0
