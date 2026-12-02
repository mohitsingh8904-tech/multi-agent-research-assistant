"""Tavily search provider."""
from __future__ import annotations
import logging
from typing import List
import httpx
from app.config import settings
from app.search.base import BaseSearchProvider, SearchResult

logger = logging.getLogger(__name__)


class TavilySearchProvider(BaseSearchProvider):
    BASE_URL = "https://api.tavily.com/search"

    def __init__(self):
        self.api_key = settings.tavily_api_key

    async def is_available(self) -> bool:
        return bool(self.api_key)

    async def search(self, query: str, num_results: int = 10) -> List[SearchResult]:
        if not self.api_key:
            raise RuntimeError("TAVILY_API_KEY is not set.")
        payload = {
            "api_key": self.api_key,
            "query": query,
            "max_results": min(num_results, 20),
            "include_raw_content": False,
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(self.BASE_URL, json=payload)
            resp.raise_for_status()
            data = resp.json()
        results = []
        for item in data.get("results", []):
            url = item.get("url", "")
            results.append(SearchResult(
                title=item.get("title", "Untitled"),
                url=url,
                snippet=item.get("content", ""),
                domain=self._extract_domain(url),
                published_date=item.get("published_date"),
                score=item.get("score", 0.5),
            ))
        return results
