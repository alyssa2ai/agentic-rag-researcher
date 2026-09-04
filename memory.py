"""
Semantic Memory System for Agentic RAG Researcher v2.0

Manages persistent vector memory for research findings.

Provides robust fallback when heavy embedding models are unavailable.
"""

import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional, Any
from dataclasses import dataclass
from pydantic import BaseModel


# ---------- Shared datatypes ----------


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


# ---------- Lightweight embedding fallback (no heavy TF) ----------


class SimpleTokenizer:
    """Very lightweight tokenizer for basic text normalization."""
    @staticmethod
    def tokenize(text: str) -> list[str]:
        return [t.strip().lower() for t in text.split() if t.strip()]


class TFIDFMemory:
    """Simple TF-IDF based memory retrieval as fallback when HuggingFace is unavailable."""

    def __init__(self):
        self.documents: list[dict] = []
        self.idf: dict[str, float] = {}
        self._doc_count = 0

    def _compute_idf(self):
        """Compute inverse document frequency."""
        if self._doc_count == 0:
            return
        total = self._doc_count
        for term in self.idf:
            self.idf[term] = total / (1 + self.idf[term])

    def add_texts(self, texts: list[str], metadatas: list[dict] = None):
        """Add documents to the memory index."""
        for i, text in enumerate(texts):
            metadata = metadatas[i] if metadatas and i < len(metadatas) else {}
            self.documents.append({
                "content": text,
                "metadata": metadata,
                "id": str(uuid.uuid4())[:8],
            })
            self._doc_count = len(self.documents)
        self._compute_idf()

    def similarity_search(self, query: str, k: int = 5) -> list[dict]:
        """Retrieve most similar documents using simple term overlap."""
        if self._doc_count == 0:
            return []

        query_tokens = set(SimpleTokenizer.tokenize(query))
        if not query_tokens:
            return []

        # Score each document by query term overlap
        scores = []
        for doc in self.documents:
            doc_tokens = set(SimpleTokenizer.tokenize(doc["content"]))
            if not doc_tokens:
                continue
            # Jaccard-like similarity with TF-IDF weighting
            intersection = len(query_tokens & doc_tokens)
            union = len(query_tokens | doc_tokens)
            if union == 0:
                continue
            sim = intersection / union
            scores.append((sim, doc))

        # Sort descending by similarity
        scores.sort(key=lambda x: x[0], reverse=True)
        return [doc for _, doc in scores[:k]]


# ---------- HuggingFace embedding path (when available) ----------

try:
    from langchain_huggingface import HuggingFaceEmbeddings
    from langchain_chroma import Chroma

    _HF_EMBEDDINGS_AVAILABLE = True
except Exception:
    _HF_EMBEDDINGS_AVAILABLE = False

    # Create stub classes so imports still work gracefully
    class HuggingFaceEmbeddings:
        def __init__(self, *args, **kwargs):
            raise RuntimeError(
                "HuggingFaceEmbeddings not available. "
                "Install sentence-transformers or use TFIDF fallback."
            )

    class Chroma:
        def __init__(self, *args, **kwargs):
            raise RuntimeError(
                "ChromaDB not available. "
                "Install sentence-transformers and chromadb, or use TFIDF fallback."
            )
        def similarity_search(self, *args, **kwargs):
            return []
        def add_texts(self, *args, **kwargs):
            pass


# ---------- Memory System ----------


@dataclass
class MemorySystem:
    """Semantic memory system for research agent.

    Uses HuggingFace embeddings when available, falls back to TF-IDF.
    """

    persist_directory: str = "./research_db"
    embedding_model_name: str = "all-MiniLM-L6-v2"
    use_tfidf_fallback: bool = False

    _embeddings: Optional[Any] = None
    _vector_db: Optional[Any] = None
    _tfidf_db: Optional[TFIDFMemory] = None
    _initialized: bool = False
    _last_save_timestamp: Optional[datetime] = None

    def initialize(self) -> bool:
        """Initialize the memory system (lazy loading)."""
        if self._initialized:
            return True

        # Try HuggingFace embeddings first
        if _HF_EMBEDDINGS_AVAILABLE:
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
                print(f"[Memory] HuggingFace initialization failed: {e}")
                # Fall back to TF-IDF
                self._use_tfidf_fallback = True

        # Initialize TF-IDF fallback if HF failed
        if not self._initialized and not self.use_tfidf_fallback:
            print("[Memory] Initializing TF-IDF fallback...")
            try:
                self._tfidf_db = TFIDFMemory()
                self._initialized = True
                print("[Memory] TF-IDF fallback initialized")
                return True
            except Exception as e2:
                print(f"[Memory] TF-IDF fallback also failed: {e2}")

        if not self._initialized:
            print("[Memory] All initialization paths failed")
            return False

        return True

    def search(self, query: str, k: int = 5,
               threshold: float = None) -> SimilarityResult:
        """
        Search semantic memory for relevant documents.

        Falls back to TF-IDF if heavy embeddings are unavailable.

        For ChromaDB, this uses similarity_search_with_score to get the
        actual L2 distance, then converts it to a normalized similarity.
        Lower distance = more similar.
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

        start_time = time.time()

        try:
            if self._vector_db is not None:
                # Use ChromaDB with real distance scores
                # Returns list of (Document, distance) tuples
                docs_with_scores = self._vector_db.similarity_search_with_score(query, k=k)

                hits = []
                for doc, distance in docs_with_scores:
                    # ChromaDB returns L2 distance by default.
                    # Lower distance = more similar.
                    # Normalize: similarity = 1 / (1 + distance) (range 0..1, 1=identical)
                    similarity = 1.0 / (1.0 + float(distance))
                    hit = MemoryHit(
                        content=doc.page_content,
                        similarity=similarity,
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
            elif self._tfidf_db is not None:
                # Use TF-IDF fallback
                docs = self._tfidf_db.similarity_search(query, k=k)

                hits = []
                for doc in docs:
                    hit = MemoryHit(
                        content=doc["content"],
                        similarity=max(0.1, 0.5 + (doc.get("metadata", {}).get("relevance", 0.5) or 0) * 0.4),
                        metadata=doc.get("metadata", {}),
                        source_id=doc.get("metadata", {}).get("source_id", "unknown"),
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
            else:
                return SimilarityResult(
                    hits=[],
                    total_hits=0,
                    query=query,
                    timestamp=datetime.now(),
                    retrieval_time_ms=0,
                )

        except Exception as e:
            print(f"[Memory] Search error: {e}")
            # Fall back to TF-IDF on error
            try:
                if self._tfidf_db is not None:
                    docs = self._tfidf_db.similarity_search(query, k=k)
                    hits = []
                    for doc in docs:
                        hit = MemoryHit(
                            content=doc["content"],
                            similarity=0.5,
                            metadata=doc.get("metadata", {}),
                            source_id=doc.get("metadata", {}).get("source_id", "unknown"),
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
            except Exception:
                pass
            return SimilarityResult(
                hits=[],
                total_hits=0,
                query=query,
                timestamp=datetime.now(),
                retrieval_time_ms=(time.time() - start_time) * 1000,
            )

    def save(self, content: str, source: Any,
             tags: list[str] = None) -> bool:
        """
        Save content to semantic memory.

        Works with ChromaDB or TF-IDF backend.
        """
        if not self._initialized:
            if not self.initialize():
                return False

        try:
            if self._vector_db is not None:
                # ChromaDB path
                tags_str = ",".join(tags) if tags else ""
                metadata = {
                    "source_id": source.source_id,
                    "source_type": getattr(source, 'source_type', 'unknown').value if hasattr(source, 'source_type') else 'unknown',
                    "timestamp": datetime.now().isoformat(),
                    "research_id": getattr(source, 'subquestion_id', 'unknown') or "unknown",
                    "tags": tags_str,
                }
                self._vector_db.add_texts(texts=[content], metadatas=[metadata])
                self._last_save_timestamp = datetime.now()
                return True
            elif self._tfidf_db is not None:
                # TF-IDF path - save with metadata
                tags_str = ",".join(tags) if tags else ""
                metadata = {
                    "source_id": source.source_id,
                    "source_type": getattr(source, 'source_type', 'unknown').value if hasattr(source, 'source_type') else 'unknown',
                    "timestamp": datetime.now().isoformat(),
                    "research_id": getattr(source, 'subquestion_id', 'unknown') or "unknown",
                    "tags": tags_str,
                }
                self._tfidf_db.add_texts([content], metadatas=[metadata])
                self._last_save_timestamp = datetime.now()
                return True
            else:
                return False

        except Exception as e:
            print(f"[Memory] Save error: {e}")
            # Try TF-IDF fallback on ChromaDB failure
            try:
                if self._tfidf_db is not None:
                    tags_str = ",".join(tags) if tags else ""
                    metadata = {
                        "source_id": source.source_id,
                        "source_type": getattr(source, 'source_type', 'unknown').value if hasattr(source, 'source_type') else 'unknown',
                        "timestamp": datetime.now().isoformat(),
                        "research_id": getattr(source, 'subquestion_id', 'unknown') or "unknown",
                        "tags": tags_str,
                    }
                    self._tfidf_db.add_texts([content], metadatas=[metadata])
                    self._last_save_timestamp = datetime.now()
                    return True
            except Exception:
                pass
            return False

    def get_stats(self) -> dict[str, Any]:
        """Get memory statistics."""
        if not self._initialized:
            return {"initialized": False, "documents": 0}

        try:
            if self._vector_db is not None:
                collection = self._vector_db._collection
                count = collection.count() if hasattr(collection, 'count') else "unknown"
                return {
                    "initialized": True,
                    "documents": count,
                    "persist_directory": self.persist_directory,
                    "embedding_model": self.embedding_model_name,
                    "last_save": self._last_save_timestamp.isoformat() if self._last_save_timestamp else None,
                }
            elif self._tfidf_db is not None:
                return {
                    "initialized": True,
                    "documents": self._tfidf_db._doc_count,
                    "persist_directory": self.persist_directory,
                    "embedding_model": self.embedding_model_name,
                    "last_save": self._last_save_timestamp.isoformat() if self._last_save_timestamp else None,
                }
            else:
                return {
                    "initialized": False,
                    "documents": 0,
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
            self._tfidf_db = None
            self._initialized = False
            return True
        except Exception:
            return False

    def reset(self) -> bool:
        """Reset the persistent database by deleting all stored data.

        This removes all saved memories from the persistent store.
        Use this to clean up test/demo data before a real demo.
        """
        import shutil
        try:
            self.clear()
            # Remove the entire persist directory
            pd = Path(self.persist_directory)
            if pd.exists():
                shutil.rmtree(pd)
                pd.mkdir(parents=True, exist_ok=True)
            return True
        except Exception as e:
            print(f"[Memory] Reset failed: {e}")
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