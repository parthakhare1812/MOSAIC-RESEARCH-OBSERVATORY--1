from datetime import date, datetime, timezone

from agents.base_agent import AgentContext, AgentFinding, BaseAgent
from config.settings import settings


class BrokenPromisesAgent(BaseAgent):
    name = "Broken Promises"
    description = (
        "Flags completed trials whose registry results are explicitly unposted "
        "beyond the configured review window."
    )

    def analyze(self, context: AgentContext) -> list[AgentFinding]:
        findings = []
        today = datetime.now(timezone.utc).date()

        for trial in context.trials:
            if not self.is_completed(trial):
                continue

            registry_results_posted = self.registry_results_status(trial)

            # Unknown is not the same as explicitly not posted.
            if registry_results_posted is not False:
                continue

            completion = self.value(trial, "completion_date", "")
            if not completion:
                completion = self.value(trial, "primary_completion_date", "")

            try:
                completion_date = date.fromisoformat(str(completion)[:10])
            except (TypeError, ValueError):
                continue

            days_elapsed = (today - completion_date).days
            if days_elapsed <= settings.overdue_results_days:
                continue

            findings.append(self._finding(
                category="overdue_results",
                title=(
                    f"Completed trial {self.value(trial, 'nct_id', 'unknown')} "
                    "has no posted registry results"
                ),
                explanation=(
                    f"The registry record is marked completed and its recorded "
                    f"completion date is {days_elapsed} days ago. The retrieved "
                    "ClinicalTrials.gov record explicitly indicates that registry "
                    "results are not posted. Verify applicable reporting "
                    "requirements, record history and other evidence before "
                    "drawing conclusions."
                ),
                confidence=0.82,
                severity="high",
                trial=trial,
                evidence={
                    "completion_date": str(completion),
                    "days_since_completion": days_elapsed,
                    "results_status_known": True,
                    "results_posted_observed": False,
                    "review_window_days": settings.overdue_results_days,
                },
            ))

        return findings
