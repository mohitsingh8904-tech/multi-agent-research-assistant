"""
arXiv API integration for preprint research papers.
API docs: https://arxiv.org/help/api
No API key required.
"""

from __future__ import annotations

import logging
import xml.etree.ElementTree as ET
from typing import List, Optional
from urllib.parse import quote

import httpx

from app.academic.semantic_scholar import AcademicPaper

logger = logging.getLogger(__name__)

ARXIV_NS = "http://www.w3.org/2005/Atom"


class ArXivClient:
    """Client for the arXiv API."""

    BASE_URL = "http://export.arxiv.org/api/query"

    async def search_papers(self, query: str, limit: int = 10) -> List[AcademicPaper]:
        """Search arXiv for papers matching the query."""
        params = {
            "search_query": f"all:{query}",
            "start": 0,
            "max_results": min(limit, 50),
            "sortBy": "relevance",
            "sortOrder": "descending",
        }
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.get(self.BASE_URL, params=params)
                resp.raise_for_status()

            papers = self._parse_response(resp.text)
            logger.info("arXiv: '%s' → %d papers", query, len(papers))
            return papers

        except Exception as exc:
            logger.error("arXiv search error: %s", exc)
            return []

    def _parse_response(self, xml_text: str) -> List[AcademicPaper]:
        """Parse arXiv XML Atom response."""
        papers = []
        try:
            root = ET.fromstring(xml_text)
            ns = {"atom": ARXIV_NS}
            entries = root.findall("atom:entry", ns)
            for entry in entries:
                title_el = entry.find("atom:title", ns)
                title = title_el.text.strip().replace("\n", " ") if title_el is not None and title_el.text else ""
                if not title:
                    continue

                summary_el = entry.find("atom:summary", ns)
                abstract = summary_el.text.strip() if summary_el is not None and summary_el.text else None

                authors = []
                for author_el in entry.findall("atom:author", ns):
                    name_el = author_el.find("atom:name", ns)
                    if name_el is not None and name_el.text:
                        authors.append(name_el.text.strip())

                link_el = entry.find("atom:id", ns)
                url = link_el.text.strip() if link_el is not None and link_el.text else None

                published_el = entry.find("atom:published", ns)
                year = None
                if published_el is not None and published_el.text:
                    year_str = published_el.text[:4]
                    try:
                        year = int(year_str)
                    except ValueError:
                        pass

                # Extract DOI if present
                doi = None
                for link in entry.findall("atom:link", ns):
                    if link.get("title") == "doi":
                        doi = link.get("href", "").replace("https://doi.org/", "")

                papers.append(AcademicPaper(
                    title=title,
                    authors=authors[:5],
                    year=year,
                    abstract=abstract,
                    url=url,
                    doi=doi,
                    citation_count=None,
                    source="arxiv",
                    relevance_score=0.65,
                ))
        except ET.ParseError as exc:
            logger.error("arXiv XML parse error: %s", exc)
        return papers
