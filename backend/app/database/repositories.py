"""
Database repositories — data-access layer.
Each repository wraps SQLAlchemy session calls, keeping business logic clean.
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime
from typing import List, Optional

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import (
    AgentRun,
    Claim,
    Citation,
    Document,
    DocumentChunk,
    Evidence,
    Report,
    ResearchProject,
    ResearchTask,
    Source,
    User,
)


# ── User Repository ────────────────────────────────────────────────────────────

class UserRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, email: str, username: str, hashed_password: str,
                     full_name: Optional[str] = None) -> User:
        user = User(
            id=str(uuid.uuid4()),
            email=email,
            username=username,
            hashed_password=hashed_password,
            full_name=full_name,
        )
        self.session.add(user)
        await self.session.flush()
        return user

    async def get_by_id(self, user_id: str) -> Optional[User]:
        result = await self.session.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str) -> Optional[User]:
        result = await self.session.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()

    async def get_by_username(self, username: str) -> Optional[User]:
        result = await self.session.execute(select(User).where(User.username == username))
        return result.scalar_one_or_none()


# ── Research Project Repository ───────────────────────────────────────────────

class ResearchProjectRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, user_id: str, title: str, query: str,
                     depth: str = "STANDARD", source_types: str = "ALL",
                     is_demo: bool = False) -> ResearchProject:
        project = ResearchProject(
            id=str(uuid.uuid4()),
            user_id=user_id,
            title=title,
            query=query,
            depth=depth,
            source_types=source_types,
            is_demo=is_demo,
        )
        self.session.add(project)
        await self.session.flush()
        return project

    async def get_by_id(self, project_id: str) -> Optional[ResearchProject]:
        result = await self.session.execute(
            select(ResearchProject).where(ResearchProject.id == project_id)
        )
        return result.scalar_one_or_none()

    async def list_by_user(self, user_id: str, limit: int = 20, offset: int = 0
                           ) -> List[ResearchProject]:
        result = await self.session.execute(
            select(ResearchProject)
            .where(ResearchProject.user_id == user_id)
            .order_by(ResearchProject.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(result.scalars().all())

    async def update_status(self, project_id: str, status: str,
                            error_message: Optional[str] = None) -> None:
        values: dict = {"status": status, "updated_at": datetime.utcnow()}
        if error_message is not None:
            values["error_message"] = error_message
        await self.session.execute(
            update(ResearchProject).where(ResearchProject.id == project_id).values(**values)
        )

    async def update_stats(self, project_id: str, total_sources: int,
                           verified_claims: int, duration_seconds: Optional[float]) -> None:
        await self.session.execute(
            update(ResearchProject)
            .where(ResearchProject.id == project_id)
            .values(
                total_sources=total_sources,
                verified_claims=verified_claims,
                duration_seconds=duration_seconds,
                updated_at=datetime.utcnow(),
            )
        )

    async def delete(self, project_id: str) -> None:
        project = await self.get_by_id(project_id)
        if project:
            await self.session.delete(project)


# ── Agent Run Repository ──────────────────────────────────────────────────────

class AgentRunRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, project_id: str, agent_name: str) -> AgentRun:
        run = AgentRun(
            id=str(uuid.uuid4()),
            project_id=project_id,
            agent_name=agent_name,
            status="WAITING",
        )
        self.session.add(run)
        await self.session.flush()
        return run

    async def upsert(self, project_id: str, agent_name: str,
                     status: str, status_message: Optional[str] = None,
                     output_summary: Optional[str] = None,
                     sources_found: int = 0, claims_found: int = 0,
                     duration_seconds: Optional[float] = None,
                     error_message: Optional[str] = None) -> AgentRun:
        result = await self.session.execute(
            select(AgentRun)
            .where(AgentRun.project_id == project_id, AgentRun.agent_name == agent_name)
        )
        run = result.scalar_one_or_none()
        if run is None:
            run = AgentRun(
                id=str(uuid.uuid4()),
                project_id=project_id,
                agent_name=agent_name,
            )
            self.session.add(run)
        run.status = status
        run.status_message = status_message
        run.output_summary = output_summary
        run.sources_found = sources_found
        run.claims_found = claims_found
        run.duration_seconds = duration_seconds
        run.error_message = error_message
        if status == "RUNNING" and run.started_at is None:
            run.started_at = datetime.utcnow()
        if status in ("COMPLETED", "FAILED"):
            run.completed_at = datetime.utcnow()
        await self.session.flush()
        return run

    async def list_by_project(self, project_id: str) -> List[AgentRun]:
        result = await self.session.execute(
            select(AgentRun)
            .where(AgentRun.project_id == project_id)
            .order_by(AgentRun.created_at)
        )
        return list(result.scalars().all())


# ── Source Repository ─────────────────────────────────────────────────────────

class SourceRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, project_id: str, source_type: str, title: str,
                     url: Optional[str] = None, snippet: Optional[str] = None,
                     authors: Optional[List[str]] = None, doi: Optional[str] = None,
                     publication_date: Optional[str] = None, publication_year: Optional[int] = None,
                     citation_count: Optional[int] = None, domain: Optional[str] = None,
                     relevance_score: Optional[float] = None, credibility_score: Optional[float] = None,
                     recency_score: Optional[float] = None, is_demo: bool = False,
                     full_content: Optional[str] = None) -> Source:
        source = Source(
            id=str(uuid.uuid4()),
            project_id=project_id,
            source_type=source_type,
            title=title,
            url=url,
            domain=domain,
            snippet=snippet,
            full_content=full_content,
            authors=json.dumps(authors) if authors else None,
            publication_date=publication_date,
            publication_year=publication_year,
            doi=doi,
            citation_count=citation_count,
            relevance_score=relevance_score,
            credibility_score=credibility_score,
            recency_score=recency_score,
            is_academic=(source_type == "ACADEMIC"),
            is_news=(source_type == "NEWS"),
            is_demo=is_demo,
        )
        self.session.add(source)
        await self.session.flush()
        return source

    async def list_by_project(self, project_id: str) -> List[Source]:
        result = await self.session.execute(
            select(Source)
            .where(Source.project_id == project_id)
            .order_by(Source.relevance_score.desc().nullslast())
        )
        return list(result.scalars().all())

    async def get_by_id(self, source_id: str) -> Optional[Source]:
        result = await self.session.execute(select(Source).where(Source.id == source_id))
        return result.scalar_one_or_none()


# ── Claim Repository ──────────────────────────────────────────────────────────

class ClaimRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, project_id: str, claim_text: str,
                     verification_status: str = "UNVERIFIED",
                     confidence: float = 0.0, reasoning: Optional[str] = None,
                     supporting_sources: Optional[List[str]] = None,
                     contradicting_sources: Optional[List[str]] = None,
                     is_conflicting: bool = False) -> Claim:
        claim = Claim(
            id=str(uuid.uuid4()),
            project_id=project_id,
            claim_text=claim_text,
            verification_status=verification_status,
            confidence=confidence,
            reasoning=reasoning,
            supporting_sources=json.dumps(supporting_sources or []),
            contradicting_sources=json.dumps(contradicting_sources or []),
            is_conflicting=is_conflicting,
        )
        self.session.add(claim)
        await self.session.flush()
        return claim

    async def list_by_project(self, project_id: str) -> List[Claim]:
        result = await self.session.execute(
            select(Claim)
            .where(Claim.project_id == project_id)
            .order_by(Claim.confidence.desc())
        )
        return list(result.scalars().all())


# ── Report Repository ─────────────────────────────────────────────────────────

class ReportRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_or_update(self, project_id: str, **kwargs) -> Report:
        result = await self.session.execute(
            select(Report).where(Report.project_id == project_id)
        )
        report = result.scalar_one_or_none()
        if report is None:
            report = Report(id=str(uuid.uuid4()), project_id=project_id)
            self.session.add(report)
        for key, value in kwargs.items():
            setattr(report, key, value)
        report.updated_at = datetime.utcnow()
        await self.session.flush()
        return report

    async def get_by_project(self, project_id: str) -> Optional[Report]:
        result = await self.session.execute(
            select(Report).where(Report.project_id == project_id)
        )
        return result.scalar_one_or_none()

    async def add_citations(self, report_id: str, sources: List[Source]) -> List[Citation]:
        citations = []
        for i, source in enumerate(sources, 1):
            parts = []
            if source.authors:
                try:
                    authors = json.loads(source.authors)
                    if authors:
                        parts.append(", ".join(authors[:3]))
                except Exception:
                    pass
            if source.title:
                parts.append(f'"{source.title}"')
            if source.publication_year:
                parts.append(f"({source.publication_year})")
            if source.url:
                parts.append(source.url)
            citation = Citation(
                id=str(uuid.uuid4()),
                report_id=report_id,
                source_id=source.id,
                citation_number=i,
                citation_text=". ".join(parts) if parts else source.title,
            )
            self.session.add(citation)
            citations.append(citation)
        await self.session.flush()
        return citations
