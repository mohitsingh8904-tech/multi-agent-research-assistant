"""
Data Analysis Agent — analyzes numerical data found in sources.
Uses pandas and numpy for statistics.
Never invents data — only analyzes what was actually found.
"""

from __future__ import annotations

import logging
import re
import time
from typing import Any, Dict, List, Optional, Tuple

from app.graph.state import ResearchState

logger = logging.getLogger(__name__)


def _extract_numbers_from_text(text: str) -> List[Tuple[float, str, str]]:
    """
    Extract numbers and their context from text.
    Returns (value, metric type, context) tuples so unlike units are not mixed.
    """
    results = []
    # Match percentages like "30%", "25–35%", "55 percent"
    number = r"(\d[\d,]*(?:\.\d+)?)"
    patterns = [
        (rf"{number}\s*(?:%|percent\b)", "percentage"),
        (rf"{number}\s*(?:crore|lakh|million|billion|trillion|thousand|mn|bn|cr)\b", "scaled_value"),
        (rf"{number}\s*(?:times|×|x)\s*(?:faster|slower|more|less)", "multiplier"),
        (rf"{number}\s*(?:days?|weeks?|months?|hours?)\b", "time_value"),
    ]
    for pattern, label in patterns:
        for match in re.finditer(pattern, text, re.IGNORECASE):
            try:
                value = float(match.group(1).replace(",", ""))
                # Get surrounding context (30 chars each side)
                start = max(0, match.start() - 30)
                end = min(len(text), match.end() + 30)
                context = text[start:end].strip()
                results.append((value, label, context))
            except ValueError:
                pass
    return results


def _analyze_numerical_evidence(sources: List[Dict[str, Any]]) -> Optional[str]:
    """Summarize numeric observations by metric type without mixing unlike units."""
    observations: Dict[str, List[Tuple[float, str, str]]] = {}
    for source in sources:
        text = source.get("snippet", "") or source.get("full_content", "") or ""
        for value, metric_type, context in _extract_numbers_from_text(text):
            observations.setdefault(metric_type, []).append(
                (value, context, source.get("title", "Untitled source"))
            )

    if not observations:
        return None

    labels = {
        "percentage": "Percentages",
        "scaled_value": "Scaled values (for example, crore, million, or billion)",
        "multiplier": "Multipliers",
        "time_value": "Time values",
    }
    lines = ["**Numerical evidence (extracted from source text; not independently normalized)**", ""]
    for metric_type, values in observations.items():
        lines.append(f"- **{labels[metric_type]}:** {len(values)} observations")
        for value, context, title in values[:5]:
            excerpt = " ".join(context.split())
            lines.append(f"  - {value:g} — {title}: “{excerpt}”")
    lines.extend([
        "",
        "Values are grouped by metric type; currencies, time periods, and differently defined measures are not combined.",
    ])
    return "\n".join(lines)


async def run_data_analysis(state: ResearchState) -> ResearchState:
    """Data Analysis Agent node."""
    if "data_analysis" not in state.get("selected_agents", []):
        state["agent_statuses"]["data_analysis"] = {
            "name": "data_analysis", "status": "SKIPPED",
            "message": "Not selected for this query.", "sources_found": 0,
            "claims_found": 0, "duration_seconds": 0, "error": None,
        }
        return state

    start = time.time()
    logger.info("[DataAnalysis] Starting.")

    state["agent_statuses"]["data_analysis"] = {
        "name": "data_analysis", "status": "RUNNING",
        "message": "Analyzing numerical data from sources...", "sources_found": 0,
        "claims_found": 0, "duration_seconds": None, "error": None,
    }

    try:
        sources = state.get("sources", [])
        if not sources:
            state["data_analysis_result"] = "Insufficient data available for analysis."
        else:
            analysis = _analyze_numerical_evidence(sources)
            if analysis:
                state["data_analysis_result"] = analysis
            else:
                state["data_analysis_result"] = (
                    "Insufficient numerical data found in the collected sources "
                    "to perform meaningful statistical analysis."
                )

        duration = time.time() - start
        state["agent_statuses"]["data_analysis"] = {
            "name": "data_analysis", "status": "COMPLETED",
            "message": "Data analysis complete.", "sources_found": 0,
            "claims_found": 0, "duration_seconds": duration, "error": None,
        }
        logger.info("[DataAnalysis] Completed.")

    except Exception as exc:
        logger.error("[DataAnalysis] Failed: %s", exc)
        duration = time.time() - start
        state["agent_statuses"]["data_analysis"] = {
            "name": "data_analysis", "status": "FAILED",
            "message": "Data analysis failed.", "sources_found": 0,
            "claims_found": 0, "duration_seconds": duration, "error": str(exc),
        }
        state["data_analysis_result"] = "Data analysis could not be completed due to an error."
        state["errors"] = state.get("errors", []) + [f"Data analysis failed: {exc}"]

    return state
