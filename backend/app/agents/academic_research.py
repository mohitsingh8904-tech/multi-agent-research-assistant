"""
Academic Research Agent — searches peer-reviewed literature.
Uses Semantic Scholar, OpenAlex, arXiv, and Crossref APIs.
"""

from __future__ import annotations

import logging
import time
from typing import List

from app.academic.arxiv import ArXivClient
from app.academic.crossref import CrossrefClient
from app.academic.openalex import OpenAlexClient
from app.academic.semantic_scholar import AcademicPaper, SemanticScholarClient
from app.config import settings
from app.graph.state import ResearchState, SourceInfo
from app.utils.demo_data import get_demo_sources

logger = logging.getLogger(__name__)


def _paper_to_source(paper: AcademicPaper, is_demo: bool = False) -> SourceInfo:
    """Convert AcademicPaper to SourceInfo."""
    # Heuristic credibility: higher citation count = higher credibility
    credibility = 0.70  # baseline for academic
    if paper.citation_count:
        if paper.citation_count > 100:
            credibility = min(0.95, credibility + 0.20)
        elif paper.citation_count > 20:
            credibility = min(0.90, credibility + 0.10)

    return {
        "id": None,
        "source_type": "ACADEMIC",
        "title": paper.title,
        "url": paper.url,
        "domain": _get_domain(paper.url),
        "snippet": paper.abstract[:500] if paper.abstract else "",
        "authors": paper.authors,
        "publication_year": paper.year,
        "publication_date": str(paper.year) if paper.year else None,
        "doi": paper.doi,
        "citation_count": paper.citation_count,
        "relevance_score": paper.relevance_score,
        "credibility_score": credibility,
        "full_content": paper.abstract or "",
        "is_demo": is_demo,
    }


def _get_domain(url: str | None) -> str:
    if not url:
        return ""
    try:
        from urllib.parse import urlparse
        return urlparse(url).netloc.replace("www.", "")
    except Exception:
        return ""


async def run_academic_research(state: ResearchState) -> ResearchState:
    """Academic Research Agent node."""
    if "academic_research" not in state.get("selected_agents", []):
        state["agent_statuses"]["academic_research"] = {
            "name": "academic_research", "status": "SKIPPED",
            "message": "Not selected for this query.", "sources_found": 0,
            "claims_found": 0, "duration_seconds": 0, "error": None,
        }
        return state

    start = time.time()
    logger.info("[AcademicResearch] Starting for query='%s'", state["user_query"][:80])

    state["agent_statuses"]["academic_research"] = {
        "name": "academic_research", "status": "RUNNING",
        "message": "Searching academic databases...", "sources_found": 0,
        "claims_found": 0, "duration_seconds": None, "error": None,
    }

    new_sources: List[SourceInfo] = []
    depth = state.get("depth", "STANDARD")
    query = state["user_query"]

    try:
        if state.get("is_demo"):
            demo = get_demo_sources(query)
            academic_demo = [s for s in demo if s["source_type"] == "ACADEMIC"]
            for s in academic_demo:
                new_sources.append({**s, "id": None, "is_demo": True})
        else:
            # Number of results per source depends on depth
            limit = {"QUICK": 3, "STANDARD": 5, "DEEP": 10}.get(depth, 5)

            # Run all academic sources concurrently
            import asyncio
            ss_client = SemanticScholarClient()
            oa_client = OpenAlexClient()
            ax_client = ArXivClient()
            cr_client = CrossrefClient()

            # Always use Semantic Scholar + arXiv; add others for deeper research
            tasks = [
                ss_client.search_papers(query, limit=limit),
                ax_client.search_papers(query, limit=limit),
            ]
            if depth in ("STANDARD", "DEEP"):
                tasks.append(oa_client.search_papers(query, limit=limit))
            if depth == "DEEP":
                tasks.append(cr_client.search_papers(query, limit=limit))

            results = await asyncio.gather(*tasks, return_exceptions=True)

            seen_titles = set()
            failures = 0
            for result in results:
                if isinstance(result, Exception):
                    failures += 1
                    logger.warning("[AcademicResearch] One source failed: %s", result)
                    continue
                papers: List[AcademicPaper] = result
                for paper in papers:
                    title_key = paper.title.lower()[:80]
                    if title_key in seen_titles:
                        continue
                    seen_titles.add(title_key)
                    new_sources.append(_paper_to_source(paper))
            if results and failures == len(results):
                raise RuntimeError("All configured academic indexes failed to respond.")

        state["sources"] = state.get("sources", []) + new_sources
        duration = time.time() - start
        state["agent_statuses"]["academic_research"] = {
            "name": "academic_research", "status": "COMPLETED",
            "message": f"Found {len(new_sources)} academic papers.",
            "sources_found": len(new_sources), "claims_found": 0,
            "duration_seconds": duration, "error": None,
        }
        logger.info("[AcademicResearch] Completed: %d papers found.", len(new_sources))

    except Exception as exc:
        logger.error("[AcademicResearch] Failed: %s", exc, exc_info=True)
        duration = time.time() - start
        state["agent_statuses"]["academic_research"] = {
            "name": "academic_research", "status": "FAILED",
            "message": "Academic research failed.", "sources_found": 0,
            "claims_found": 0, "duration_seconds": duration, "error": str(exc),
        }
        state["errors"] = state.get("errors", []) + [f"Academic research failed: {exc}"]

    return state
