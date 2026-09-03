"""
Semantic Memory System for Agentic RAG Researcher v2.0

Manages persistent vector memory for research findings.
"""

import time
from datetime import datetime
from typing import Optional, Any
from dataclasses import dataclass
from pydantic import BaseModel

from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma

from config import config
from state import Source, SourceType


@dataclass
class MemoryHit:
    """Represents a memory retrieval hit."""
    content: str
    similarity: float
    metadata: dict
    source_id: str


class SimilarityResult(BaseModel):
    """Result from semantic memory search."""
    hits: list[MemoryHit]
    total_hits: int
    query: str
    timestamp: datetime
    retrieval_time_ms: float


class MemorySystem:
    """Semantic memory system for research agent."""

    def __init__(self, persist_directory: str = None, embedding_model: str = None):
        self.persist_directory = persist_directory or config.memory.persist_directory
        self.embedding_model_name = embedding_model or config.memory.embedding_model
        self._embeddings: Optional[HuggingFaceEmbeddings] = None
        self._vector_db: Optional[Chroma] = None
        self._initialized = False
        self._last_save_timestamp: Optional[datetime] = None

    def initialize(self) -> bool:
        """Initialize the memory system (lazy loading)."""
        if self._initialized:
            return True

        try:
            print(f"[Memory] Initializing with {self.embedding_model_name}...")
            start_time = time.time()

            self._embeddings = HuggingFaceEmbeddings(
                model_name=self.embedding_model_name
            )

            self._vector_db = Chroma(
                persist_directory=self.persist_directory,
                embedding_function=self._embeddings,
            )

            self._initialized = True
            elapsed = (time.time() - start_time) * 1000
            print(f"[Memory] Initialized in {elapsed:.0f}ms")
            return True

        except Exception as e:
            print(f"[Memory] Initialization failed: {e}")
            return False

    def search(self, query: str, k: int = 5,
               threshold: float = None) -> SimilarityResult:
        """
        Search semantic memory for relevant documents.

        Args:
            query: The search query
            k: Number of results to return
            threshold: Minimum similarity threshold (0-1)

        Returns:
            SimilarityResult with hits and metadata
        """
        if not self._initialized:
            if not self.initialize():
                return SimilarityResult(
                    hits=[],
                    total_hits=0,
                    query=query,
                    timestamp=datetime.now(),
                    retrieval_time_ms=0,
                )

        threshold = threshold or config.memory.similarity_threshold
        start_time = time.time()

        try:
            docs = self._vector_db.similarity_search_with_relevance_scores(
                query, k=k
            )

            hits = []
            for doc, score in docs:
                if score >= threshold:
                    hit = MemoryHit(
                        content=doc.page_content,
                        similarity=score,
                        metadata=doc.metadata,
                        source_id=doc.metadata.get("source_id", "unknown"),
                    )
                    hits.append(hit)

            elapsed = (time.time() - start_time) * 1000

            return SimilarityResult(
                hits=hits,
                total_hits=len(hits),
                query=query,
                timestamp=datetime.now(),
                retrieval_time_ms=elapsed,
            )

        except Exception as e:
            print(f"[Memory] Search error: {e}")
            return SimilarityResult(
                hits=[],
                total_hits=0,
                query=query,
                timestamp=datetime.now(),
                retrieval_time_ms=(time.time() - start_time) * 1000,
            )

    def save(self, content: str, source: Source,
             tags: list[str] = None) -> bool:
        """
        Save content to semantic memory.

        Args:
            content: The content to save
            source: The source information
            tags: Optional tags for categorization

        Returns:
            True if successful, False otherwise
        """
        if not self._initialized:
            if not self.initialize():
                return False

        try:
            metadata = {
                "source_id": source.source_id,
                "source_type": source.source_type.value,
                "timestamp": datetime.now().isoformat(),
                "research_id": source.subquestion_id,
                "tags": tags or [],
            }

            self._vector_db.add_texts(
                texts=[content],
                metadatas=[metadata]
            )

            self._last_save_timestamp = datetime.now()
            return True

        except Exception as e:
            print(f"[Memory] Save error: {e}")
            return False

    def get_stats(self) -> dict[str, Any]:
        """Get memory statistics."""
        if not self._initialized or self._vector_db is None:
            return {"initialized": False, "documents": 0}

        try:
            # ChromaDB doesn't have a direct count method in all versions
            # Try to get collection info
            collection = self._vector_db._collection
            count = collection.count() if hasattr(collection, 'count') else "unknown"

            return {
                "initialized": True,
                "documents": count,
                "persist_directory": self.persist_directory,
                "embedding_model": self.embedding_model_name,
                "last_save": self._last_save_timestamp.isoformat() if self._last_save_timestamp else None,
            }
        except Exception as e:
            return {
                "initialized": True,
                "error": str(e),
            }

    def clear(self) -> bool:
        """Clear the memory (for testing)."""
        if not self._initialized:
            return True

        try:
            self._vector_db = None
            self._initialized = False
            return True
        except Exception:
            return False


# Global memory instance
_memory_instance: Optional[MemorySystem] = None


def get_memory() -> MemorySystem:
    """Get the global memory instance."""
    global _memory_instance
    if _memory_instance is None:
        _memory_instance = MemorySystem()
    return _memory_instance


def reinitialize_memory() -> None:
    """Reinitialize the global memory instance (useful for testing)."""
    global _memory_instance
    if _memory_instance is not None:
        _memory_instance.clear()
    _memory_instance = MemorySystem()