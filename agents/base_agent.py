from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any
from pydantic import BaseModel, Field


class AgentContext(BaseModel):
    """Shared input supplied to every specialist agent."""

    trials: list[Any] = Field(default_factory=list)
    publications: list[Any] = Field(default_factory=list)
    investigation_id: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class AgentFinding(BaseModel):
    """Normalized, evidence-oriented output from a specialist agent."""

    agent_name: str
    category: str
    severity: str = "low"
    confidence: float = Field(ge=0.0, le=1.0)
    title: str
    explanation: str
    nct_id: str | None = None
    source_url: str = ""
    evidence: dict[str, Any] = Field(default_factory=dict)
    requires_human_review: bool = True
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class BaseAgent(ABC):
    """Contract implemented by all MOSAIC specialist agents."""

    name: str = "Base Agent"
    description: str = "Abstract MOSAIC investigation agent"

    @abstractmethod
    def analyze(self, context: AgentContext) -> list[AgentFinding]:
        """Analyze the supplied records and return normalized findings."""

    def _finding(
        self,
        *,
        category: str,
        title: str,
        explanation: str,
        confidence: float,
        severity: str = "low",
        trial: Any | None = None,
        evidence: dict[str, Any] | None = None,
        source_url: str | None = None,
    ) -> AgentFinding:
        return AgentFinding(
            agent_name=self.name,
            category=category,
            severity=severity,
            confidence=max(0.0, min(1.0, confidence)),
            title=title,
            explanation=explanation,
            nct_id=getattr(trial, "nct_id", None) if trial is not None else None,
            source_url=source_url if source_url is not None else getattr(trial, "source_url", ""),
            evidence=evidence or {},
        )

    @staticmethod
    def value(record: Any, key: str, default: Any = None) -> Any:
        if isinstance(record, dict):
            return record.get(key, default)
        return getattr(record, key, default)

    @staticmethod
    def registry_results_status(record: Any) -> bool | None:
        """
        Return the observed ClinicalTrials.gov results indicator.

        False is returned only when the source explicitly records
        hasResults=false. Missing provenance is treated as unknown, because
        the database's legacy Boolean column defaults to False.
        """
        raw_record = BaseAgent.value(record, "raw_record", {}) or {}
        metadata = (
            raw_record.get("_mosaic_metadata", {})
            if isinstance(raw_record, dict)
            else {}
        )

        if isinstance(metadata, dict) and "results_status_known" in metadata:
            if metadata.get("results_status_known") is not True:
                return None
            observed = metadata.get("results_posted_observed")
            return observed if isinstance(observed, bool) else None

        if isinstance(raw_record, dict) and "hasResults" in raw_record:
            observed = raw_record.get("hasResults")
            return observed if isinstance(observed, bool) else None

        # A positive legacy value is unambiguous. A legacy False is not:
        # earlier ingestion versions also stored False when the field was absent.
        legacy_value = BaseAgent.value(record, "results_posted", None)
        if legacy_value is True:
            return True

        return None

    @staticmethod
    def normalized_status(record: Any) -> str:
        return str(BaseAgent.value(record, "overall_status",
                   BaseAgent.value(record, "status", "")) or "").strip().upper()

    @staticmethod
    def is_completed(record: Any) -> bool:
        return BaseAgent.normalized_status(record) in {
            "COMPLETED", "COMPLETE", "COMPLETED_WITH_RESULTS"
        }
