"""
Research Service — orchestrates the complete research pipeline.
Handles database persistence, workflow execution, and state management.
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database.models import ResearchStatus
from app.database.repositories import (
    AgentRunRepository,
    ClaimRepository,
    ReportRepository,
    ResearchProjectRepository,
    SourceRepository,
)
from app.graph.state import ResearchState
from app.graph.workflow import create_initial_state, run_research_workflow

logger = logging.getLogger(__name__)

_CANCEL_EVENTS: Dict[str, asyncio.Event] = {}


class ResearchService:
    """Orchestrates research creation, execution, and persistence."""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.project_repo = ResearchProjectRepository(session)
        self.agent_repo = AgentRunRepository(session)
        self.source_repo = SourceRepository(session)
        self.claim_repo = ClaimRepository(session)
        self.report_repo = ReportRepository(session)

    async def create_project(
        self,
        user_id: str,
        query: str,
        depth: str = "STANDARD",
        source_types: List[str] = None,
        title: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Create a new research project in the database."""
        if title is None:
            title = f"Research: {query[:80]}"
        source_types_str = ",".join(source_types or ["ALL"])
        is_demo = settings.demo_mode

        project = await self.project_repo.create(
            user_id=user_id,
            title=title,
            query=query,
            depth=depth,
            source_types=source_types_str,
            is_demo=is_demo,
        )
        return {"id": project.id, "title": project.title, "status": project.status}

    async def start_research(self, project_id: str, user_id: str) -> None:
        """
        Execute the research workflow asynchronously.
        Updates database at each stage.
        """
        project = await self.project_repo.get_by_id(project_id)
        if not project:
            raise ValueError(f"Project {project_id} not found.")
        if str(project.user_id) != user_id:
            raise PermissionError("Not authorized to access this project.")

        cancel_event = asyncio.Event()
        _CANCEL_EVENTS[project_id] = cancel_event

        # Mark as running
        await self.project_repo.update_status(project_id, ResearchStatus.RUNNING.value)
        project.started_at = datetime.utcnow()
        await self.session.flush()

        source_types = project.source_types.split(",") if project.source_types else ["ALL"]
        is_demo = project.is_demo or settings.demo_mode

        # Create initial state
        state = create_initial_state(
            research_id=project_id,
            user_id=user_id,
            user_query=project.query,
            depth=project.depth or "STANDARD",
            source_types=source_types,
            is_demo=is_demo,
        )

        start_time = time.time()
        source_db_map: Dict[str, str] = {}
        persisted_source_keys = set()
        persisted_claim_texts = set()
        await self.session.commit()

        async def persist_progress(progress_state: ResearchState) -> None:
            for source_info in progress_state.get("sources", []):
                source_key = source_info.get("url") or source_info.get("title", "")
                if not source_key or source_key in persisted_source_keys:
                    continue
                authors = source_info.get("authors", [])
                db_source = await self.source_repo.create(
                    project_id=project_id,
                    source_type=source_info.get("source_type", "WEB"),
                    title=source_info.get("title", "Untitled"),
                    url=source_info.get("url"),
                    domain=source_info.get("domain"),
                    snippet=source_info.get("snippet"),
                    full_content=source_info.get("full_content"),
                    authors=authors if isinstance(authors, list) else [],
                    doi=source_info.get("doi"),
                    publication_date=source_info.get("publication_date"),
                    publication_year=source_info.get("publication_year"),
                    citation_count=source_info.get("citation_count"),
                    relevance_score=source_info.get("relevance_score"),
                    credibility_score=source_info.get("credibility_score"),
                    is_demo=source_info.get("is_demo", is_demo),
                )
                source_db_map[source_key] = db_source.id
                source_info["id"] = db_source.id
                persisted_source_keys.add(source_key)

            for claim_info in progress_state.get("claims", []):
                claim_text = claim_info.get("text", "").strip()
                if not claim_text or claim_text in persisted_claim_texts:
                    continue
                support_ids = [source_db_map[key] for key in claim_info.get("supporting_sources", []) if key in source_db_map]
                contradiction_ids = [source_db_map[key] for key in claim_info.get("contradicting_sources", []) if key in source_db_map]
                await self.claim_repo.create(
                    project_id=project_id,
                    claim_text=claim_text,
                    verification_status=claim_info.get("verification_status", "UNVERIFIED"),
                    confidence=claim_info.get("confidence", 0.0),
                    reasoning=claim_info.get("reasoning", ""),
                    supporting_sources=support_ids,
                    contradicting_sources=contradiction_ids,
                    is_conflicting=claim_info.get("is_conflicting", False),
                )
                persisted_claim_texts.add(claim_text)

            for agent_name, status_info in progress_state.get("agent_statuses", {}).items():
                await self.agent_repo.upsert(
                    project_id=project_id,
                    agent_name=agent_name,
                    status=status_info.get("status", "WAITING"),
                    status_message=status_info.get("message"),
                    output_summary=progress_state.get("research_plan") if agent_name == "orchestrator" else status_info.get("message"),
                    sources_found=status_info.get("sources_found", 0),
                    claims_found=status_info.get("claims_found", 0),
                    duration_seconds=status_info.get("duration_seconds"),
                    error_message=status_info.get("error"),
                )
            await self.project_repo.update_stats(project_id, len(progress_state.get("sources", [])), progress_state.get("verified_claims", 0), None)
            await self.session.commit()
            return cancel_event.is_set()

        try:
            # Persist each agent state and newly found evidence as the pipeline runs.
            final_state = await run_research_workflow(state, progress_callback=persist_progress)

            # Final persistence is idempotent with respect to progress snapshots.
            await persist_progress(final_state)

            # Persist agent runs
            for agent_name, status_info in final_state.get("agent_statuses", {}).items():
                try:
                    await self.agent_repo.upsert(
                        project_id=project_id,
                        agent_name=agent_name,
                        status=status_info.get("status", "WAITING"),
                        status_message=status_info.get("message"),
                        output_summary=final_state.get("research_plan") if agent_name == "orchestrator" else status_info.get("message"),
                        sources_found=status_info.get("sources_found", 0),
                        claims_found=status_info.get("claims_found", 0),
                        duration_seconds=status_info.get("duration_seconds"),
                        error_message=status_info.get("error"),
                    )
                except Exception as exc:
                    logger.warning("Failed to persist agent run: %s", exc)

            if final_state.get("status") != "CANCELLED":
                # Persist report
                sections = final_state.get("report_sections", {})
                sources_list = await self.source_repo.list_by_project(project_id)
                report = await self.report_repo.create_or_update(
                    project_id=project_id,
                    title=final_state.get("report_title", f"Report: {project.query[:80]}"),
                    executive_summary=sections.get("executive_summary"),
                    methodology=sections.get("methodology"),
                    key_findings=sections.get("key_findings"),
                    conflicting_evidence=json.dumps(final_state.get("conflicts", [])),
                    discussion=final_state.get("synthesis"),
                    limitations=sections.get("limitations"),
                    conclusion=sections.get("conclusion"),
                    full_markdown=final_state.get("report_markdown"),
                )
                # Add citations
                await self.report_repo.add_citations(report.id, sources_list[:20])


            # Update project stats
            duration = time.time() - start_time
            n_sources = len(final_state.get("sources", []))
            n_verified = final_state.get("verified_claims", 0)

            final_status = (
                ResearchStatus.CANCELLED.value if final_state.get("status") == "CANCELLED"
                else ResearchStatus.FAILED.value if final_state.get("status") == "FAILED"
                else ResearchStatus.COMPLETED.value
            )
            await self.project_repo.update_status(project_id, final_status)
            await self.project_repo.update_stats(
                project_id=project_id,
                total_sources=n_sources,
                verified_claims=n_verified,
                duration_seconds=duration,
            )
            project.completed_at = datetime.utcnow()
            await self.session.flush()

            logger.info(
                "Research %s: project_id=%s sources=%d claims=%d duration=%.1fs",
                final_status, project_id, n_sources, n_verified, duration,
            )

        except Exception as exc:
            logger.error("Research FAILED: project_id=%s error=%s", project_id, exc, exc_info=True)
            await self.project_repo.update_status(
                project_id, ResearchStatus.FAILED.value, str(exc)
            )
        finally:
            _CANCEL_EVENTS.pop(project_id, None)

    async def get_project_detail(self, project_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        """Get full project details including sources, claims, agents."""
        project = await self.project_repo.get_by_id(project_id)
        if not project or str(project.user_id) != user_id:
            return None

        sources = await self.source_repo.list_by_project(project_id)
        claims = await self.claim_repo.list_by_project(project_id)
        agent_runs = await self.agent_repo.list_by_project(project_id)
        report = await self.report_repo.get_by_project(project_id)

        return {
            "project": project,
            "sources": sources,
            "claims": claims,
            "agent_runs": agent_runs,
            "report": report,
        }

    async def cancel_project(self, project_id: str, user_id: str) -> bool:
        """Cancel a running research project."""
        project = await self.project_repo.get_by_id(project_id)
        if not project or str(project.user_id) != user_id:
            return False
        if project.status == ResearchStatus.RUNNING.value:
            event = _CANCEL_EVENTS.get(project_id)
            if event:
                event.set()
            await self.project_repo.update_status(project_id, ResearchStatus.CANCELLED.value)
        return True

    async def delete_project(self, project_id: str, user_id: str) -> bool:
        """Delete a research project."""
        project = await self.project_repo.get_by_id(project_id)
        if not project or str(project.user_id) != user_id:
            return False
        await self.project_repo.delete(project_id)
        return True
