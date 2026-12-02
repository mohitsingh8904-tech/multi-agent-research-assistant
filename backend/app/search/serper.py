"""Serper (Google Search) provider."""
from __future__ import annotations
import logging
from typing import List
import httpx
from app.config import settings
from app.search.base import BaseSearchProvider, SearchResult
from app.search.tavily import TavilySearchProvider

logger = logging.getLogger(__name__)


class SerperSearchProvider(BaseSearchProvider):
    BASE_URL = "https://google.serper.dev/search"

    def __init__(self):
        self.api_key = settings.serper_api_key

    async def is_available(self) -> bool:
        return bool(self.api_key)

    async def search(self, query: str, num_results: int = 10) -> List[SearchResult]:
        if not self.api_key:
            raise RuntimeError("SERPER_API_KEY is not set.")
        headers = {"X-API-KEY": self.api_key, "Content-Type": "application/json"}
        payload = {"q": query, "num": min(num_results, 20)}
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(self.BASE_URL, json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()
        results = []
        for item in data.get("organic", []):
            url = item.get("link", "")
            results.append(SearchResult(
                title=item.get("title", "Untitled"),
                url=url,
                snippet=item.get("snippet", ""),
                domain=self._extract_domain(url),
                published_date=item.get("date"),
                score=0.6,
            ))
        return results


def get_search_provider() -> BaseSearchProvider:
    """Return the configured search provider."""
    provider = settings.search_provider.lower()
    if provider == "brave":
        from app.search.brave import BraveSearchProvider
        return BraveSearchProvider()
    elif provider == "tavily":
        return TavilySearchProvider()
    elif provider == "serper":
        return SerperSearchProvider()
    else:
        logger.warning("Unknown SEARCH_PROVIDER '%s'. Defaulting to Brave.", provider)
        from app.search.brave import BraveSearchProvider
        return BraveSearchProvider()
