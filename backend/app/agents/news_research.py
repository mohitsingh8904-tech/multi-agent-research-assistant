"""
News Research Agent — retrieves recent news coverage of the research topic.
Clearly labels news as time-sensitive and publisher-sourced.
"""

from __future__ import annotations

import logging
import re
import time
from typing import List
from urllib.parse import urlparse

from app.config import settings
from app.graph.state import ResearchState, SourceInfo
from app.utils.demo_data import get_demo_sources

logger = logging.getLogger(__name__)

_NEWS_QUERY_STOP_WORDS = {
    "a", "about", "after", "all", "an", "and", "are", "as", "at", "be", "been",
    "before", "began", "between", "by", "can", "changed", "changes", "does", "do",
    "for", "from", "has", "have", "how", "in", "into", "is", "it", "its", "latest",
    "many", "more", "most", "new", "of", "on", "or", "recent", "say", "since", "source",
    "sources", "the", "their", "this", "to", "what", "when", "where", "which", "who", "why",
    "with", "would",
}


def _focused_news_query(query: str) -> str:
    """Reduce a question to its core topic for news APIs that reject long queries."""
    words = re.findall(r"[\w-]+", query, flags=re.UNICODE)
    keywords = [word for word in words if word.casefold() not in _NEWS_QUERY_STOP_WORDS]
    if not keywords:
        return query.strip()
    return " ".join(keywords[:3])


def _get_domain(url: str) -> str:
    try:
        return urlparse(url).netloc.replace("www.", "")
    except Exception:
        return ""


async def run_news_research(state: ResearchState) -> ResearchState:
    """News Research Agent node."""
    if "news_research" not in state.get("selected_agents", []):
        state["agent_statuses"]["news_research"] = {
            "name": "news_research", "status": "SKIPPED",
            "message": "Not selected for this query.", "sources_found": 0,
            "claims_found": 0, "duration_seconds": 0, "error": None,
        }
        return state

    start = time.time()
    logger.info("[NewsResearch] Starting.")

    state["agent_statuses"]["news_research"] = {
        "name": "news_research", "status": "RUNNING",
        "message": "Searching recent news sources...", "sources_found": 0,
        "claims_found": 0, "duration_seconds": None, "error": None,
    }

    new_sources: List[SourceInfo] = []

    try:
        if state.get("is_demo"):
            demo = get_demo_sources(state["user_query"])
            news_demo = [s for s in demo if s["source_type"] == "NEWS"]
            for s in news_demo:
                new_sources.append({**s, "id": None, "is_demo": True})
        else:
            depth = state.get("depth", "STANDARD")
            num = {"QUICK": 3, "STANDARD": 5, "DEEP": 10}.get(depth, 5)
            original_query = state["user_query"].strip()
            focused_query = _focused_news_query(original_query)
            if settings.news_api_key:
                import httpx
                async with httpx.AsyncClient(timeout=25.0) as client:
                    payload = {"articles": []}
                    queries = list(dict.fromkeys([original_query, focused_query]))
                    for news_query in queries:
                        response = await client.get(
                            "https://newsapi.org/v2/everything",
                            params={"q": news_query, "sortBy": "publishedAt", "pageSize": num, "language": "en", "apiKey": settings.news_api_key},
                        )
                        response.raise_for_status()
                        payload = response.json()
                        if payload.get("articles"):
                            logger.info("[NewsResearch] Found articles with focused query '%s'.", news_query[:80])
                            break
                articles = payload.get("articles", [])
                raw_results = [{
                    "title": article.get("title") or "Untitled news article",
                    "url": article.get("url") or "",
                    "snippet": article.get("description") or article.get("content") or "",
                    "domain": (article.get("source") or {}).get("name") or _get_domain(article.get("url") or ""),
                    "published_date": article.get("publishedAt"),
                    "score": 0.6,
                } for article in articles]
            else:
                # Use the explicitly configured web search provider when NewsAPI is not configured.
                from app.search.serper import get_search_provider
                search = get_search_provider()
                raw = await search.search(f"latest news {focused_query}", num_results=num)
                raw_results = [{"title": r.title, "url": r.url, "snippet": r.snippet, "domain": r.domain, "published_date": r.published_date, "score": r.score} for r in raw]

            seen_urls = set()
            for r in raw_results:
                if not r["url"] or r["url"] in seen_urls:
                    continue
                seen_urls.add(r["url"])
                domain = r["domain"] or _get_domain(r["url"])
                new_sources.append({
                    "id": None,
                    "source_type": "NEWS",
                    "title": f"[NEWS — TIME-SENSITIVE] {r['title']}",
                    "url": r["url"],
                    "domain": domain,
                    "snippet": (r["snippet"] or "")[:1000],
                    "authors": [],
                    "publication_year": None,
                    "publication_date": r["published_date"],
                    "doi": None,
                    "citation_count": None,
                    "relevance_score": (r["score"] or 0.6) * 0.9,
                    "credibility_score": 0.60,
                    "full_content": r["snippet"],
                    "is_demo": False,
                })

        state["sources"] = state.get("sources", []) + new_sources
        duration = time.time() - start
        state["agent_statuses"]["news_research"] = {
            "name": "news_research", "status": "COMPLETED",
            "message": f"Found {len(new_sources)} news articles (time-sensitive).",
            "sources_found": len(new_sources), "claims_found": 0,
            "duration_seconds": duration, "error": None,
        }
        logger.info("[NewsResearch] Completed: %d articles.", len(new_sources))

    except Exception as exc:
        logger.error("[NewsResearch] Failed: %s", exc)
        duration = time.time() - start
        state["agent_statuses"]["news_research"] = {
            "name": "news_research", "status": "FAILED",
            "message": "News research failed.", "sources_found": 0,
            "claims_found": 0, "duration_seconds": duration, "error": str(exc),
        }
        state["errors"] = state.get("errors", []) + [f"News research failed: {exc}"]

    return state
