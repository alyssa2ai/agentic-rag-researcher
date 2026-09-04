"""
Configuration for Agentic RAG Researcher v2.0
"""

import os
from dataclasses import dataclass, field
from typing import Optional
from pathlib import Path


@dataclass
class ModelConfig:
    """LLM model configuration."""
    provider: str = "groq"  # groq, anthropic, openai
    model_name: str = "qwen/qwen3.6-27b"  # Default model - change if needed
    temperature: float = 0.1
    max_tokens: int = 600  # Stay under Groq free-tier output limit (1000 tokens/min)
    timeout_seconds: int = 60
    api_key: Optional[str] = None

    def __post_init__(self):
        if self.api_key is None:
            if self.provider == "groq":
                self.api_key = os.getenv("GROQ_API_KEY")
            elif self.provider == "anthropic":
                self.api_key = os.getenv("ANTHROPIC_API_KEY")
            elif self.provider == "openai":
                self.api_key = os.getenv("OPENAI_API_KEY")


@dataclass
class MemoryConfig:
    """Vector memory configuration.

    similarity_threshold is the MINIMUM normalized similarity (0..1) required
    for a memory hit to be accepted as evidence. Hits below this are rejected.

    Note: similarity is derived from ChromaDB L2 distance via:
        similarity = 1 / (1 + distance)
    where distance=0 means identical and distance=inf means completely unrelated.
    A threshold of 0.40 corresponds to accepting documents with L2 distance <= 1.5,
    which is empirically a reasonable cut-off for all-MiniLM-L6-v2 cosine-L2 distances.
    """
    persist_directory: str = "./research_db"
    embedding_model: str = "all-MiniLM-L6-v2"
    collection_name: str = "research_memory"
    retrieval_k: int = 5
    similarity_threshold: float = 0.40
    max_memory_per_query: int = 10


@dataclass
class ResearchConfig:
    """Research behavior configuration."""
    max_iterations: int = 3
    confidence_threshold: float = 0.7
    enable_planning: bool = True
    enable_verification: bool = True
    enable_memory: bool = True
    parallel_retrieval: bool = True
    min_evidence_for_synthesis: int = 2


@dataclass
class ObservabilityConfig:
    """Observability configuration."""
    tracing_enabled: bool = True
    trace_export_path: str = "./research_traces"
    log_level: str = "INFO"
    export_on_complete: bool = True


@dataclass
class RetrievalConfig:
    """External retrieval configuration."""
    web_search_max_results: int = 5
    web_search_timeout: int = 15
    wikipedia_max_chars: int = 2000
    wikipedia_top_k: int = 2


@dataclass
class Config:
    """Main configuration class."""
    model: ModelConfig = field(default_factory=ModelConfig)
    memory: MemoryConfig = field(default_factory=MemoryConfig)
    research: ResearchConfig = field(default_factory=ResearchConfig)
    observability: ObservabilityConfig = field(default_factory=ObservabilityConfig)
    retrieval: RetrievalConfig = field(default_factory=RetrievalConfig)

    # UI configuration
    ui_port: int = 8501
    ui_host: str = "localhost"

    @classmethod
    def from_env(cls) -> "Config":
        """Create configuration from environment variables."""
        return cls(
            model=ModelConfig(
                provider=os.getenv("LLM_PROVIDER", "groq"),
                model_name=os.getenv("LLM_MODEL", "qwen/qwen3.6-27b"),
                temperature=float(os.getenv("LLM_TEMPERATURE", "0.1")),
                max_tokens=int(os.getenv("LLM_MAX_TOKENS", "4096")),
            ),
            memory=MemoryConfig(
                persist_directory=os.getenv("MEMORY_PATH", "./research_db"),
                embedding_model=os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2"),
                retrieval_k=int(os.getenv("MEMORY_RETRIEVAL_K", "5")),
            ),
            research=ResearchConfig(
                max_iterations=int(os.getenv("MAX_ITERATIONS", "3")),
                confidence_threshold=float(os.getenv("CONFIDENCE_THRESHOLD", "0.7")),
            ),
            observability=ObservabilityConfig(
                tracing_enabled=os.getenv("TRACING_ENABLED", "true").lower() == "true",
                trace_export_path=os.getenv("TRACE_EXPORT_PATH", "./research_traces"),
            ),
        )

    def ensure_directories(self):
        """Ensure required directories exist."""
        Path(self.memory.persist_directory).mkdir(parents=True, exist_ok=True)
        Path(self.observability.trace_export_path).mkdir(parents=True, exist_ok=True)


# Global config instance
config = Config.from_env()
config.ensure_directories()