from __future__ import annotations

from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class InvestigationCreate(BaseModel):
    query: str = Field(min_length=2, max_length=1000)
    limit: int = Field(default=100, ge=1, le=1000)


class InvestigationOut(ORMModel):
    id: str
    query: str
    status: str
    summary: str
    records_examined: int
    created_at: datetime
    completed_at: datetime | None = None


class FindingOut(ORMModel):
    id: str
    investigation_id: str
    agent_name: str
    category: str
    severity: str
    confidence: float
    title: str
    explanation: str
    nct_id: str | None = None
    source_url: str
    evidence_summary: dict[str, Any]
    review_status: str
    created_at: datetime


class EvidenceOut(ORMModel):
    id: str
    finding_id: str
    source_type: str
    source_id: str
    source_url: str
    excerpt: str
    observed_at: datetime
    metadata_json: dict[str, Any]


class ReviewCreate(BaseModel):
    decision: Literal["confirmed", "rejected", "needs_more_evidence"]
    notes: str = Field(default="", max_length=10000)
    reviewer: str = Field(default="local_user", min_length=1, max_length=200)


class Paginated(BaseModel):
    items: list[Any]
    total: int
    limit: int
    offset: int


class ErrorResponse(BaseModel):
    detail: str
