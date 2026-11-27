from agents.base_agent import AgentContext, AgentFinding, BaseAgent


class SideEffectCheckerAgent(BaseAgent):
    name = "Side Effect Checker"
    description = "Surfaces records with adverse-event data for registry-to-publication comparison."

    def analyze(self, context: AgentContext) -> list[AgentFinding]:
        publications_by_nct: dict[str, list] = {}
        for publication in context.publications:
            for nct_id in self.value(publication, "trial_ids_mentioned", []) or []:
                publications_by_nct.setdefault(str(nct_id).upper(), []).append(publication)

        findings = []
        for trial in context.trials:
            adverse = self.value(trial, "adverse_events", {}) or {}
            if not isinstance(adverse, dict) or not adverse:
                continue

            nct_id = str(self.value(trial, "nct_id", "")).upper()
            linked = publications_by_nct.get(nct_id, [])
            serious = adverse.get("seriousEvents", []) or adverse.get("serious_events", [])
            other = adverse.get("otherEvents", []) or adverse.get("other_events", [])

            findings.append(self._finding(
                category="adverse_event_comparison_available",
                title=f"Adverse-event evidence available for {nct_id}",
                explanation=(
                    "The registry record contains an adverse-event data module. "
                    f"{len(linked)} PubMed publication(s) explicitly linked by NCT identifier "
                    "were found in the current dataset. A human comparison is needed to assess "
                    "differences in reporting; this signal does not establish underreporting or causality."
                ),
                confidence=0.90 if linked else 0.75,
                severity="info",
                trial=trial,
                evidence={
                    "serious_event_groups": len(serious),
                    "other_event_groups": len(other),
                    "linked_publications": len(linked),
                    "linked_pmids": [self.value(p, "pmid", "") for p in linked],
                },
            ))
        return findings
