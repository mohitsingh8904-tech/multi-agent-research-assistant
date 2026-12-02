"""
LangGraph workflow nodes — thin wrappers that call agent implementations
and also update the database in real-time.
"""

from __future__ import annotations

import logging
from typing import Any

from app.agents.academic_research import run_academic_research
from app.agents.fact_checker import run_fact_checker
from app.agents.news_research import run_news_research
from app.agents.orchestrator import run_orchestrator
from app.agents.report_writer import run_report_writer
from app.agents.synthesizer import run_synthesizer
from app.agents.web_research import run_web_research
from app.graph.state import ResearchState
from app.rag.retriever import RAGRetriever

logger = logging.getLogger(__name__)


# Each node is an async function that takes and returns ResearchState.
# LangGraph expects this signature.

async def orchestrator_node(state: ResearchState) -> ResearchState:
    return await run_orchestrator(state)


async def web_research_node(state: ResearchState) -> ResearchState:
    return await run_web_research(state)


async def academic_research_node(state: ResearchState) -> ResearchState:
    return await run_academic_research(state)


async def news_research_node(state: ResearchState) -> ResearchState:
    return await run_news_research(state)


async def rag_retrieval_node(state: ResearchState) -> ResearchState:
    """
    RAG retrieval node — ingests collected sources into vector store
    and retrieves relevant context for the synthesis step.
    """
    logger.info("[RAG] Starting retrieval for research_id=%s", state["research_id"])

    state["agent_statuses"]["rag_retrieval"] = {
        "name": "rag_retrieval", "status": "RUNNING",
        "message": "Indexing sources and retrieving context...",
        "sources_found": 0, "claims_found": 0, "duration_seconds": None, "error": None,
    }

    try:
        import time
        start = time.time()
        retriever = RAGRetriever(collection_name=f"research_{state['research_id'][:8]}")
        sources = state.get("sources", [])

        # Ingest source texts
        total_chunks = 0
        for source in sources:
            text = source.get("full_content") or source.get("snippet") or ""
            if text and len(text) > 30:
                source_id = source.get("id") or f"src_{hash(source.get('url', source.get('title', '')))}"
                chunks = await retriever.ingest_text(
                    text=text,
                    source_id=source_id,
                    metadata={
                        "title": source.get("title", ""),
                        "source_type": source.get("source_type", "WEB"),
                    },
                )
                total_chunks += chunks

        # Retrieve relevant context
        if total_chunks > 0:
            context = await retriever.retrieve_context_string(state["user_query"], top_k=5)
        else:
            context = "No documents available for RAG retrieval."

        state["rag_context"] = context
        duration = time.time() - start
        state["agent_statuses"]["rag_retrieval"] = {
            "name": "rag_retrieval", "status": "COMPLETED",
            "message": f"Indexed {total_chunks} chunks, retrieved context.",
            "sources_found": len(sources), "claims_found": 0,
            "duration_seconds": duration, "error": None,
        }
        logger.info("[RAG] Completed: %d chunks indexed.", total_chunks)

    except Exception as exc:
        logger.error("[RAG] Failed: %s", exc, exc_info=True)
        state["rag_context"] = "RAG retrieval unavailable."
        state["agent_statuses"]["rag_retrieval"] = {
            "name": "rag_retrieval", "status": "FAILED",
            "message": "RAG retrieval failed.", "sources_found": 0,
            "claims_found": 0, "duration_seconds": None, "error": str(exc),
        }
        state["errors"] = state.get("errors", []) + [f"RAG failed: {exc}"]

    return state


async def fact_checker_node(state: ResearchState) -> ResearchState:
    return await run_fact_checker(state)


async def synthesizer_node(state: ResearchState) -> ResearchState:
    return await run_synthesizer(state)


async def report_writer_node(state: ResearchState) -> ResearchState:
    return await run_report_writer(state)
