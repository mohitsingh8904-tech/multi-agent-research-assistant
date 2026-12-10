"""
Embedding providers for the RAG pipeline.
Supports Google Gemini embeddings and a simple TF-IDF fallback.
"""

from __future__ import annotations

import hashlib
import logging
from abc import ABC, abstractmethod
from typing import List

from google import genai
from google.genai import types

from app.config import settings

logger = logging.getLogger(__name__)


class BaseEmbeddingProvider(ABC):
    """Abstract embedding provider."""

    @abstractmethod
    async def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Embed a list of texts into vectors."""
        ...

    @abstractmethod
    async def embed_query(self, query: str) -> List[float]:
        """Embed a single query string."""
        ...


class GeminiEmbeddingProvider(BaseEmbeddingProvider):
    """Google Gemini embedding API."""

    MODEL = "gemini-embedding-001"
    DIMENSION = 768

    def __init__(self):
        self.api_key = settings.gemini_api_key
        self._client = None
        if self.api_key:
            self._client = genai.Client(api_key=self.api_key)
            logger.info("GeminiEmbeddingProvider ready.")
        else:
            logger.warning("GeminiEmbeddingProvider: no API key. Will fall back to hash embeddings.")

    async def embed_texts(self, texts: List[str]) -> List[List[float]]:
        if not self._client:
            return [self._hash_embed(t) for t in texts]
        results = []
        for text in texts:
            vec = await self._embed_one(text, task="RETRIEVAL_DOCUMENT")
            results.append(vec)
        return results

    async def embed_query(self, query: str) -> List[float]:
        if not self._client:
            return self._hash_embed(query)
        return await self._embed_one(query, task="RETRIEVAL_QUERY")

    async def _embed_one(self, text: str, task: str) -> List[float]:
        """Call Gemini embedding API for a single text."""
        try:
            result = await self._client.aio.models.embed_content(
                model=self.MODEL,
                contents=text[:8192],
                config=types.EmbedContentConfig(
                    task_type=task,
                    output_dimensionality=self.DIMENSION,
                ),
            )
            return list(result.embeddings[0].values)
        except Exception as exc:
            logger.warning("Gemini embedding failed: %s. Using hash fallback.", exc)
            return self._hash_embed(text)

    def _hash_embed(self, text: str) -> List[float]:
        """Deterministic pseudo-embedding via SHA-256 (fallback only — not semantic)."""
        digest = hashlib.sha256(text.encode()).digest()
        # Expand 32 bytes → 768 floats by repeating
        raw = list(digest * (self.DIMENSION // 32 + 1))
        vec = [(b / 255.0) * 2 - 1 for b in raw[:self.DIMENSION]]
        return vec


def get_embedding_provider() -> BaseEmbeddingProvider:
    """Return the configured embedding provider."""
    provider = settings.embedding_provider.lower()
    if provider == "gemini":
        return GeminiEmbeddingProvider()
    else:
        logger.warning("Unknown embedding provider '%s'. Defaulting to Gemini.", provider)
        return GeminiEmbeddingProvider()
