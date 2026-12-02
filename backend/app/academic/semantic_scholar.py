"""
Semantic Scholar API integration.
API docs: https://api.semanticscholar.org/api-docs/
Free tier available — API key optional but recommended.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


@dataclass
class AcademicPaper:
    """Represents an academic paper from any source."""
    title: str
    authors: List[str]
    year: Optional[int]
    abstract: Optional[str]
    url: Optional[str]
    doi: Optional[str]
    citation_count: Optional[int]
    source: str  # "semantic_scholar" | "openalex" | "arxiv" | "crossref"
    paper_id: Optional[str] = None
    venue: Optional[str] = None
    relevance_score: float = 0.5


class SemanticScholarClient:
    """Client for Semantic Scholar Academic Graph API."""

    BASE_URL = "https://api.semanticscholar.org/graph/v1"
    FIELDS = "title,authors,year,abstract,externalIds,citationCount,venue,openAccessPdf,url"

    def __init__(self):
        self.api_key = settings.semantic_scholar_api_key
        self.headers = {}
        if self.api_key:
            self.headers["x-api-key"] = self.api_key

    async def search_papers(self, query: str, limit: int = 10) -> List[AcademicPaper]:
        """Search for academic papers related to a query."""
        params = {
            "query": query,
            "limit": min(limit, 100),
            "fields": self.FIELDS,
        }
        try:
            async with httpx.AsyncClient(timeout=30.0, headers=self.headers) as client:
                resp = await client.get(f"{self.BASE_URL}/paper/search", params=params)
                resp.raise_for_status()
                data = resp.json()

            papers = []
            for item in data.get("data", []):
                paper = self._parse_paper(item)
                if paper:
                    papers.append(paper)
            logger.info("Semantic Scholar: '%s' → %d papers", query, len(papers))
            return papers

        except httpx.HTTPStatusError as exc:
            logger.error("Semantic Scholar HTTP error %s: %s", exc.response.status_code, exc)
            return []
        except Exception as exc:
            logger.error("Semantic Scholar error: %s", exc)
            return []

    def _parse_paper(self, item: Dict[str, Any]) -> Optional[AcademicPaper]:
        """Parse a paper from Semantic Scholar API response."""
        title = item.get("title", "").strip()
        if not title:
            return None

        authors = [
            a.get("name", "") for a in item.get("authors", []) if a.get("name")
        ]
        external_ids = item.get("externalIds") or {}
        doi = external_ids.get("DOI")

        # Prefer open-access PDF URL, then general URL
        url = None
        oa_pdf = item.get("openAccessPdf")
        if oa_pdf and isinstance(oa_pdf, dict):
            url = oa_pdf.get("url")
        if not url:
            ss_id = item.get("paperId", "")
            if ss_id:
                url = f"https://www.semanticscholar.org/paper/{ss_id}"

        return AcademicPaper(
            title=title,
            authors=authors[:5],  # limit to 5 authors
            year=item.get("year"),
            abstract=item.get("abstract"),
            url=url,
            doi=doi,
            citation_count=item.get("citationCount"),
            source="semantic_scholar",
            paper_id=item.get("paperId"),
            venue=item.get("venue"),
            relevance_score=0.7,
        )
