from collections import defaultdict
from agents.base_agent import AgentContext, AgentFinding, BaseAgent


class PatternFinderAgent(BaseAgent):
    name = "Pattern Finder"
    description = "Identifies descriptive clusters that may warrant further investigation."

    def analyze(self, context: AgentContext) -> list[AgentFinding]:
        condition_groups: dict[str, list] = defaultdict(list)
        for trial in context.trials:
            conditions = self.value(trial, "conditions", []) or []
            for condition in conditions:
                key = str(condition).strip().casefold()
                if key:
                    condition_groups[key].append(trial)

        findings = []
        for condition, records in condition_groups.items():
            completed = [t for t in records if self.is_completed(t)]
            if len(completed) < 5:
                continue
            missing = [t for t in completed if not self.value(t, "results_posted", False)]
            if len(missing) < 3:
                continue

            sample = missing[0]
            ratio = len(missing) / len(completed)
            findings.append(self._finding(
                category="condition_reporting_cluster",
                title=f"Missing-results cluster observed for {condition}",
                explanation=(
                    f"{len(missing)} of {len(completed)} completed trials in the retrieved "
                    f"condition group ({ratio:.0%}) have no posted registry results. "
                    "This is a descriptive sample-level pattern, not evidence of coordination "
                    "or misconduct."
                ),
                confidence=0.55,
                severity="low",
                trial=sample,
                evidence={
                    "condition": condition,
                    "completed_trials_in_sample": len(completed),
                    "without_posted_results": len(missing),
                    "sample_proportion": round(ratio, 4),
                    "nct_ids": [self.value(t, "nct_id", "") for t in missing[:25]],
                },
            ))
        return findings
