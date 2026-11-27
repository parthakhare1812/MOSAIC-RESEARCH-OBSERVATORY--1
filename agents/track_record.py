from collections import defaultdict
from agents.base_agent import AgentContext, AgentFinding, BaseAgent


class TrackRecordAgent(BaseAgent):
    name = "Track Record"
    description = "Summarizes sponsor-level results-posting patterns in the retrieved trial sample."

    def analyze(self, context: AgentContext) -> list[AgentFinding]:
        sponsor_groups: dict[str, list] = defaultdict(list)
        for trial in context.trials:
            sponsor_name = self.value(trial, "sponsor_name", "")
            if not sponsor_name:
                sponsor_value = self.value(trial, "sponsor", "")
                sponsor_name = (
                    self.value(sponsor_value, "name", "")
                    if sponsor_value and not isinstance(sponsor_value, str)
                    else sponsor_value
                )
            sponsor_name = str(sponsor_name or "").strip()
            if sponsor_name and self.is_completed(trial):
                sponsor_groups[sponsor_name.casefold()].append((sponsor_name, trial))

        findings = []
        for _, entries in sponsor_groups.items():
            if len(entries) < 5:
                continue
            missing = [
                trial for _, trial in entries
                if not bool(self.value(trial, "results_posted", False))
            ]
            ratio = len(missing) / len(entries)
            if ratio < 0.5:
                continue

            sponsor_name = entries[0][0]
            sample = missing[0] if missing else entries[0][1]
            findings.append(self._finding(
                category="sponsor_reporting_pattern",
                title=f"Elevated missing-results proportion in sample for {sponsor_name}",
                explanation=(
                    f"{len(missing)} of {len(entries)} completed trials ({ratio:.0%}) "
                    "associated with this sponsor in the retrieved sample have no posted "
                    "registry results. This sample may be incomplete and is not a sponsor-wide "
                    "performance assessment or evidence of misconduct."
                ),
                confidence=0.60,
                severity="medium",
                trial=sample,
                evidence={
                    "sponsor": sponsor_name,
                    "completed_trials_in_sample": len(entries),
                    "without_posted_results": len(missing),
                    "sample_proportion": round(ratio, 4),
                    "nct_ids": [
                        self.value(t, "nct_id", "") for t in missing[:25]
                    ],
                },
            ))
        return findings
