"""Research API endpoints with full CRUD and async research execution."""
from __future__ import annotations
import asyncio
import logging
from typing import List, Optional
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import settings
from app.database.database import get_db
from app.database.repositories import (
    AgentRunRepository, ClaimRepository, ResearchProjectRepository, SourceRepository,
)
from app.schemas.research import (
    AgentStatusResponse, ClaimResponse, ConflictResponse,
    ResearchCreateRequest, ResearchDetailResponse, ResearchResponse, SourceResponse,
)
from app.services.research_service import ResearchService
from app.utils.auth import get_current_user

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/research", tags=["Research"])


def _project_to_response(project) -> ResearchResponse:
    return ResearchResponse(
        id=str(project.id),
        title=project.title,
        query=project.query,
        status=project.status,
        depth=project.depth or "STANDARD",
        source_types=project.source_types or "ALL",
        is_demo=project.is_demo,
        total_sources=project.total_sources or 0,
        verified_claims=project.verified_claims or 0,
        duration_seconds=project.duration_seconds,
        error_message=project.error_message,
        created_at=project.created_at,
        started_at=project.started_at,
        completed_at=project.completed_at,
    )


@router.post("", response_model=ResearchResponse, status_code=201,
             summary="Create a new research project")
async def create_research(
    req: ResearchCreateRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """
    Create a new research project and immediately start the research pipeline
    in the background. Returns the project immediately with PENDING status.
    """
    svc = ResearchService(db)
    result = await svc.create_project(
        user_id=str(current_user.id),
        query=req.query,
        depth=req.depth,
        source_types=req.source_types,
        title=req.title,
    )
    await db.commit()

    project_id = result["id"]
    user_id = str(current_user.id)

    # Start research in background
    async def run_research_bg():
        from app.database.database import get_session_ctx
        async with get_session_ctx() as bg_session:
            bg_svc = ResearchService(bg_session)
            await bg_svc.start_research(project_id, user_id)

    background_tasks.add_task(run_research_bg)

    # Return the project
    project_repo = ResearchProjectRepository(db)
    project = await project_repo.get_by_id(project_id)
    return _project_to_response(project)


@router.post("/{project_id}/start", summary="(Re)start research for an existing project")
async def start_research(
    project_id: str,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    user_id = str(current_user.id)

    async def run_research_bg():
        from app.database.database import get_session_ctx
        async with get_session_ctx() as bg_session:
            bg_svc = ResearchService(bg_session)
            await bg_svc.start_research(project_id, user_id)

    background_tasks.add_task(run_research_bg)
    return {"message": "Research started.", "project_id": project_id}


@router.get("", response_model=List[ResearchResponse], summary="List all research projects")
async def list_research(
    limit: int = 20,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    repo = ResearchProjectRepository(db)
    projects = await repo.list_by_user(str(current_user.id), limit=limit, offset=offset)
    return [_project_to_response(p) for p in projects]


def _parse_conflicts(report) -> list:
    if not report or not report.conflicting_evidence:
        return []
    try:
        value = __import__("json").loads(report.conflicting_evidence)
        return value if isinstance(value, list) else []
    except (ValueError, TypeError):
        return []


@router.get("/{project_id}", response_model=ResearchDetailResponse,
            summary="Get full research project details")
async def get_research(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    svc = ResearchService(db)
    detail = await svc.get_project_detail(project_id, str(current_user.id))
    if not detail:
        raise HTTPException(status_code=404, detail="Research project not found.")

    project = detail["project"]
    agent_runs = detail["agent_runs"]
    sources = detail["sources"]
    claims = detail["claims"]
    report = detail["report"]

    agent_statuses = [
        AgentStatusResponse(
            name=run.agent_name,
            status=run.status,
            message=run.status_message,
            sources_found=run.sources_found or 0,
            claims_found=run.claims_found or 0,
            duration_seconds=run.duration_seconds,
            error=run.error_message,
        )
        for run in agent_runs
    ]

    source_responses = [
        SourceResponse(
            id=str(s.id),
            source_type=s.source_type,
            title=s.title,
            url=s.url,
            domain=s.domain,
            snippet=s.snippet,
            authors=__import__("json").loads(s.authors) if s.authors else [],
            publication_year=s.publication_year,
            publication_date=s.publication_date,
            doi=s.doi,
            citation_count=s.citation_count,
            relevance_score=s.relevance_score,
            credibility_score=s.credibility_score,
            is_demo=s.is_demo,
        )
        for s in sources
    ]

    sources_by_id = {str(source.id): source for source in sources}

    claim_responses = []
    for c in claims:
        evidence_sources = []
        for source_id in __import__("json").loads(c.supporting_sources or "[]"):
            source = sources_by_id.get(str(source_id))
            if source:
                evidence_sources.append({"id": str(source.id), "title": source.title, "url": source.url, "source_type": source.source_type, "snippet": source.snippet, "doi": source.doi, "supports_claim": True})
        for source_id in __import__("json").loads(c.contradicting_sources or "[]"):
            source = sources_by_id.get(str(source_id))
            if source and all(item["id"] != str(source.id) for item in evidence_sources):
                evidence_sources.append({"id": str(source.id), "title": source.title, "url": source.url, "source_type": source.source_type, "snippet": source.snippet, "doi": source.doi, "supports_claim": False})
        claim_responses.append(ClaimResponse(
            id=str(c.id),
            text=c.claim_text,
            verification_status=c.verification_status,
            confidence=c.confidence,
            reasoning=c.reasoning,
            is_conflicting=c.is_conflicting,
            evidence_sources=evidence_sources,
        ))

    return ResearchDetailResponse(
        **_project_to_response(project).model_dump(),
        research_plan=next((run.output_summary for run in agent_runs if run.agent_name == "orchestrator"), None),
        agent_statuses=agent_statuses,
        sources=source_responses,
        claims=claim_responses,
        conflicts=_parse_conflicts(report),
        report_markdown=report.full_markdown if report else None,
        synthesis=report.discussion if report else None,
    )


@router.post("/{project_id}/cancel", summary="Cancel a running research project")
async def cancel_research(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    svc = ResearchService(db)
    ok = await svc.cancel_project(project_id, str(current_user.id))
    if not ok:
        raise HTTPException(status_code=404, detail="Project not found or not authorized.")
    await db.commit()
    return {"message": "Research cancelled."}


@router.delete("/{project_id}", status_code=204, summary="Delete a research project")
async def delete_research(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    svc = ResearchService(db)
    ok = await svc.delete_project(project_id, str(current_user.id))
    if not ok:
        raise HTTPException(status_code=404, detail="Project not found or not authorized.")
    await db.commit()
