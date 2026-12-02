"""
Vector store abstraction with ChromaDB implementation.
Falls back gracefully when chromadb is not installed.
"""

from __future__ import annotations

import logging
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from app.config import settings

logger = logging.getLogger(__name__)


@dataclass
class VectorDocument:
    """A document stored in the vector store."""
    id: str
    content: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    embedding: Optional[List[float]] = None


@dataclass
class SearchResult:
    """A result from vector similarity search."""
    document: VectorDocument
    score: float  # similarity score 0-1


class BaseVectorStore(ABC):
    """Abstract vector store interface."""

    @abstractmethod
    async def add_documents(
        self,
        documents: List[VectorDocument],
        embeddings: List[List[float]],
    ) -> None:
        ...

    @abstractmethod
    async def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        filter_metadata: Optional[Dict[str, Any]] = None,
    ) -> List[SearchResult]:
        ...

    @abstractmethod
    async def delete_collection(self, collection_name: str) -> None:
        ...


class ChromaDBVectorStore(BaseVectorStore):
    """ChromaDB-backed vector store."""

    def __init__(self, collection_name: str = "research_docs"):
        self.collection_name = collection_name
        self._collection = None
        self._client = None
        self._ready = False
        self._init_client()

    def _init_client(self) -> None:
        try:
            import chromadb
            from chromadb.config import Settings as ChromaSettings

            persist_dir = settings.chroma_persist_dir
            self._client = chromadb.PersistentClient(
                path=persist_dir,
                settings=ChromaSettings(anonymized_telemetry=False),
            )
            self._collection = self._client.get_or_create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"},
            )
            self._ready = True
            logger.info("ChromaDB initialized: collection='%s'", self.collection_name)
        except ImportError:
            logger.error("chromadb package not installed. Vector store disabled.")
        except Exception as exc:
            logger.error("ChromaDB init failed: %s", exc)

    async def add_documents(
        self,
        documents: List[VectorDocument],
        embeddings: List[List[float]],
    ) -> None:
        if not self._ready or not documents:
            return
        ids = [doc.id for doc in documents]
        contents = [doc.content for doc in documents]
        metadatas = [doc.metadata for doc in documents]
        try:
            self._collection.upsert(
                ids=ids,
                documents=contents,
                embeddings=embeddings,
                metadatas=metadatas,
            )
            logger.debug("Added %d documents to ChromaDB.", len(documents))
        except Exception as exc:
            logger.error("ChromaDB add_documents error: %s", exc)

    async def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        filter_metadata: Optional[Dict[str, Any]] = None,
    ) -> List[SearchResult]:
        if not self._ready:
            return []
        try:
            kwargs: Dict[str, Any] = {
                "query_embeddings": [query_embedding],
                "n_results": top_k,
                "include": ["documents", "metadatas", "distances"],
            }
            if filter_metadata:
                kwargs["where"] = filter_metadata
            results = self._collection.query(**kwargs)
            search_results = []
            docs = results.get("documents", [[]])[0]
            metas = results.get("metadatas", [[]])[0]
            dists = results.get("distances", [[]])[0]
            ids_list = results.get("ids", [[]])[0]
            for doc_id, content, meta, distance in zip(ids_list, docs, metas, dists):
                # ChromaDB returns cosine distance; convert to similarity
                score = max(0.0, 1.0 - distance)
                search_results.append(SearchResult(
                    document=VectorDocument(id=doc_id, content=content, metadata=meta or {}),
                    score=score,
                ))
            return search_results
        except Exception as exc:
            logger.error("ChromaDB search error: %s", exc)
            return []

    async def delete_collection(self, collection_name: str) -> None:
        if self._ready and self._client:
            try:
                self._client.delete_collection(collection_name)
            except Exception as exc:
                logger.error("ChromaDB delete error: %s", exc)


class InMemoryVectorStore(BaseVectorStore):
    """
    Simple in-memory vector store using cosine similarity.
    Fallback when ChromaDB is unavailable.
    NOT suitable for large datasets.
    """

    def __init__(self):
        self._docs: List[VectorDocument] = []
        self._embeddings: List[List[float]] = []
        logger.info("InMemoryVectorStore initialized (fallback mode).")

    async def add_documents(
        self,
        documents: List[VectorDocument],
        embeddings: List[List[float]],
    ) -> None:
        for doc, emb in zip(documents, embeddings):
            self._docs.append(doc)
            self._embeddings.append(emb)

    async def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        filter_metadata: Optional[Dict[str, Any]] = None,
    ) -> List[SearchResult]:
        if not self._docs:
            return []

        import math

        def cosine_sim(a: List[float], b: List[float]) -> float:
            dot = sum(x * y for x, y in zip(a, b))
            mag_a = math.sqrt(sum(x * x for x in a))
            mag_b = math.sqrt(sum(x * x for x in b))
            if mag_a == 0 or mag_b == 0:
                return 0.0
            return dot / (mag_a * mag_b)

        scored = []
        for doc, emb in zip(self._docs, self._embeddings):
            if filter_metadata:
                if not all(doc.metadata.get(k) == v for k, v in filter_metadata.items()):
                    continue
            score = cosine_sim(query_embedding, emb)
            scored.append((score, doc))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [SearchResult(document=doc, score=score) for score, doc in scored[:top_k]]

    async def delete_collection(self, collection_name: str) -> None:
        self._docs.clear()
        self._embeddings.clear()


def get_vector_store(collection_name: str = "research_docs") -> BaseVectorStore:
    """Return the configured vector store."""
    store_type = settings.vector_store.lower()
    if store_type == "chromadb":
        store = ChromaDBVectorStore(collection_name)
        if store._ready:
            return store
        logger.warning("ChromaDB not ready, falling back to InMemory store.")
        return InMemoryVectorStore()
    return InMemoryVectorStore()
