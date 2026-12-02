"""
RAG Retriever — orchestrates the full RAG pipeline:
1. Accept documents (text, snippets, abstracts)
2. Chunk them
3. Embed chunks
4. Store in vector store
5. Retrieve relevant chunks for a query
6. Return grounded context for LLM
"""

from __future__ import annotations

import logging
import uuid
from typing import Any, Dict, List, Optional

from app.rag.chunker import TextChunker
from app.rag.embeddings import BaseEmbeddingProvider, get_embedding_provider
from app.rag.vector_store import BaseVectorStore, VectorDocument, get_vector_store

logger = logging.getLogger(__name__)


class RAGRetriever:
    """
    Retrieval-Augmented Generation pipeline.

    Stores documents in a vector store and retrieves relevant
    context passages for a given research query.
    """

    def __init__(
        self,
        collection_name: str = "research_docs",
        chunk_size: int = 512,
        chunk_overlap: int = 64,
    ):
        self.collection_name = collection_name
        self.chunker = TextChunker(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
        self.embedding_provider: BaseEmbeddingProvider = get_embedding_provider()
        self.vector_store: BaseVectorStore = get_vector_store(collection_name)

    async def ingest_text(
        self,
        text: str,
        source_id: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> int:
        """
        Ingest raw text into the RAG pipeline.

        Args:
            text: The full text to ingest.
            source_id: The database source ID for traceability.
            metadata: Additional metadata to store with each chunk.

        Returns:
            Number of chunks ingested.
        """
        if not text or len(text.strip()) < 20:
            return 0

        chunks = self.chunker.chunk(text)
        if not chunks:
            return 0

        documents = []
        for chunk in chunks:
            doc_id = str(uuid.uuid4())
            documents.append(VectorDocument(
                id=doc_id,
                content=chunk.content,
                metadata={
                    "source_id": source_id,
                    "chunk_index": chunk.chunk_index,
                    "word_count": chunk.word_count,
                    **(metadata or {}),
                },
            ))

        # Embed all chunks
        texts = [doc.content for doc in documents]
        try:
            embeddings = await self.embedding_provider.embed_texts(texts)
            await self.vector_store.add_documents(documents, embeddings)
            logger.debug("Ingested %d chunks from source %s", len(chunks), source_id)
            return len(chunks)
        except Exception as exc:
            logger.error("RAG ingestion error for source %s: %s", source_id, exc)
            return 0

    async def retrieve(
        self,
        query: str,
        top_k: int = 5,
        filter_source_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Retrieve relevant chunks for a query.

        Args:
            query: The research query or question.
            top_k: Number of top results to return.
            filter_source_id: Optionally filter by source ID.

        Returns:
            List of dicts with content, score, and metadata.
        """
        try:
            query_embedding = await self.embedding_provider.embed_query(query)
            filter_meta = {"source_id": filter_source_id} if filter_source_id else None
            results = await self.vector_store.search(
                query_embedding=query_embedding,
                top_k=top_k,
                filter_metadata=filter_meta,
            )
            return [
                {
                    "content": r.document.content,
                    "score": r.score,
                    "source_id": r.document.metadata.get("source_id"),
                    "chunk_index": r.document.metadata.get("chunk_index"),
                    "metadata": r.document.metadata,
                }
                for r in results
            ]
        except Exception as exc:
            logger.error("RAG retrieval error: %s", exc)
            return []

    async def retrieve_context_string(self, query: str, top_k: int = 5) -> str:
        """
        Retrieve relevant chunks and format them as a single context string
        for injection into an LLM prompt.
        """
        chunks = await self.retrieve(query, top_k=top_k)
        if not chunks:
            return "No relevant context found in the research documents."

        parts = []
        for i, chunk in enumerate(chunks, 1):
            source = chunk.get("source_id", "unknown")
            score = chunk.get("score", 0.0)
            parts.append(
                f"[Context {i} | Source: {source} | Relevance: {score:.2f}]\n"
                f"{chunk['content']}"
            )
        return "\n\n---\n\n".join(parts)
