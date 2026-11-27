from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from agents.base_agent import AgentContext, AgentFinding
from agents.broken_promises import BrokenPromisesAgent
from agents.missing_results import MissingResultsAgent
from agents.pattern_finder import PatternFinderAgent
from agents.side_effect_checker import SideEffectCheckerAgent
from agents.timeline_analyst import TimelineAnalystAgent
from agents.track_record import TrackRecordAgent


class InvestigationState(TypedDict, total=False):
    trials: list[Any]
    publications: list[Any]
    investigation_id: str
    findings: list[dict[str, Any]]
    agent_errors: dict[str, str]
    summary: str


class MOSAICSupervisor:
    """Runs six specialist agents concurrently inside a LangGraph workflow."""

    def __init__(self, max_workers: int = 6):
        self.max_workers = max(1, min(max_workers, 6))
        self.agents = [
            BrokenPromisesAgent(),
            MissingResultsAgent(),
            TrackRecordAgent(),
            PatternFinderAgent(),
            SideEffectCheckerAgent(),
            TimelineAnalystAgent(),
        ]
        self.graph = self._build_graph()

    def _build_graph(self):
        workflow = StateGraph(InvestigationState)
        workflow.add_node("investigate", self._run_agents)
        workflow.add_node("summarize", self._summarize)
        workflow.add_edge(START, "investigate")
        workflow.add_edge("investigate", "summarize")
        workflow.add_edge("summarize", END)
        return workflow.compile()

    def _run_agents(self, state: InvestigationState) -> dict[str, Any]:
        context = AgentContext(
            trials=state.get("trials", []),
            publications=state.get("publications", []),
            investigation_id=state.get("investigation_id"),
        )
        findings: list[AgentFinding] = []
        errors: dict[str, str] = {}

        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futures = {executor.submit(agent.analyze, context): agent for agent in self.agents}
            for future in as_completed(futures):
                agent = futures[future]
                try:
                    findings.extend(future.result())
                except Exception as exc:
                    errors[agent.name] = f"{type(exc).__name__}: {exc}"

        # Stable ordering makes reports and tests reproducible.
        findings.sort(key=lambda item: (item.agent_name, item.category, item.nct_id or "", item.title))
        return {
            "findings": [finding.model_dump(mode="json") for finding in findings],
            "agent_errors": errors,
        }

    @staticmethod
    def _summarize(state: InvestigationState) -> dict[str, str]:
        findings = state.get("findings", [])
        errors = state.get("agent_errors", {})
        summary = (
            f"Investigation completed with {len(findings)} research signal(s). "
            f"{len(errors)} agent(s) reported execution errors."
        )
        return {"summary": summary}

    def run(
        self, trials: list[Any], publications: list[Any], investigation_id: str | None = None
    ) -> dict[str, Any]:
        return self.graph.invoke({
            "trials": trials,
            "publications": publications,
            "investigation_id": investigation_id or "",
        })


def run_investigation_graph(trials, publications, investigation_id: str | None = None):
    return MOSAICSupervisor().run(trials, publications, investigation_id)
