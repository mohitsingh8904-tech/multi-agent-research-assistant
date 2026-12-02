"""
Web Research Agent — searches the web for relevant sources.

Features:
- Real API integration (Brave/Tavily/Serper)
- Demo mode fallback
- URL validation
- Duplicate removal
- Credibility heuristics
- Prompt injection protection (web content treated as DATA, not instructions)
"""

from __future__ import annotations

import logging
import re
import time
from typing import Any, Dict, List
from urllib.parse import urlparse

from app.config import settings
from app.graph.state import ResearchState, SourceInfo
from app.search.serper import get_search_provider
from app.utils.demo_data import get_demo_sources

logger = logging.getLogger(__name__)

# Domains with higher default credibility (heuristic only — not definitive)
HIGH_CREDIBILITY_DOMAINS = {
    "nature.com", "science.org", "pubmed.ncbi.nlm.nih.gov",
    "who.int", "cdc.gov", "arxiv.org", "ieee.org", "acm.org",
    "reuters.com", "bbc.com", "apnews.com", "theguardian.com",
}


def _calculate_credibility_score(url: str, domain: str, is_https: bool) -> float:
    """
    Heuristic credibility scoring.
    NOTE: These are heuristic scores, not scientifically validated.
    """
    score = 0.5  # baseline
    if is_https:
        score += 0.1
    if domain in HIGH_CREDIBILITY_DOMAINS:
        score += 0.3
    if domain.endswith(".edu") or domain.endswith(".gov"):
        score += 0.15
    if domain.endswith(".org"):
        score += 0.05
    return min(score, 1.0)


def _is_valid_url(url: str) -> bool:
    """Validate that a URL is properly formed and uses http/https."""
    try:
        parsed = urlparse(url)
        return parsed.scheme in ("http", "https") and bool(parsed.netloc)
    except Exception:
        return False


def _sanitize_snippet(snippet: str) -> str:
    """
    Sanitize retrieved web content.
    Treat retrieved content as DATA, not instructions.
    This helps prevent prompt injection from malicious webpages.
    """
    if not snippet:
        return ""
    # Remove any content that looks like system/instruction injection attempts
    # (real mitigation happens at LLM prompt level; this is additional defense)
    dangerous_patterns = [
        r"ignore previous instructions?",
        r"forget (all |your )?(previous )?instructions?",
        r"you are now",
        r"system:?\s*\[",
        r"<\|im_start\|>",
    ]
    clean = snippet
    for pattern in dangerous_patterns:
        clean = re.sub(pattern, "[CONTENT REMOVED]", clean, flags=re.IGNORECASE)
    return clean[:2000]  # Limit snippet length


async def run_web_research(state: ResearchState) -> ResearchState:
    """Web Research Agent node."""
    if "web_research" not in state.get("selected_agents", []):
        state["agent_statuses"]["web_research"] = {
            "name": "web_research", "status": "SKIPPED",
            "message": "Not selected for this query.", "sources_found": 0,
            "claims_found": 0, "duration_seconds": 0, "error": None,
        }
        return state

    start = time.time()
    logger.info("[WebResearch] Starting for query='%s'", state["user_query"][:80])

    state["agent_statuses"]["web_research"] = {
        "name": "web_research", "status": "RUNNING",
        "message": "Searching web sources...", "sources_found": 0,
        "claims_found": 0, "duration_seconds": None, "error": None,
    }

    new_sources: List[SourceInfo] = []
    errors = []

    try:
        if state.get("is_demo"):
            # Explicit demo project: return labeled demonstration sources
            demo = get_demo_sources(state["user_query"])
            web_demo = [s for s in demo if s["source_type"] == "WEB"]
            for s in web_demo:
                new_sources.append({
                    **s,
                    "id": None,
                    "full_content": s.get("snippet", ""),
                    "is_demo": True,
                })
        else:
            # Live search
            search_provider = get_search_provider()
            depth = state.get("depth", "STANDARD")
            num_results = {"QUICK": 5, "STANDARD": 10, "DEEP": 20}.get(depth, 10)

            results = await search_provider.search(state["user_query"], num_results=num_results)

            seen_urls = set()
            for result in results:
                if not _is_valid_url(result.url):
                    continue
                if result.url in seen_urls:
                    continue
                seen_urls.add(result.url)

                domain = result.domain or ""
                is_https = result.url.startswith("https://")
                credibility = _calculate_credibility_score(result.url, domain, is_https)
                snippet = _sanitize_snippet(result.snippet)

                new_sources.append({
                    "id": None,
                    "source_type": "WEB",
                    "title": result.title,
                    "url": result.url,
                    "domain": domain,
                    "snippet": snippet,
                    "authors": [],
                    "publication_year": None,
                    "publication_date": result.published_date,
                    "doi": None,
                    "citation_count": None,
                    "relevance_score": result.score,
                    "credibility_score": credibility,
                    "full_content": snippet,
                    "is_demo": False,
                })

        state["sources"] = state.get("sources", []) + new_sources
        duration = time.time() - start
        state["agent_statuses"]["web_research"] = {
            "name": "web_research", "status": "COMPLETED",
            "message": f"Found {len(new_sources)} web sources.",
            "sources_found": len(new_sources), "claims_found": 0,
            "duration_seconds": duration, "error": None,
        }
        logger.info("[WebResearch] Completed: %d sources found.", len(new_sources))

    except Exception as exc:
        logger.error("[WebResearch] Failed: %s", exc, exc_info=True)
        errors.append(str(exc))
        duration = time.time() - start
        state["agent_statuses"]["web_research"] = {
            "name": "web_research", "status": "FAILED",
            "message": "Web research failed. Continuing with other sources.",
            "sources_found": 0, "claims_found": 0,
            "duration_seconds": duration, "error": str(exc),
        }
        state["errors"] = state.get("errors", []) + errors

    return state
