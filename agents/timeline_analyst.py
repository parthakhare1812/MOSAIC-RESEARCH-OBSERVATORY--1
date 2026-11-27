from datetime import date
from agents.base_agent import AgentContext, AgentFinding, BaseAgent


class TimelineAnalystAgent(BaseAgent):
    name = "Timeline Analyst"
    description = "Detects chronology inconsistencies and unusually long reporting timelines."

    @staticmethod
    def _parse_date(value):
        if not value:
            return None
        try:
            return date.fromisoformat(str(value)[:10])
        except (TypeError, ValueError):
            return None

    def analyze(self, context: AgentContext) -> list[AgentFinding]:
        findings = []
        for trial in context.trials:
            start_raw = self.value(trial, "start_date", "")
            completion_raw = self.value(trial, "completion_date", "")
            start = self._parse_date(start_raw)
            completion = self._parse_date(completion_raw)

            if start and completion and start > completion:
                findings.append(self._finding(
                    category="date_order_inconsistency",
                    title=f"Trial dates appear out of order for {self.value(trial, 'nct_id', '')}",
                    explanation=(
                        "The recorded start date is later than the recorded completion date. "
                        "Check the source record, date precision and historical amendments."
                    ),
                    confidence=0.88,
                    severity="medium",
                    trial=trial,
                    evidence={"start_date": str(start_raw), "completion_date": str(completion_raw)},
                ))
                continue

            primary_raw = self.value(trial, "primary_completion_date", "")
            primary = self._parse_date(primary_raw)
            if primary and completion and primary > completion:
                findings.append(self._finding(
                    category="primary_completion_after_study_completion",
                    title=f"Primary completion date follows completion date for {self.value(trial, 'nct_id', '')}",
                    explanation=(
                        "The primary completion date appears later than the overall completion date. "
                        "This may reflect inconsistent or amended registry dates and requires source review."
                    ),
                    confidence=0.78,
                    severity="medium",
                    trial=trial,
                    evidence={
                        "primary_completion_date": str(primary_raw),
                        "completion_date": str(completion_raw),
                    },
                ))
        return findings
