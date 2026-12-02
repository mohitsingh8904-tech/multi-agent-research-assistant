"""
Base search provider interface.
All web search providers must implement this interface.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class SearchResult:
    """A single search result."""
    title: str
    url: str
    snippet: str
    domain: Optional[str] = None
    published_date: Optional[str] = None
    score: float = 0.5  # relevance score 0-1


class BaseSearchProvider(ABC):
    """Abstract base for all web search providers."""

    @abstractmethod
    async def search(self, query: str, num_results: int = 10) -> List[SearchResult]:
        """Perform a web search and return results."""
        ...

    @abstractmethod
    async def is_available(self) -> bool:
        """Check if this provider is configured."""
        ...

    def _extract_domain(self, url: str) -> str:
        """Extract the domain from a URL."""
        try:
            from urllib.parse import urlparse
            return urlparse(url).netloc.replace("www.", "")
        except Exception:
            return ""
