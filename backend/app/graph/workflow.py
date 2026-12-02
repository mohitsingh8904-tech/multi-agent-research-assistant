"""
LangGraph workflow definition for the Multi-Agent Research Assistant.

Graph structure:
  orchestrator
      |
  [web_research, academic_research, news_research]  (concurrent)
      |
  rag_retrieval
      |
  fact_checker
      |
  synthesizer
      |
  report_writer
"""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any, Dict, Optional

from app.graph.nodes import (
    academic_research_node,
    fact_checker_node,
    news_research_node,
    orchestrator_node,
    rag_retrieval_node,
    report_writer_node,
    synthesizer_node,
    web_research_node,
)
from app.graph.state import ResearchState

logger = logging.getLogger(__name__)


def _initial_agent_statuses() -> Dict[str, Any]:
    """Create initial WAITING status for all agents."""
    agent_names = [
        "orchestrator", "web_research", "academic_research", "news_research",
        "rag_retrieval", "fact_checker", "synthesizer", "report_writer",
    ]
    return {
        name: {
            "name": name,
            "status": "WAITING",
            "message": "Waiting to start...",
            "sources_found": 0,
            "claims_found": 0,
            "duration_seconds": None,
            "error": None,
        }
        for name in agent_names
    }


def create_initial_state(
    research_id: str,
    user_id: str,
    user_query: str,
    depth: str = "STANDARD",
    source_types: Optional[list] = None,
    is_demo: bool = False,
) -> ResearchState:
    """Create the initial state for a new research run."""
    return ResearchState(
        research_id=research_id,
        user_id=user_id,
        user_query=user_query,
        depth=depth,
        source_types=source_types or ["ALL"],
        is_demo=is_demo,
        research_plan=None,
        research_tasks=[],
        selected_agents=[],
        agent_statuses=_initial_agent_statuses(),
        sources=[],
        rag_context="",
        claims=[],
        conflicts=[],
        data_analysis_result=None,
        synthesis=None,
        report_title="",
        report_sections={},
        report_markdown="",
        errors=[],
        warnings=[],
        total_sources=0,
        verified_claims=0,
        start_time=time.time(),
        status="RUNNING",
    )


async def _publish_progress(state: ResearchState, callback) -> bool:
    if callback is None:
        return False
    try:
        return bool(await callback(state))
    except Exception:
        logger.exception("Unable to persist live research progress.")
        return False


async def _run_stage(state: ResearchState, name: str, node, callback) -> ResearchState:
    status = state["agent_statuses"].get(name, {})
    status.update({"name": name, "status": "RUNNING", "message": f"{name.replace('_', ' ').title()} is working...", "error": None})
    state["agent_statuses"][name] = status
    if await _publish_progress(state, callback):
        state["status"] = "CANCELLED"
        return state
    result = await node(state)
    if await _publish_progress(result, callback):
        result["status"] = "CANCELLED"
    return result


async def run_research_workflow(state: ResearchState, progress_callback=None) -> ResearchState:
    """Run the agent pipeline and persist each stage so clients can poll live status."""
    logger.info("=== Starting Research Workflow [%s] ===", state["research_id"])
    try:
        await _publish_progress(state, progress_callback)
        state = await _run_stage(state, "orchestrator", orchestrator_node, progress_callback)
        if state.get("status") == "CANCELLED":
            return state

        selected = set(state.get("selected_agents", []))
        research_agents = [
            ("web_research", web_research_node),
            ("academic_research", academic_research_node),
            ("news_research", news_research_node),
        ]
        tasks = []
        task_names = []
        for name, node in research_agents:
            if name in selected:
                status = state["agent_statuses"][name]
                status.update({"status": "RUNNING", "message": f"{name.replace('_', ' ').title()} is searching live sources...", "error": None})
                tasks.append(node({**state, "agent_statuses": dict(state["agent_statuses"]), "sources": list(state.get("sources", [])), "errors": list(state.get("errors", []))}))
                task_names.append(name)
            else:
                state["agent_statuses"][name].update({"status": "SKIPPED", "message": "Not selected by the research plan.", "duration_seconds": 0})
        if await _publish_progress(state, progress_callback):
            state["status"] = "CANCELLED"
            return state

        if tasks:
            results = await asyncio.gather(*tasks, return_exceptions=True)
            new_sources = []
            for name, result in zip(task_names, results):
                if isinstance(result, Exception):
                    logger.error("Research stage %s failed: %s", name, result)
                    state["agent_statuses"][name].update({"status": "FAILED", "message": "This source search failed.", "error": str(result)})
                    state["errors"].append(f"{name} failed: {result}")
                    continue
                new_sources.extend(result.get("sources", []))
                agent_status = result.get("agent_statuses", {}).get(name)
                if agent_status:
                    state["agent_statuses"][name] = agent_status
                state["errors"].extend(result.get("errors", []))
            seen = set()
            state["sources"] = []
            for source in new_sources:
                key = source.get("url") or source.get("title", "")
                if key and key not in seen:
                    seen.add(key)
                    state["sources"].append(source)
        if await _publish_progress(state, progress_callback):
            state["status"] = "CANCELLED"
            return state

        for name, node in [
            ("rag_retrieval", rag_retrieval_node),
            ("fact_checker", fact_checker_node),
            ("synthesizer", synthesizer_node),
            ("report_writer", report_writer_node),
        ]:
            state = await _run_stage(state, name, node, progress_callback)
            if state.get("status") == "CANCELLED":
                break

        if state.get("status") == "CANCELLED":
            return state
        if state["agent_statuses"].get("report_writer", {}).get("status") == "FAILED":
            state["status"] = "FAILED"
        else:
            state["status"] = "COMPLETED"
        logger.info("=== Research Workflow %s [%s] | %d sources | %d claims ===", state["status"], state["research_id"], len(state.get("sources", [])), len(state.get("claims", [])))
    except Exception as exc:
        logger.error("Research workflow FAILED [%s]: %s", state["research_id"], exc, exc_info=True)
        state["status"] = "FAILED"
        state["errors"] = state.get("errors", []) + [f"Workflow failed: {exc}"]
    await _publish_progress(state, progress_callback)
    return state

# ── Try to use LangGraph if available; fall back to sequential execution ───────

try:
    from langgraph.graph import StateGraph, END

    def build_langgraph() -> StateGraph:
        """Build the LangGraph state machine."""
        graph = StateGraph(ResearchState)

        # Add nodes
        graph.add_node("orchestrator", orchestrator_node)
        graph.add_node("web_research", web_research_node)
        graph.add_node("academic_research", academic_research_node)
        graph.add_node("news_research", news_research_node)
        graph.add_node("rag_retrieval", rag_retrieval_node)
        graph.add_node("fact_checker", fact_checker_node)
        graph.add_node("synthesizer", synthesizer_node)
        graph.add_node("report_writer", report_writer_node)

        # Define edges
        graph.set_entry_point("orchestrator")
        graph.add_edge("orchestrator", "web_research")
        graph.add_edge("orchestrator", "academic_research")
        graph.add_edge("orchestrator", "news_research")
        graph.add_edge("web_research", "rag_retrieval")
        graph.add_edge("academic_research", "rag_retrieval")
        graph.add_edge("news_research", "rag_retrieval")
        graph.add_edge("rag_retrieval", "fact_checker")
        graph.add_edge("fact_checker", "synthesizer")
        graph.add_edge("synthesizer", "report_writer")
        graph.add_edge("report_writer", END)

        return graph.compile()

    _LANGGRAPH_AVAILABLE = True
    logger.info("LangGraph available — using StateGraph workflow.")

except ImportError:
    _LANGGRAPH_AVAILABLE = False
    logger.warning("LangGraph not installed. Using sequential workflow fallback.")
