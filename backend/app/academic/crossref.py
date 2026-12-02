"""
Crossref API integration for DOI-based paper metadata.
API docs: https://www.crossref.org/documentation/retrieve-metadata/rest-api/
No API key required.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

import httpx

from app.academic.semantic_scholar import AcademicPaper

logger = logging.getLogger(__name__)


class CrossrefClient:
    """Client for the Crossref Metadata API."""

    BASE_URL = "https://api.crossref.org/works"

    async def search_papers(self, query: str, limit: int = 10) -> List[AcademicPaper]:
        """Search Crossref for papers."""
        params = {
            "query": query,
            "rows": min(limit, 25),
            "select": "DOI,title,author,published,abstract,URL,is-referenced-by-count,container-title",
        }
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.get(self.BASE_URL, params=params)
                resp.raise_for_status()
                data = resp.json()

            papers = []
            for item in data.get("message", {}).get("items", []):
                paper = self._parse_item(item)
                if paper:
                    papers.append(paper)
            logger.info("Crossref: '%s' → %d papers", query, len(papers))
            return papers

        except Exception as exc:
            logger.error("Crossref error: %s", exc)
            return []

    def _parse_item(self, item: Dict[str, Any]) -> Optional[AcademicPaper]:
        """Parse Crossref item into AcademicPaper."""
        titles = item.get("title", [])
        title = titles[0].strip() if titles else ""
        if not title:
            return None

        authors = []
        for auth in item.get("author", [])[:5]:
            given = auth.get("given", "")
            family = auth.get("family", "")
            name = f"{given} {family}".strip()
            if name:
                authors.append(name)

        # Extract year from published date-parts
        year = None
        published = item.get("published") or item.get("published-print") or item.get("published-online")
        if published:
            parts = published.get("date-parts", [[]])
            if parts and parts[0]:
                year = parts[0][0]

        doi = item.get("DOI", "")
        url = item.get("URL") or (f"https://doi.org/{doi}" if doi else None)

        # Container = journal/conference name
        container = item.get("container-title", [])
        venue = container[0] if container else None

        return AcademicPaper(
            title=title,
            authors=authors,
            year=year,
            abstract=item.get("abstract"),  # often HTML-wrapped in Crossref
            url=url,
            doi=doi or None,
            citation_count=item.get("is-referenced-by-count"),
            source="crossref",
            venue=venue,
            relevance_score=0.6,
        )
