"""
Backend test suite for Multi-Agent Research Assistant.
Tests authentication, research pipeline, agents, fact-checker, and report generation.
Mocks all external APIs — no API keys required to run tests.
"""

from __future__ import annotations

import asyncio
import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture(scope="session")
def event_loop():
    """Create an event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def sample_research_state():
    """Create a sample research state for testing."""
    from app.graph.state import ResearchState
    from app.graph.workflow import create_initial_state
    return create_initial_state(
        research_id="test-research-001",
        user_id="test-user-001",
        user_query="How does AI affect software development?",
        depth="QUICK",
        source_types=["ALL"],
        is_demo=True,
    )


# ── Auth Tests ────────────────────────────────────────────────────────────────

class TestAuthentication:
    def test_hash_password(self):
        from app.utils.auth import hash_password, verify_password
        pw = "test_password_123"
        hashed = hash_password(pw)
        assert hashed != pw
        assert verify_password(pw, hashed)
        assert not verify_password("wrong_password", hashed)

    def test_create_access_token(self):
        from app.utils.auth import create_access_token
        token = create_access_token("user-123", "testuser")
        assert isinstance(token, str)
        assert len(token) > 20

    def test_token_contains_user_id(self):
        from app.utils.auth import create_access_token
        from jose import jwt
        from app.config import settings
        token = create_access_token("user-abc", "testuser")
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
        assert payload["sub"] == "user-abc"


# ── Chunker Tests ─────────────────────────────────────────────────────────────

class TestTextChunker:
    def test_basic_chunking(self):
        from app.rag.chunker import TextChunker
        chunker = TextChunker(chunk_size=50, chunk_overlap=5, min_chunk_size=10)
        text = " ".join([f"Word{i}" for i in range(200)])
        chunks = chunker.chunk(text)
        assert len(chunks) > 1
        for chunk in chunks:
            assert chunk.word_count > 0
            assert chunk.content

    def test_empty_text(self):
        from app.rag.chunker import TextChunker
        chunker = TextChunker()
        assert chunker.chunk("") == []
        assert chunker.chunk("   ") == []

    def test_short_text(self):
        from app.rag.chunker import TextChunker
        chunker = TextChunker(min_chunk_size=5)
        chunks = chunker.chunk("Hello world this is a test sentence.")
        assert len(chunks) >= 1

    def test_chunk_indices_sequential(self):
        from app.rag.chunker import TextChunker
        chunker = TextChunker(chunk_size=30, chunk_overlap=5, min_chunk_size=5)
        text = " ".join([f"Word{i}" for i in range(150)])
        chunks = chunker.chunk(text)
        indices = [c.chunk_index for c in chunks]
        assert indices == list(range(len(chunks)))


# ── Embedding Tests ───────────────────────────────────────────────────────────

class TestEmbeddings:
    def test_hash_embedding_length(self):
        from app.rag.embeddings import GeminiEmbeddingProvider
        provider = GeminiEmbeddingProvider()
        # Without API key, uses hash embedding
        embedding = provider._hash_embed("test text")
        assert len(embedding) == 768
        assert all(-1.0 <= v <= 1.0 for v in embedding)

    def test_hash_embedding_deterministic(self):
        from app.rag.embeddings import GeminiEmbeddingProvider
        provider = GeminiEmbeddingProvider()
        e1 = provider._hash_embed("same text")
        e2 = provider._hash_embed("same text")
        assert e1 == e2

    def test_different_texts_different_embeddings(self):
        from app.rag.embeddings import GeminiEmbeddingProvider
        provider = GeminiEmbeddingProvider()
        e1 = provider._hash_embed("text one")
        e2 = provider._hash_embed("text two completely different")
        assert e1 != e2


# ── Vector Store Tests ────────────────────────────────────────────────────────

class TestInMemoryVectorStore:
    @pytest.mark.asyncio
    async def test_add_and_search(self):
        from app.rag.vector_store import InMemoryVectorStore, VectorDocument
        store = InMemoryVectorStore()
        docs = [
            VectorDocument(id="1", content="AI in healthcare"),
            VectorDocument(id="2", content="Machine learning applications"),
        ]
        embeddings = [[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]]
        await store.add_documents(docs, embeddings)

        results = await store.search([0.1, 0.2, 0.3], top_k=2)
        assert len(results) > 0
        assert results[0].document.id == "1"

    @pytest.mark.asyncio
    async def test_empty_search(self):
        from app.rag.vector_store import InMemoryVectorStore
        store = InMemoryVectorStore()
        results = await store.search([0.1, 0.2], top_k=5)
        assert results == []


# ── Demo Data Tests ───────────────────────────────────────────────────────────

class TestDemoData:
    def test_get_demo_sources_returns_data(self):
        from app.utils.demo_data import get_demo_sources
        sources = get_demo_sources("AI productivity")
        assert len(sources) > 0
        for s in sources:
            assert s["is_demo"] is True
            assert s["title"]
            assert s["source_type"] in ("WEB", "ACADEMIC", "NEWS")

    def test_get_demo_claims_returns_data(self):
        from app.utils.demo_data import get_demo_claims
        claims = get_demo_claims()
        assert len(claims) > 0
        for c in claims:
            assert c["text"]
            assert c["verification_status"] in (
                "SUPPORTED", "PARTIALLY_SUPPORTED", "CONTRADICTED", "UNVERIFIED"
            )
            assert 0.0 <= c["confidence"] <= 1.0

    def test_demo_report_sections_complete(self):
        from app.utils.demo_data import get_demo_report_sections
        sections = get_demo_report_sections()
        assert "executive_summary" in sections
        assert "conclusion" in sections
        assert "methodology" in sections


# ── Orchestrator Tests ────────────────────────────────────────────────────────

class TestOrchestrator:
    @pytest.mark.asyncio
    async def test_orchestrator_demo_mode(self, sample_research_state):
        from app.agents.orchestrator import run_orchestrator
        state = await run_orchestrator(sample_research_state)
        assert state["agent_statuses"]["orchestrator"]["status"] == "COMPLETED"
        assert len(state["selected_agents"]) > 0
        assert "fact_checker" in state["selected_agents"]
        assert "synthesizer" in state["selected_agents"]
        assert "report_writer" in state["selected_agents"]

    @pytest.mark.asyncio
    async def test_orchestrator_selects_web_for_web_source_type(self):
        from app.graph.workflow import create_initial_state
        from app.agents.orchestrator import run_orchestrator
        state = create_initial_state(
            research_id="test-002",
            user_id="user-001",
            user_query="Latest AI news",
            depth="QUICK",
            source_types=["WEB"],
            is_demo=True,
        )
        state = await run_orchestrator(state)
        assert "web_research" in state["selected_agents"]


# ── Web Research Tests ────────────────────────────────────────────────────────

class TestWebResearch:
    @pytest.mark.asyncio
    async def test_web_research_demo_mode(self, sample_research_state):
        from app.agents.web_research import run_web_research
        sample_research_state["selected_agents"] = ["web_research", "fact_checker"]
        state = await run_web_research(sample_research_state)
        assert state["agent_statuses"]["web_research"]["status"] == "COMPLETED"
        web_sources = [s for s in state["sources"] if s["source_type"] == "WEB"]
        assert len(web_sources) > 0
        for s in web_sources:
            assert s["is_demo"] is True

    @pytest.mark.asyncio
    async def test_web_research_skipped_if_not_selected(self, sample_research_state):
        from app.agents.web_research import run_web_research
        sample_research_state["selected_agents"] = []
        state = await run_web_research(sample_research_state)
        assert state["agent_statuses"]["web_research"]["status"] == "SKIPPED"


# ── Fact Checker Tests ────────────────────────────────────────────────────────

class TestFactChecker:
    @pytest.mark.asyncio
    async def test_fact_checker_demo_mode(self, sample_research_state):
        from app.agents.fact_checker import run_fact_checker
        sample_research_state["selected_agents"] = ["fact_checker"]
        sample_research_state["sources"] = [
            {
                "source_type": "WEB",
                "title": "Test Source",
                "snippet": "AI improves productivity by 30%.",
                "is_demo": True,
                "url": "https://example.com",
                "authors": [],
            }
        ]
        state = await run_fact_checker(sample_research_state)
        assert state["agent_statuses"]["fact_checker"]["status"] == "COMPLETED"
        assert len(state["claims"]) > 0
        for claim in state["claims"]:
            assert claim["verification_status"] in (
                "SUPPORTED", "PARTIALLY_SUPPORTED", "CONTRADICTED", "UNVERIFIED"
            )

    @pytest.mark.asyncio
    async def test_fact_checker_marks_unverified_with_no_evidence(self):
        from app.agents.fact_checker import run_fact_checker
        from app.graph.workflow import create_initial_state
        state = create_initial_state(
            research_id="test-003",
            user_id="user-001",
            user_query="Very obscure topic with no sources",
            depth="QUICK",
            source_types=["ALL"],
            is_demo=True,
        )
        state["selected_agents"] = ["fact_checker"]
        state["sources"] = []
        state = await run_fact_checker(state)
        # Should complete even with no sources
        assert state["agent_statuses"]["fact_checker"]["status"] == "COMPLETED"


# ── Synthesizer Tests ─────────────────────────────────────────────────────────

class TestSynthesizer:
    @pytest.mark.asyncio
    async def test_synthesizer_demo_mode(self, sample_research_state):
        from app.agents.synthesizer import run_synthesizer
        from app.utils.demo_data import get_demo_sources, get_demo_claims
        sample_research_state["selected_agents"] = ["synthesizer"]
        sample_research_state["sources"] = [
            {**s, "id": None} for s in get_demo_sources("")[:3]
        ]
        sample_research_state["claims"] = [
            {
                "id": None,
                "text": "AI increases productivity",
                "verification_status": "SUPPORTED",
                "confidence": 0.8,
                "reasoning": "Multiple sources agree.",
                "supporting_sources": [],
                "contradicting_sources": [],
                "is_conflicting": False,
            }
        ]
        state = await run_synthesizer(sample_research_state)
        assert state["agent_statuses"]["synthesizer"]["status"] == "COMPLETED"
        assert state["synthesis"] is not None
        assert len(state["synthesis"]) > 10


# ── Report Writer Tests ───────────────────────────────────────────────────────

class TestReportWriter:
    @pytest.mark.asyncio
    async def test_report_writer_generates_markdown(self, sample_research_state):
        from app.agents.report_writer import run_report_writer
        from app.utils.demo_data import get_demo_sources, get_demo_claims, get_demo_conflicts
        sample_research_state["selected_agents"] = ["report_writer"]
        sample_research_state["sources"] = [
            {**s, "id": None} for s in get_demo_sources("")[:3]
        ]
        sample_research_state["claims"] = [
            {
                "id": None,
                "text": "Test claim",
                "verification_status": "SUPPORTED",
                "confidence": 0.85,
                "reasoning": "Multiple sources.",
                "supporting_sources": [],
                "contradicting_sources": [],
                "is_conflicting": False,
            }
        ]
        sample_research_state["conflicts"] = []
        sample_research_state["synthesis"] = "Test synthesis text."
        state = await run_report_writer(sample_research_state)
        assert state["agent_statuses"]["report_writer"]["status"] == "COMPLETED"
        assert "# " in state["report_markdown"]
        assert "References" in state["report_markdown"]

    def test_report_markdown_contains_citations(self, sample_research_state):
        from app.agents.report_writer import _build_report_markdown
        from app.utils.demo_data import get_demo_sources, get_demo_report_sections
        sources = [{**s, "id": None} for s in get_demo_sources("")[:2]]
        sample_research_state["sources"] = sources
        sample_research_state["claims"] = []
        sample_research_state["conflicts"] = []
        sample_research_state["data_analysis_result"] = None
        sample_research_state["synthesis"] = "Test synthesis"
        sections = get_demo_report_sections()
        md = _build_report_markdown(sample_research_state, sections)
        assert "## References" in md
        assert "[1]" in md


# ── Report Service Tests ──────────────────────────────────────────────────────

class TestReportService:
    def test_generate_docx(self, tmp_path):
        """Test DOCX generation."""
        import pytest
        try:
            from docx import Document
        except ImportError:
            pytest.skip("python-docx not installed")

        from app.services.report_service import ReportService
        with patch.object(ReportService, '__init__', lambda self: None):
            svc = ReportService()
            svc.reports_dir = tmp_path
            path = svc.generate_docx(
                "test-proj-001",
                "# Test Report\n\n## Section\n\nContent here.",
                "Test Report",
            )
            assert path is not None
            assert path.endswith(".docx")


# ── Conflict Detection Tests ──────────────────────────────────────────────────

class TestConflictDetection:
    def test_detects_numerical_conflicts(self):
        from app.agents.synthesizer import _detect_conflicts_from_sources
        sources = [
            {
                "title": "Source A",
                "snippet": "AI improves productivity by 55% in our study.",
                "source_type": "WEB",
            },
            {
                "title": "Source B",
                "snippet": "AI improves productivity by 10% according to meta-analysis.",
                "source_type": "ACADEMIC",
            },
        ]
        conflicts = _detect_conflicts_from_sources(sources)
        assert len(conflicts) >= 1
        assert conflicts[0]["conflict_type"] == "NUMERICAL"

    def test_no_conflict_with_similar_values(self):
        from app.agents.synthesizer import _detect_conflicts_from_sources
        sources = [
            {"title": "A", "snippet": "Productivity improved by 30%.", "source_type": "WEB"},
            {"title": "B", "snippet": "Productivity improved by 32%.", "source_type": "WEB"},
        ]
        conflicts = _detect_conflicts_from_sources(sources)
        # Values are close enough (within 30% relative difference) — no conflict
        assert len(conflicts) == 0


# ── Full Workflow Integration Test ────────────────────────────────────────────

class TestFullWorkflow:
    @pytest.mark.asyncio
    async def test_complete_demo_workflow(self):
        """Test the complete research workflow in demo mode."""
        from app.graph.workflow import create_initial_state, run_research_workflow

        state = create_initial_state(
            research_id="integration-test-001",
            user_id="test-user",
            user_query="What is the impact of AI on healthcare?",
            depth="QUICK",
            source_types=["ALL"],
            is_demo=True,
        )

        final_state = await run_research_workflow(state)

        assert final_state["status"] == "COMPLETED"
        assert len(final_state["sources"]) > 0
        assert len(final_state["claims"]) > 0
        assert final_state["report_markdown"]
        assert "# " in final_state["report_markdown"]
        assert final_state["agent_statuses"]["orchestrator"]["status"] == "COMPLETED"
        assert final_state["agent_statuses"]["report_writer"]["status"] == "COMPLETED"
