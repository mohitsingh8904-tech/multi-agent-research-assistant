"""
Text chunking for RAG pipeline.
Splits documents into manageable overlapping chunks for embedding.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List


@dataclass
class TextChunk:
    """A chunk of text with its position metadata."""
    content: str
    chunk_index: int
    start_char: int
    end_char: int
    word_count: int


class TextChunker:
    """
    Splits text into overlapping chunks.
    Uses sentence-aware splitting to avoid cutting mid-sentence.
    """

    def __init__(
        self,
        chunk_size: int = 512,
        chunk_overlap: int = 64,
        min_chunk_size: int = 50,
    ):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.min_chunk_size = min_chunk_size

    def chunk(self, text: str) -> List[TextChunk]:
        """Split text into overlapping chunks."""
        if not text or len(text.strip()) < self.min_chunk_size:
            return []

        # Split into sentences first (simple sentence boundary detection)
        sentences = self._split_sentences(text)
        chunks: List[TextChunk] = []
        current_chunk: List[str] = []
        current_len = 0
        chunk_idx = 0
        char_pos = 0

        for sentence in sentences:
            sentence_words = sentence.split()
            sentence_len = len(sentence_words)

            if current_len + sentence_len > self.chunk_size and current_chunk:
                # Save current chunk
                chunk_text = " ".join(current_chunk)
                if len(chunk_text.split()) >= self.min_chunk_size:
                    chunks.append(TextChunk(
                        content=chunk_text,
                        chunk_index=chunk_idx,
                        start_char=char_pos - len(chunk_text),
                        end_char=char_pos,
                        word_count=len(chunk_text.split()),
                    ))
                    chunk_idx += 1

                # Keep overlap: last N words
                overlap_words = current_chunk[-self.chunk_overlap:] if self.chunk_overlap > 0 else []
                current_chunk = overlap_words + sentence_words
                current_len = len(current_chunk)
            else:
                current_chunk.extend(sentence_words)
                current_len += sentence_len

            char_pos += len(sentence) + 1  # +1 for space

        # Add remaining chunk
        if current_chunk and len(current_chunk) >= self.min_chunk_size:
            chunk_text = " ".join(current_chunk)
            chunks.append(TextChunk(
                content=chunk_text,
                chunk_index=chunk_idx,
                start_char=char_pos - len(chunk_text),
                end_char=char_pos,
                word_count=len(chunk_text.split()),
            ))

        return chunks

    @staticmethod
    def _split_sentences(text: str) -> List[str]:
        """Simple sentence splitter (handles . ! ? as delimiters)."""
        import re
        # Split on sentence-ending punctuation followed by whitespace
        sentences = re.split(r'(?<=[.!?])\s+', text.strip())
        return [s.strip() for s in sentences if s.strip()]
