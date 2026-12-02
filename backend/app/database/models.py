"""
SQLAlchemy ORM models for the Multi-Agent Research Assistant.
All models use UUID primary keys and store timestamps.
Designed to work with both PostgreSQL (primary) and SQLite (fallback).
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import List, Optional

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID as PG_UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.types import JSON, TypeDecorator
import enum


# ── Compatibility UUID type (works on PostgreSQL and SQLite) ──────────────────

class UUIDType(TypeDecorator):
    """Store UUIDs as strings on SQLite, native UUID on PostgreSQL."""
    impl = String(36)
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if isinstance(value, uuid.UUID):
            return str(value)
        return str(uuid.UUID(value))

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        return uuid.UUID(value) if not isinstance(value, uuid.UUID) else value


def uuid_pk() -> str:
    return str(uuid.uuid4())


# ── Base ─────────────────────────────────────────────────────────────────────

class Base(DeclarativeBase):
    pass


# ── Enums ────────────────────────────────────────────────────────────────────

class ResearchStatus(str, enum.Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class AgentStatus(str, enum.Enum):
    WAITING = "WAITING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    RETRYING = "RETRYING"
    SKIPPED = "SKIPPED"


class ClaimStatus(str, enum.Enum):
    SUPPORTED = "SUPPORTED"
    PARTIALLY_SUPPORTED = "PARTIALLY_SUPPORTED"
    CONTRADICTED = "CONTRADICTED"
    UNVERIFIED = "UNVERIFIED"


class ResearchDepth(str, enum.Enum):
    QUICK = "QUICK"
    STANDARD = "STANDARD"
    DEEP = "DEEP"


class SourceType(str, enum.Enum):
    WEB = "WEB"
    ACADEMIC = "ACADEMIC"
    NEWS = "NEWS"
    DOCUMENT = "DOCUMENT"


# ── Models ────────────────────────────────────────────────────────────────────

class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(UUIDType, primary_key=True, default=uuid_pk)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    username: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[Optional[str]] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_superuser: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    research_projects: Mapped[List["ResearchProject"]] = relationship(
        "ResearchProject", back_populates="user", cascade="all, delete-orphan"
    )


class ResearchProject(Base):
    __tablename__ = "research_projects"

    id: Mapped[str] = mapped_column(UUIDType, primary_key=True, default=uuid_pk)
    user_id: Mapped[str] = mapped_column(UUIDType, ForeignKey("users.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    query: Mapped[str] = mapped_column(Text, nullable=False)
    depth: Mapped[str] = mapped_column(String(20), default=ResearchDepth.STANDARD.value)
    source_types: Mapped[str] = mapped_column(String(200), default="ALL")  # comma-separated
    status: Mapped[str] = mapped_column(String(20), default=ResearchStatus.PENDING.value)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    error_message: Mapped[Optional[str]] = mapped_column(Text)
    total_sources: Mapped[int] = mapped_column(Integer, default=0)
    verified_claims: Mapped[int] = mapped_column(Integer, default=0)
    duration_seconds: Mapped[Optional[float]] = mapped_column(Float)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="research_projects")
    tasks: Mapped[List["ResearchTask"]] = relationship(
        "ResearchTask", back_populates="project", cascade="all, delete-orphan"
    )
    sources: Mapped[List["Source"]] = relationship(
        "Source", back_populates="project", cascade="all, delete-orphan"
    )
    claims: Mapped[List["Claim"]] = relationship(
        "Claim", back_populates="project", cascade="all, delete-orphan"
    )
    report: Mapped[Optional["Report"]] = relationship(
        "Report", back_populates="project", cascade="all, delete-orphan", uselist=False
    )
    agent_runs: Mapped[List["AgentRun"]] = relationship(
        "AgentRun", back_populates="project", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_research_projects_user_id", "user_id"),
        Index("ix_research_projects_status", "status"),
    )


class ResearchTask(Base):
    __tablename__ = "research_tasks"

    id: Mapped[str] = mapped_column(UUIDType, primary_key=True, default=uuid_pk)
    project_id: Mapped[str] = mapped_column(UUIDType, ForeignKey("research_projects.id"), nullable=False)
    agent_name: Mapped[str] = mapped_column(String(100), nullable=False)
    task_description: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default=AgentStatus.WAITING.value)
    result_summary: Mapped[Optional[str]] = mapped_column(Text)
    error_message: Mapped[Optional[str]] = mapped_column(Text)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    project: Mapped["ResearchProject"] = relationship("ResearchProject", back_populates="tasks")


class AgentRun(Base):
    __tablename__ = "agent_runs"

    id: Mapped[str] = mapped_column(UUIDType, primary_key=True, default=uuid_pk)
    project_id: Mapped[str] = mapped_column(UUIDType, ForeignKey("research_projects.id"), nullable=False)
    agent_name: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default=AgentStatus.WAITING.value)
    status_message: Mapped[Optional[str]] = mapped_column(Text)
    output_summary: Mapped[Optional[str]] = mapped_column(Text)
    sources_found: Mapped[int] = mapped_column(Integer, default=0)
    claims_found: Mapped[int] = mapped_column(Integer, default=0)
    duration_seconds: Mapped[Optional[float]] = mapped_column(Float)
    error_message: Mapped[Optional[str]] = mapped_column(Text)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    project: Mapped["ResearchProject"] = relationship("ResearchProject", back_populates="agent_runs")

    __table_args__ = (
        Index("ix_agent_runs_project_id", "project_id"),
    )


class Source(Base):
    __tablename__ = "sources"

    id: Mapped[str] = mapped_column(UUIDType, primary_key=True, default=uuid_pk)
    project_id: Mapped[str] = mapped_column(UUIDType, ForeignKey("research_projects.id"), nullable=False)
    source_type: Mapped[str] = mapped_column(String(20), nullable=False)  # WEB | ACADEMIC | NEWS
    title: Mapped[str] = mapped_column(Text, nullable=False)
    url: Mapped[Optional[str]] = mapped_column(Text)
    domain: Mapped[Optional[str]] = mapped_column(String(255))
    snippet: Mapped[Optional[str]] = mapped_column(Text)
    full_content: Mapped[Optional[str]] = mapped_column(Text)
    authors: Mapped[Optional[str]] = mapped_column(Text)  # JSON list
    publication_date: Mapped[Optional[str]] = mapped_column(String(50))
    publication_year: Mapped[Optional[int]] = mapped_column(Integer)
    doi: Mapped[Optional[str]] = mapped_column(String(200))
    citation_count: Mapped[Optional[int]] = mapped_column(Integer)
    # Heuristic scores (labeled as such)
    relevance_score: Mapped[Optional[float]] = mapped_column(Float)
    credibility_score: Mapped[Optional[float]] = mapped_column(Float)
    recency_score: Mapped[Optional[float]] = mapped_column(Float)
    is_academic: Mapped[bool] = mapped_column(Boolean, default=False)
    is_news: Mapped[bool] = mapped_column(Boolean, default=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    project: Mapped["ResearchProject"] = relationship("ResearchProject", back_populates="sources")
    documents: Mapped[List["Document"]] = relationship(
        "Document", back_populates="source", cascade="all, delete-orphan"
    )
    citations: Mapped[List["Citation"]] = relationship(
        "Citation", back_populates="source", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_sources_project_id", "project_id"),
        Index("ix_sources_source_type", "source_type"),
    )


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(UUIDType, primary_key=True, default=uuid_pk)
    source_id: Mapped[str] = mapped_column(UUIDType, ForeignKey("sources.id"), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    word_count: Mapped[Optional[int]] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    source: Mapped["Source"] = relationship("Source", back_populates="documents")
    chunks: Mapped[List["DocumentChunk"]] = relationship(
        "DocumentChunk", back_populates="document", cascade="all, delete-orphan"
    )


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id: Mapped[str] = mapped_column(UUIDType, primary_key=True, default=uuid_pk)
    document_id: Mapped[str] = mapped_column(UUIDType, ForeignKey("documents.id"), nullable=False)
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    embedding_id: Mapped[Optional[str]] = mapped_column(String(255))  # reference in vector store
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    document: Mapped["Document"] = relationship("Document", back_populates="chunks")

    __table_args__ = (
        Index("ix_document_chunks_document_id", "document_id"),
    )


class Claim(Base):
    __tablename__ = "claims"

    id: Mapped[str] = mapped_column(UUIDType, primary_key=True, default=uuid_pk)
    project_id: Mapped[str] = mapped_column(UUIDType, ForeignKey("research_projects.id"), nullable=False)
    claim_text: Mapped[str] = mapped_column(Text, nullable=False)
    verification_status: Mapped[str] = mapped_column(
        String(30), default=ClaimStatus.UNVERIFIED.value
    )
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    reasoning: Mapped[Optional[str]] = mapped_column(Text)
    supporting_sources: Mapped[Optional[str]] = mapped_column(Text)   # JSON list of source IDs
    contradicting_sources: Mapped[Optional[str]] = mapped_column(Text)  # JSON list of source IDs
    is_conflicting: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    project: Mapped["ResearchProject"] = relationship("ResearchProject", back_populates="claims")
    evidence: Mapped[List["Evidence"]] = relationship(
        "Evidence", back_populates="claim", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_claims_project_id", "project_id"),
    )


class Evidence(Base):
    __tablename__ = "evidence"

    id: Mapped[str] = mapped_column(UUIDType, primary_key=True, default=uuid_pk)
    claim_id: Mapped[str] = mapped_column(UUIDType, ForeignKey("claims.id"), nullable=False)
    source_id: Mapped[str] = mapped_column(UUIDType, ForeignKey("sources.id"), nullable=False)
    excerpt: Mapped[str] = mapped_column(Text, nullable=False)
    supports_claim: Mapped[bool] = mapped_column(Boolean, default=True)  # True=supports, False=contradicts
    strength: Mapped[float] = mapped_column(Float, default=0.5)  # 0–1 heuristic
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    claim: Mapped["Claim"] = relationship("Claim", back_populates="evidence")
    source: Mapped["Source"] = relationship("Source")


class Report(Base):
    __tablename__ = "reports"

    id: Mapped[str] = mapped_column(UUIDType, primary_key=True, default=uuid_pk)
    project_id: Mapped[str] = mapped_column(UUIDType, ForeignKey("research_projects.id"), nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    executive_summary: Mapped[Optional[str]] = mapped_column(Text)
    methodology: Mapped[Optional[str]] = mapped_column(Text)
    key_findings: Mapped[Optional[str]] = mapped_column(Text)
    evidence_section: Mapped[Optional[str]] = mapped_column(Text)
    source_comparison: Mapped[Optional[str]] = mapped_column(Text)
    conflicting_evidence: Mapped[Optional[str]] = mapped_column(Text)
    data_analysis: Mapped[Optional[str]] = mapped_column(Text)
    discussion: Mapped[Optional[str]] = mapped_column(Text)
    limitations: Mapped[Optional[str]] = mapped_column(Text)
    conclusion: Mapped[Optional[str]] = mapped_column(Text)
    full_markdown: Mapped[Optional[str]] = mapped_column(Text)
    pdf_path: Mapped[Optional[str]] = mapped_column(String(500))
    docx_path: Mapped[Optional[str]] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    project: Mapped["ResearchProject"] = relationship("ResearchProject", back_populates="report")
    citations: Mapped[List["Citation"]] = relationship(
        "Citation", back_populates="report", cascade="all, delete-orphan"
    )


class Citation(Base):
    __tablename__ = "citations"

    id: Mapped[str] = mapped_column(UUIDType, primary_key=True, default=uuid_pk)
    report_id: Mapped[str] = mapped_column(UUIDType, ForeignKey("reports.id"), nullable=False)
    source_id: Mapped[str] = mapped_column(UUIDType, ForeignKey("sources.id"), nullable=False)
    citation_number: Mapped[int] = mapped_column(Integer)
    citation_text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    report: Mapped["Report"] = relationship("Report", back_populates="citations")
    source: Mapped["Source"] = relationship("Source", back_populates="citations")
