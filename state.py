"""
Research State Models for Agentic RAG Researcher v2.0

Defines the core state structures for the research agent.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional
import uuid


class ResearchStatus(Enum):
    """Status of the research workflow."""
    PENDING = "pending"
    PLANNING = "planning"
    EXECUTING = "executing"
    VERIFYING = "verifying"
    RE_PLANNING = "re_planning"
    SYNTHESIZING = "synthesizing"
    COMPLETED = "completed"
    FAILED = "failed"


class SourceType(Enum):
    """Types of information sources."""
    WEB = "web"
    WIKIPEDIA = "wikipedia"
    MEMORY = "memory"
    SYNTHESIZED = "synthesized"


class VerificationStatus(Enum):
    """Status of evidence verification."""
    UNVERIFIED = "unverified"
    VERIFIED = "verified"
    CONFLICTING = "conflicting"
    INSUFFICIENT = "insufficient"
    FAILED = "failed"


@dataclass
class Source:
    """Represents a source of information."""
    source_id: str
    source_type: SourceType
    content: str
    url: Optional[str] = None
    title: Optional[str] = None
    retrieved_at: datetime = field(default_factory=datetime.now)
    subquestion_id: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            "source_id": self.source_id,
            "source_type": self.source_type.value,
            "content": self.content[:500] + "..." if len(self.content) > 500 else self.content,
            "url": self.url,
            "title": self.title,
            "retrieved_at": self.retrieved_at.isoformat(),
            "subquestion_id": self.subquestion_id,
        }


@dataclass
class Evidence:
    """Represents a piece of evidence with provenance."""
    evidence_id: str
    content: str
    source: Source
    subquestion_id: str
    relevance_score: float = 0.5  # 0-1 scale
    verification_status: VerificationStatus = VerificationStatus.UNVERIFIED
    confidence: float = 0.5  # 0-1 scale

    def to_dict(self) -> dict:
        return {
            "evidence_id": self.evidence_id,
            "content": self.content[:500] + "..." if len(self.content) > 500 else self.content,
            "source_id": self.source.source_id,
            "source_type": self.source.source_type.value,
            "subquestion_id": self.subquestion_id,
            "relevance_score": self.relevance_score,
            "verification_status": self.verification_status.value,
            "confidence": self.confidence,
        }


@dataclass
class SubQuestion:
    """Represents a decomposed research sub-question."""
    subquestion_id: str
    question: str
    dependencies: list[str] = field(default_factory=list)
    completed: bool = False
    findings: list[Evidence] = field(default_factory=list)
    status: str = "pending"

    def to_dict(self) -> dict:
        return {
            "subquestion_id": self.subquestion_id,
            "question": self.question,
            "dependencies": self.dependencies,
            "completed": self.completed,
            "finding_count": len(self.findings),
            "status": self.status,
        }


@dataclass
class ResearchPlan:
    """Represents a research plan."""
    subquestions: list[SubQuestion]
    requires_decomposition: bool
    original_complexity: str  # "simple", "moderate", "complex"

    def to_dict(self) -> dict:
        return {
            "subquestions": [sq.to_dict() for sq in self.subquestions],
            "requires_decomposition": self.requires_decomposition,
            "original_complexity": self.original_complexity,
        }


@dataclass
class TraceEvent:
    """Represents a trace event for observability."""
    event_id: str
    research_id: str
    timestamp: datetime
    event_type: str
    component: str
    iteration: int
    status: str  # "started", "completed", "failed"
    duration_ms: Optional[float] = None
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "event_id": self.event_id,
            "research_id": self.research_id,
            "timestamp": self.timestamp.isoformat(),
            "event_type": self.event_type,
            "component": self.component,
            "iteration": self.iteration,
            "status": self.status,
            "duration_ms": self.duration_ms,
            "metadata": self.metadata,
        }


@dataclass
class VerificationResult:
    """Result of evidence verification."""
    status: VerificationStatus
    confidence_score: float
    evidence_gaps: list[str]
    contradictions: list[dict]  # List of conflicting evidence pairs
    recommendation: str  # "synthesize" or "research_more"
    supporting_sources: list[str]
    weak_evidence: list[str]

    def to_dict(self) -> dict:
        return {
            "status": self.status.value,
            "confidence_score": self.confidence_score,
            "evidence_gaps": self.evidence_gaps,
            "contradictions": self.contradictions,
            "recommendation": self.recommendation,
            "supporting_sources": self.supporting_sources,
            "weak_evidence": self.weak_evidence,
        }


@dataclass
class ResearchState:
    """Main research state that flows through the agent."""
    research_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    original_query: str = ""
    status: ResearchStatus = ResearchStatus.PENDING
    research_plan: Optional[ResearchPlan] = None
    current_subquestion: Optional[str] = None
    iteration: int = 0
    max_iterations: int = 3
    confidence_threshold: float = 0.7
    evidence: list[Evidence] = field(default_factory=list)
    sources: list[Source] = field(default_factory=list)
    retrieved_memories: list[dict] = field(default_factory=list)
    tool_calls: list[dict] = field(default_factory=list)
    errors: list[dict] = field(default_factory=list)
    verification_result: Optional[VerificationResult] = None
    final_answer: Optional[str] = None
    trace_events: list[TraceEvent] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None

    def add_trace_event(
        self,
        event_type: str,
        component: str,
        status: str,
        metadata: dict = None,
        duration_ms: float = None,
    ) -> TraceEvent:
        """Add a trace event to the research."""
        event = TraceEvent(
            event_id=str(uuid.uuid4())[:8],
            research_id=self.research_id,
            timestamp=datetime.now(),
            event_type=event_type,
            component=component,
            iteration=self.iteration,
            status=status,
            duration_ms=duration_ms,
            metadata=metadata or {},
        )
        self.trace_events.append(event)
        return event

    def add_source(self, source_type: SourceType, content: str,
                   url: str = None, title: str = None,
                   subquestion_id: str = None) -> Source:
        """Add a source to the research."""
        source = Source(
            source_id=str(uuid.uuid4())[:8],
            source_type=source_type,
            content=content,
            url=url,
            title=title,
            subquestion_id=subquestion_id or self.current_subquestion,
        )
        self.sources.append(source)
        return source

    def add_evidence(self, content: str, source: Source,
                     subquestion_id: str, relevance: float = 0.5) -> Evidence:
        """Add evidence to the research."""
        evidence = Evidence(
            evidence_id=str(uuid.uuid4())[:8],
            content=content,
            source=source,
            subquestion_id=subquestion_id,
            relevance_score=relevance,
        )
        self.evidence.append(evidence)
        return evidence

    def add_error(self, component: str, error_type: str, message: str):
        """Add an error to the research."""
        self.errors.append({
            "component": component,
            "error_type": error_type,
            "message": message,
            "iteration": self.iteration,
            "timestamp": datetime.now().isoformat(),
        })

    def to_summary(self) -> dict:
        """Generate a summary of the research."""
        return {
            "research_id": self.research_id,
            "original_query": self.original_query,
            "status": self.status.value,
            "iteration": self.iteration,
            "max_iterations": self.max_iterations,
            "evidence_count": len(self.evidence),
            "source_count": len(self.sources),
            "memory_hits": len(self.retrieved_memories),
            "tool_call_count": len(self.tool_calls),
            "error_count": len(self.errors),
            "confidence_score": self.verification_result.confidence_score if self.verification_result else None,
            "created_at": self.created_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }
