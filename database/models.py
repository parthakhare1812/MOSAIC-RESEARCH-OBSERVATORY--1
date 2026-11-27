import uuid
from datetime import datetime, timezone
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.connection import Base
from config.settings import settings


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Trial(Base):
    __tablename__ = "trials"

    nct_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    title: Mapped[str] = mapped_column(Text, nullable=False, default="")
    brief_summary: Mapped[str] = mapped_column(Text, default="")
    overall_status: Mapped[str] = mapped_column(String(80), index=True, default="UNKNOWN")
    study_type: Mapped[str] = mapped_column(String(80), default="")
    phase: Mapped[list[str]] = mapped_column(JSONB, default=list)
    sponsor_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sponsors.id"), nullable=True, index=True
    )
    start_date: Mapped[str] = mapped_column(String(40), default="")
    primary_completion_date: Mapped[str] = mapped_column(String(40), default="")
    completion_date: Mapped[str] = mapped_column(String(40), default="")
    results_posted: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    conditions: Mapped[list[str]] = mapped_column(JSONB, default=list)
    interventions: Mapped[list[str]] = mapped_column(JSONB, default=list)
    primary_outcomes: Mapped[list[str]] = mapped_column(JSONB, default=list)
    adverse_events: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    source_url: Mapped[str] = mapped_column(Text, default="")
    raw_record: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    source_updated_at: Mapped[str] = mapped_column(String(50), default="")
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now
    )

    sponsor: Mapped["Sponsor | None"] = relationship(back_populates="trials")
    trial_publications: Mapped[list["TrialPublication"]] = relationship(
        back_populates="trial", cascade="all, delete-orphan"
    )

    __table_args__ = (Index("ix_trials_status_completion", "overall_status", "completion_date"),)


class Publication(Base):
    __tablename__ = "publications"

    pmid: Mapped[str] = mapped_column(String(30), primary_key=True)
    title: Mapped[str] = mapped_column(Text, nullable=False, default="")
    abstract: Mapped[str] = mapped_column(Text, default="")
    publication_date: Mapped[str] = mapped_column(String(80), default="")
    doi: Mapped[str] = mapped_column(String(255), default="", index=True)
    authors: Mapped[list[str]] = mapped_column(JSONB, default=list)
    journal: Mapped[str] = mapped_column(String(500), default="")
    trial_ids_mentioned: Mapped[list[str]] = mapped_column(JSONB, default=list)
    source_url: Mapped[str] = mapped_column(Text, default="")
    raw_record: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    trial_publications: Mapped[list["TrialPublication"]] = relationship(
        back_populates="publication", cascade="all, delete-orphan"
    )


class TrialPublication(Base):
    __tablename__ = "trial_publications"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    nct_id: Mapped[str] = mapped_column(ForeignKey("trials.nct_id", ondelete="CASCADE"))
    pmid: Mapped[str] = mapped_column(ForeignKey("publications.pmid", ondelete="CASCADE"))
    match_method: Mapped[str] = mapped_column(String(40), default="unknown")
    match_confidence: Mapped[float] = mapped_column(Float, default=0.0)
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    trial: Mapped[Trial] = relationship(back_populates="trial_publications")
    publication: Mapped[Publication] = relationship(back_populates="trial_publications")

    __table_args__ = (
        UniqueConstraint("nct_id", "pmid", name="uq_trial_publication"),
        Index("ix_trial_publications_confidence", "match_confidence"),
    )


class Sponsor(Base):
    __tablename__ = "sponsors"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(500), unique=True, index=True)
    sponsor_type: Mapped[str] = mapped_column(String(100), default="")
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    trials: Mapped[list[Trial]] = relationship(back_populates="sponsor")


class Investigator(Base):
    __tablename__ = "investigators"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    full_name: Mapped[str] = mapped_column(String(300), index=True)
    affiliation: Mapped[str] = mapped_column(String(500), default="")
    orcid: Mapped[str] = mapped_column(String(40), unique=True, nullable=True)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class Investigation(Base):
    __tablename__ = "investigations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    query: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="created", index=True)
    summary: Mapped[str] = mapped_column(Text, default="")
    records_examined: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    findings: Mapped[list["Finding"]] = relationship(
        back_populates="investigation", cascade="all, delete-orphan"
    )


class Finding(Base):
    __tablename__ = "findings"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    investigation_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("investigations.id", ondelete="CASCADE"), index=True
    )
    agent_name: Mapped[str] = mapped_column(String(100), index=True)
    category: Mapped[str] = mapped_column(String(120), index=True)
    severity: Mapped[str] = mapped_column(String(30), default="low")
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    title: Mapped[str] = mapped_column(Text)
    explanation: Mapped[str] = mapped_column(Text)
    nct_id: Mapped[str | None] = mapped_column(ForeignKey("trials.nct_id"), nullable=True)
    source_url: Mapped[str] = mapped_column(Text, default="")
    evidence_summary: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    review_status: Mapped[str] = mapped_column(String(40), default="pending", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    investigation: Mapped[Investigation] = relationship(back_populates="findings")
    evidence_items: Mapped[list["Evidence"]] = relationship(
        back_populates="finding", cascade="all, delete-orphan"
    )


class Evidence(Base):
    __tablename__ = "evidence"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    finding_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("findings.id", ondelete="CASCADE"), index=True
    )
    source_type: Mapped[str] = mapped_column(String(50))
    source_id: Mapped[str] = mapped_column(String(100), default="")
    source_url: Mapped[str] = mapped_column(Text, default="")
    excerpt: Mapped[str] = mapped_column(Text, default="")
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)

    finding: Mapped[Finding] = relationship(back_populates="evidence_items")


class MemoryEntry(Base):
    __tablename__ = "memory_entries"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    layer: Mapped[str] = mapped_column(String(30), index=True)
    memory_key: Mapped[str] = mapped_column(String(255), index=True)
    content: Mapped[str] = mapped_column(Text)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    embedding: Mapped[list[float] | None] = mapped_column(
        Vector(settings.embedding_dimension), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now
    )


class Review(Base):
    __tablename__ = "reviews"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    finding_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("findings.id", ondelete="CASCADE"), index=True
    )
    reviewer: Mapped[str] = mapped_column(String(200), default="local_user")
    decision: Mapped[str] = mapped_column(String(40))
    notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    action: Mapped[str] = mapped_column(String(120), index=True)
    entity_type: Mapped[str] = mapped_column(String(100))
    entity_id: Mapped[str] = mapped_column(String(100), default="")
    actor: Mapped[str] = mapped_column(String(200), default="system")
    details: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
