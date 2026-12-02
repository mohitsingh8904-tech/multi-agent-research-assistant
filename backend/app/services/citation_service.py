"""
Citation service — formats citations for reports.
"""
from __future__ import annotations
from typing import Any, Dict, List


def format_apa_citation(source: Dict[str, Any], number: int) -> str:
    """Format a source as an APA-style citation."""
    parts = []

    # Authors
    authors = source.get("authors", [])
    if authors:
        if len(authors) == 1:
            parts.append(authors[0])
        elif len(authors) <= 3:
            parts.append(", ".join(authors[:-1]) + f", & {authors[-1]}")
        else:
            parts.append(f"{authors[0]} et al.")

    # Year
    year = source.get("publication_year")
    if year:
        parts.append(f"({year})")

    # Title
    title = source.get("title", "Untitled")
    parts.append(f"*{title}*")

    # Journal/venue
    domain = source.get("domain", "")
    if domain:
        parts.append(domain)

    # URL
    url = source.get("url", "")
    if url:
        parts.append(url)

    return f"[{number}] " + ". ".join(parts)


def format_references(sources: List[Dict[str, Any]]) -> str:
    """Format all sources as a references section."""
    lines = ["## References\n"]
    for i, source in enumerate(sources, 1):
        citation = format_apa_citation(source, i)
        lines.append(citation)
        if source.get("is_demo"):
            lines[-1] += " [SIMULATED DEMO DATA]"
    return "\n\n".join(lines)
