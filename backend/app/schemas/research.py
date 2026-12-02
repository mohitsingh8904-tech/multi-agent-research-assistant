"""Pydantic schemas for research API."""
from __future__ import annotations
from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ResearchCreateRequest(BaseModel):
    query: str = Field(..., min_length=5, max_length=2000, description="Research question")
    depth: str = Field("STANDARD", description="QUICK | STANDARD | DEEP")
    source_types: List[str] = Field(default=["ALL"], description="WEB | ACADEMIC | NEWS | ALL")
    title: Optional[str] = Field(None, description="Optional custom title")


class AgentStatusResponse(BaseModel):
    name: str
    status: str
    message: Optional[str]
    sources_found: int
    claims_found: int
    duration_seconds: Optional[float]
    error: Optional[str]


class SourceResponse(BaseModel):
    id: Optional[str]
    source_type: str
    title: str
    url: Optional[str]
    domain: Optional[str]
    snippet: Optional[str]
    authors: List[str] = []
    publication_year: Optional[int]
    publication_date: Optional[str]
    doi: Optional[str]
    citation_count: Optional[int]
    relevance_score: Optional[float]
    credibility_score: Optional[float]
    is_demo: bool = False


class ClaimEvidenceResponse(BaseModel):
    id: str
    title: str
    url: Optional[str]
    source_type: str
    snippet: Optional[str] = None
    doi: Optional[str] = None
    supports_claim: bool = True


class ClaimResponse(BaseModel):
    id: Optional[str]
    text: str
    verification_status: str
    confidence: float
    reasoning: Optional[str]
    is_conflicting: bool = False
    evidence_sources: List[ClaimEvidenceResponse] = []


class ConflictResponse(BaseModel):
    topic: str
    source_a_title: str
    source_a_claim: str
    source_b_title: str
    source_b_claim: str
    conflict_type: str


class ResearchResponse(BaseModel):
    id: str
    title: str
    query: str
    status: str
    depth: str
    source_types: str
    is_demo: bool
    total_sources: int
    verified_claims: int
    duration_seconds: Optional[float]
    error_message: Optional[str]
    created_at: datetime
    started_at: Optional[datetime]
    completed_at: Optional[datetime]


class ResearchDetailResponse(ResearchResponse):
    research_plan: Optional[str] = None
    agent_statuses: List[AgentStatusResponse] = []
    sources: List[SourceResponse] = []
    claims: List[ClaimResponse] = []
    conflicts: List[ConflictResponse] = []
    report_markdown: Optional[str] = None
    synthesis: Optional[str] = None


class ReportResponse(BaseModel):
    id: Optional[str]
    project_id: str
    title: str
    executive_summary: Optional[str]
    methodology: Optional[str]
    key_findings: Optional[str]
    conclusion: Optional[str]
    full_markdown: Optional[str]
    pdf_path: Optional[str]
    docx_path: Optional[str]
    created_at: Optional[datetime]
