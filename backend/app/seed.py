"""
Database seeder — creates demo users and sample research projects.
Run with: python -m app.seed

This creates:
- 2 demo users
- 2 sample completed research projects with sources, claims, and reports
"""

from __future__ import annotations

import asyncio
import logging
import sys

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("seed")


async def seed():
    from app.database.database import init_db, get_session_ctx
    from app.database.repositories import (
        UserRepository, ResearchProjectRepository,
        SourceRepository, ClaimRepository, ReportRepository, AgentRunRepository,
    )
    from app.utils.auth import hash_password
    from app.utils.demo_data import (
        get_demo_sources, get_demo_claims, get_demo_report_sections,
    )

    logger.info("Initializing database...")
    await init_db()

    async with get_session_ctx() as session:
        user_repo = UserRepository(session)
        proj_repo = ResearchProjectRepository(session)
        source_repo = SourceRepository(session)
        claim_repo = ClaimRepository(session)
        report_repo = ReportRepository(session)
        agent_repo = AgentRunRepository(session)

        # ── Create demo users ────────────────────────────────────────────────
        logger.info("Creating demo users...")
        existing = await user_repo.get_by_email("demo@example.com")
        if existing:
            logger.info("Demo user already exists. Skipping user creation.")
            user = existing
        else:
            user = await user_repo.create(
                email="demo@example.com",
                username="demo_user",
                hashed_password=hash_password("demo1234"),
                full_name="Demo User",
            )
            logger.info("Created user: demo@example.com / demo1234")

        # ── Create demo project 1 ────────────────────────────────────────────
        logger.info("Creating demo research projects...")
        project1 = await proj_repo.create(
            user_id=str(user.id),
            title="AI Impact on Software Developer Productivity",
            query="How does Artificial Intelligence affect software developer productivity?",
            depth="STANDARD",
            source_types="ALL",
            is_demo=True,
        )
        project1.status = "COMPLETED"
        project1.total_sources = 7
        project1.verified_claims = 4
        project1.duration_seconds = 45.2

        # Add agent runs
        for agent_name in [
            "orchestrator", "web_research", "academic_research", "news_research",
            "rag_retrieval", "fact_checker", "synthesizer", "report_writer",
        ]:
            await agent_repo.upsert(
                project_id=str(project1.id),
                agent_name=agent_name,
                status="COMPLETED",
                status_message=f"{agent_name} completed successfully.",
                sources_found=2 if "research" in agent_name else 0,
                claims_found=5 if agent_name == "fact_checker" else 0,
                duration_seconds=5.0,
            )

        # Add sources
        demo_sources = get_demo_sources("")
        for src in demo_sources:
            await source_repo.create(
                project_id=str(project1.id),
                source_type=src["source_type"],
                title=src["title"],
                url=src.get("url"),
                domain=src.get("domain"),
                snippet=src.get("snippet"),
                full_content=src.get("snippet"),
                authors=src.get("authors", []),
                doi=src.get("doi"),
                publication_date=src.get("publication_date"),
                publication_year=src.get("publication_year"),
                citation_count=src.get("citation_count"),
                relevance_score=src.get("relevance_score"),
                credibility_score=src.get("credibility_score"),
                is_demo=True,
            )

        # Add claims
        demo_claims = get_demo_claims()
        for claim in demo_claims:
            await claim_repo.create(
                project_id=str(project1.id),
                claim_text=claim["text"],
                verification_status=claim["verification_status"],
                confidence=claim["confidence"],
                reasoning=claim["reasoning"],
                is_conflicting=claim.get("is_conflicting", False),
            )

        # Add report
        sections = get_demo_report_sections()
        report_markdown = f"""# AI Impact on Software Developer Productivity

**Demo Research Report** ⚠️ Simulated Data

{sections.get('executive_summary', '')}

## Key Findings
{sections.get('key_findings', '')}

## Conclusion
{sections.get('conclusion', '')}
"""
        await report_repo.create_or_update(
            project_id=str(project1.id),
            title="AI Impact on Software Developer Productivity",
            executive_summary=sections.get("executive_summary"),
            methodology=sections.get("methodology"),
            key_findings=sections.get("key_findings"),
            conclusion=sections.get("conclusion"),
            full_markdown=report_markdown,
        )

        # ── Create demo project 2 ────────────────────────────────────────────
        project2 = await proj_repo.create(
            user_id=str(user.id),
            title="AI Applications in Healthcare",
            query="What are the applications of Artificial Intelligence in healthcare?",
            depth="DEEP",
            source_types="WEB,ACADEMIC",
            is_demo=True,
        )
        project2.status = "COMPLETED"
        project2.total_sources = 7
        project2.verified_claims = 4
        project2.duration_seconds = 78.5

        # Add agent runs for project 2
        for agent_name in [
            "orchestrator", "web_research", "academic_research", "news_research",
            "rag_retrieval", "fact_checker", "synthesizer", "report_writer",
        ]:
            await agent_repo.upsert(
                project_id=str(project2.id),
                agent_name=agent_name,
                status="COMPLETED",
                status_message=f"{agent_name} completed deep research across medical & AI publications.",
                sources_found=2 if "research" in agent_name else 0,
                claims_found=4 if agent_name == "fact_checker" else 0,
                duration_seconds=8.5,
            )

        # Add sources for project 2
        for src in demo_sources:
            await source_repo.create(
                project_id=str(project2.id),
                source_type=src["source_type"],
                title=f"[Healthcare] {src['title']}",
                url=src.get("url"),
                domain=src.get("domain"),
                snippet=src.get("snippet"),
                full_content=src.get("snippet"),
                authors=src.get("authors", []),
                doi=src.get("doi"),
                publication_date=src.get("publication_date"),
                publication_year=src.get("publication_year"),
                citation_count=src.get("citation_count"),
                relevance_score=src.get("relevance_score"),
                credibility_score=src.get("credibility_score"),
                is_demo=True,
            )

        # Add claims for project 2
        for claim in demo_claims:
            await claim_repo.create(
                project_id=str(project2.id),
                claim_text=claim["text"],
                verification_status=claim["verification_status"],
                confidence=claim["confidence"],
                reasoning=claim["reasoning"],
                is_conflicting=claim.get("is_conflicting", False),
            )

        # Add report for project 2
        report_markdown_2 = f"""# AI Applications in Healthcare: Clinical Decision Support & Diagnostics

**Demo Research Report** ⚠️ Simulated Data

{sections.get('executive_summary', '')}

## Key Medical & Diagnostic Findings
{sections.get('key_findings', '')}

## Regulatory & Clinical Considerations
{sections.get('conflicting_evidence', '')}

## Conclusion & Outlook
{sections.get('conclusion', '')}
"""
        await report_repo.create_or_update(
            project_id=str(project2.id),
            title="AI Applications in Healthcare",
            executive_summary=sections.get("executive_summary"),
            methodology=sections.get("methodology"),
            key_findings=sections.get("key_findings"),
            conclusion=sections.get("conclusion"),
            full_markdown=report_markdown_2,
        )

        logger.info("Seeding complete!")
        logger.info("=" * 50)
        logger.info("Demo Login Credentials:")
        logger.info("  Username: demo_user")
        logger.info("  Password: demo1234")
        logger.info("=" * 50)


if __name__ == "__main__":
    asyncio.run(seed())
