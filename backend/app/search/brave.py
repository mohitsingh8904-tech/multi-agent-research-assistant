"""
Brave Search API provider.
Docs: https://api.search.brave.com/app/documentation/web-search/get-started
"""

from __future__ import annotations

import logging
from typing import List

import httpx

from app.config import settings
from app.search.base import BaseSearchProvider, SearchResult

logger = logging.getLogger(__name__)


class BraveSearchProvider(BaseSearchProvider):
    """Brave Search API provider."""

    BASE_URL = "https://api.search.brave.com/res/v1/web/search"

    def __init__(self):
        self.api_key = settings.brave_api_key

    async def is_available(self) -> bool:
        return bool(self.api_key)

    async def search(self, query: str, num_results: int = 10) -> List[SearchResult]:
        """Search using Brave Search API."""
        if not self.api_key:
            raise RuntimeError(
                "BRAVE_API_KEY is not set. "
                "Please configure it in your .env file or enable DEMO_MODE."
            )

        headers = {
            "Accept": "application/json",
            "Accept-Encoding": "gzip",
            "X-Subscription-Token": self.api_key,
        }
        params = {
            "q": query,
            "count": min(num_results, 20),
            "safesearch": "moderate",
            "text_decorations": False,
        }

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.get(self.BASE_URL, headers=headers, params=params)
                resp.raise_for_status()
                data = resp.json()

            results: List[SearchResult] = []
            web_results = data.get("web", {}).get("results", [])
            for item in web_results:
                url = item.get("url", "")
                results.append(
                    SearchResult(
                        title=item.get("title", "Untitled"),
                        url=url,
                        snippet=item.get("description", ""),
                        domain=self._extract_domain(url),
                        published_date=item.get("age"),
                        score=0.7,  # Brave doesn't provide relevance scores directly
                    )
                )
            logger.info("Brave Search: '%s' → %d results", query, len(results))
            return results

        except httpx.HTTPStatusError as exc:
            logger.error("Brave Search HTTP error %s: %s", exc.response.status_code, exc)
            raise RuntimeError(f"Brave Search failed (HTTP {exc.response.status_code})") from exc
        except Exception as exc:
            logger.error("Brave Search error: %s", exc)
            raise RuntimeError(f"Brave Search failed: {exc}") from exc
