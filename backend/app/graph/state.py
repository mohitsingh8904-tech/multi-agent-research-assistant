"""
LangGraph shared state definition for the Multi-Agent Research pipeline.
All agents read from and write to this shared TypedDict state.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from typing_extensions import TypedDict


class AgentStatusInfo(TypedDict):
    """Status of a single agent in the pipeline."""
    name: str
    status: str  # WAITING | RUNNING | COMPLETED | FAILED | SKIPPED
    message: Optional[str]
    sources_found: int
    claims_found: int
    duration_seconds: Optional[float]
    error: Optional[str]


class SourceInfo(TypedDict):
    """A collected source."""
    id: Optional[str]       # DB id (populated after save)
    source_type: str        # WEB | ACADEMIC | NEWS
    title: str
    url: Optional[str]
    domain: Optional[str]
    snippet: Optional[str]
    authors: List[str]
    publication_year: Optional[int]
    publication_date: Optional[str]
    doi: Optional[str]
    citation_count: Optional[int]
    relevance_score: float
    credibility_score: float
    full_content: Optional[str]
    is_demo: bool


class ClaimInfo(TypedDict):
    """An extracted and possibly verified claim."""
    id: Optional[str]
    text: str
    verification_status: str  # SUPPORTED | PARTIALLY_SUPPORTED | CONTRADICTED | UNVERIFIED
    confidence: float
    reasoning: str
    supporting_sources: List[str]   # source URLs, mapped to persisted source IDs
    contradicting_sources: List[str]
    is_conflicting: bool


class ConflictInfo(TypedDict):
    """A detected conflict between sources."""
    topic: str
    source_a_title: str
    source_a_claim: str
    source_b_title: str
    source_b_claim: str
    conflict_type: str  # NUMERICAL | FACTUAL | OPINION


class ResearchState(TypedDict):
    """
    Shared state for the entire LangGraph research workflow.
    This is passed between all nodes and agents.
    """
    # Identity
    research_id: str
    user_id: str

    # Input
    user_query: str
    depth: str              # QUICK | STANDARD | DEEP
    source_types: List[str] # ["WEB", "ACADEMIC", "NEWS"]
    is_demo: bool

    # Planning
    research_plan: Optional[str]
    research_tasks: List[str]
    selected_agents: List[str]

    # Agent statuses (updated by each agent)
    agent_statuses: Dict[str, AgentStatusInfo]

    # Collected information
    sources: List[SourceInfo]
    rag_context: str

    # Analysis results
    claims: List[ClaimInfo]
    conflicts: List[ConflictInfo]
    data_analysis_result: Optional[str]

    # Synthesis and report
    synthesis: Optional[str]
    report_title: str
    report_sections: Dict[str, str]  # section_name -> content
    report_markdown: str

    # Errors and metadata
    errors: List[str]
    warnings: List[str]
    total_sources: int
    verified_claims: int
    start_time: Optional[float]
    status: str  # RUNNING | COMPLETED | FAILED
