"""
OpenAlex API integration.
API docs: https://docs.openalex.org/
No API key required. Email politely requested.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

import httpx

from app.academic.semantic_scholar import AcademicPaper
from app.config import settings

logger = logging.getLogger(__name__)


class OpenAlexClient:
    """Client for the OpenAlex open academic graph."""

    BASE_URL = "https://api.openalex.org"

    def __init__(self):
        self.email = settings.openalex_email or "research@example.com"

    async def search_papers(self, query: str, limit: int = 10) -> List[AcademicPaper]:
        """Search OpenAlex for academic papers."""
        params = {
            "search": query,
            "per-page": min(limit, 25),
            "mailto": self.email,
        }
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.get(f"{self.BASE_URL}/works", params=params)
                resp.raise_for_status()
                data = resp.json()

            papers = []
            for item in data.get("results", []):
                paper = self._parse_work(item)
                if paper:
                    papers.append(paper)
            logger.info("OpenAlex: '%s' → %d papers", query, len(papers))
            return papers

        except Exception as exc:
            logger.error("OpenAlex error: %s", exc)
            return []

    def _parse_work(self, item: Dict[str, Any]) -> Optional[AcademicPaper]:
        """Parse an OpenAlex work into an AcademicPaper."""
        title = item.get("title") or ""
        title = title.strip()
        if not title:
            return None

        authors = []
        for auth in item.get("authorships", [])[:5]:
            author_obj = auth.get("author") or {}
            name = author_obj.get("display_name", "")
            if name:
                authors.append(name)

        year = item.get("publication_year")
        abstract = None  # OpenAlex inverted-index abstract requires reconstruction
        inverted = item.get("abstract_inverted_index")
        if inverted:
            abstract = self._reconstruct_abstract(inverted)

        doi = item.get("doi", "")
        if doi:
            doi = doi.replace("https://doi.org/", "")

        url = item.get("primary_location", {}) or {}
        landing_page = url.get("landing_page_url")
        oa_url = url.get("pdf_url")
        final_url = landing_page or oa_url

        if not final_url and doi:
            final_url = f"https://doi.org/{doi}"

        citation_count = item.get("cited_by_count")
        venue_obj = item.get("primary_location", {}) or {}
        source_obj = venue_obj.get("source") or {}
        venue = source_obj.get("display_name")

        return AcademicPaper(
            title=title,
            authors=authors,
            year=year,
            abstract=abstract,
            url=final_url,
            doi=doi or None,
            citation_count=citation_count,
            source="openalex",
            venue=venue,
            relevance_score=0.65,
        )

    @staticmethod
    def _reconstruct_abstract(inverted_index: Dict[str, List[int]]) -> str:
        """Reconstruct abstract text from OpenAlex inverted index."""
        try:
            words = {}
            for word, positions in inverted_index.items():
                for pos in positions:
                    words[pos] = word
            return " ".join(words[i] for i in sorted(words))
        except Exception:
            return ""
