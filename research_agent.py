"""
Main Research Agent for Agentic RAG Researcher v2.0

Orchestrates the cognitive research workflow with memory integration,
verification, and observability.
"""

import time
from typing import Optional
from datetime import datetime
import uuid

from langchain_core.messages import HumanMessage, AIMessage
from langchain_groq import ChatGroq

from config import config
from state import (
    ResearchState, ResearchStatus, SubQuestion
)
from executor import ResearchExecutor
from planner import Planner, get_planner
from verifier import Verifier
from synthesis import Synthesizer, SynthesisResult
from memory import get_memory
from provenance import ProvenanceTracker
from tracing import TraceManager


class ResearchAgent:
    """
    Main research agent orchestrating the cognitive research workflow.

    Workflow:
    1. PLANNER: Decompose query into sub-questions
    2. EXECUTOR: Research each sub-question
       - Check memory first
       - Execute external searches if needed
       - Save findings to memory
    3. VERIFIER: Assess evidence quality and determine next steps
    4. REPEAT or SYNTHESIZE based on verification
    """

    def __init__(self):
        self.planner = get_planner()
        self.executor = ResearchExecutor()
        self.verifier = Verifier()
        self.synthesizer = Synthesizer()
        self.memory = get_memory()
        self.provenance = ProvenanceTracker()
        self.trace_manager = TraceManager()
        self.llm = self._initialize_llm()

    def _initialize_llm(self):
        """Initialize the language model."""
        try:
            return ChatGroq(
                model_name=config.model.model_name,
                temperature=config.model.temperature,
                max_tokens=config.model.max_tokens,
                groq_api_key=config.model.api_key,
            )
        except Exception as e:
            print(f"[ResearchAgent] LLM initialization warning: {e}")
            return None

    def create_empty_state(self) -> ResearchState:
        """Create an empty research state for a new session."""
        return ResearchState()

    def run(self, query: str, state: Optional[ResearchState] = None) -> dict:
        """
        Run a complete research session.

        Args:
            query: The user's research query
            state: Optional existing state (for continuation)

        Returns:
            Dictionary with final results
        """
        # Initialize or use provided state
        if state is None:
            state = self.create_empty_state()

        # Set query and update status
        state.original_query = query
        state.status = ResearchStatus.PLANNING
        state.add_trace_event("research_started", "agent", "started")

        try:
            # Phase 1: Planning
            state = self._plan(state, query)
            state.status = ResearchStatus.EXECUTING

            # Phase 2: Iterative Execution
            state = self._execute_iteratively(state)

            # Phase 3: Final Synthesis
            state.status = ResearchStatus.SYNTHESIZING
            result = self._synthesize(state)

            # Phase 4: Complete
            state.status = ResearchStatus.COMPLETED
            state.completed_at = datetime.now()

            state.add_trace_event(
                "research_completed",
                "agent",
                "completed",
                metadata={"final_confidence": result.confidence_score}
            )

            return self._format_result(state, result)

        except Exception as e:
            state.status = ResearchStatus.FAILED
            state.add_error("agent", "execution_error", str(e))
            state.add_trace_event("research_failed", "agent", "failed", metadata={"error": str(e)})
            return self._format_error(state, e)

    def _plan(self, state: ResearchState, query: str) -> ResearchState:
        """Execute the planning phase."""
        plan_result = self.planner.plan_research(query)

        state.research_plan = plan_result.plan

        state.add_trace_event(
            "planning_completed",
            "planner",
            "completed",
            metadata={
                "requires_decomposition": plan_result.plan.requires_decomposition,
                "complexity": plan_result.complexity,
                "subquestions_count": len(plan_result.plan.subquestions)
            }
        )

        return state

    def _execute_iteratively(self, state: ResearchState) -> ResearchState:
        """Execute research with iterative refinement."""
        iteration = 0

        while iteration < state.max_iterations:
            state.iteration = iteration + 1

            # Check verification from previous iteration
            if state.verification_result and state.verification_result.status.value in ["verified", "insufficient"]:
                if state.verification_result.recommendation == "synthesize":
                    break

            # Execute all pending subquestions
            if state.research_plan:
                for sq in state.research_plan.subquestions:
                    if sq.status != "completed":
                        state = self.executor.execute_subquestion(state, sq)
                        sq.completed = True
                        sq.status = "completed"

            # Verify evidence and determine next steps
            state = self.verifier.verify(state)

            # Check if we should continue
            if state.verification_result.recommendation == "synthesize":
                if state.verification_result.confidence_score >= config.research.confidence_threshold:
                    break
                elif iteration >= state.max_iterations - 1:
                    # Final iteration, must synthesize
                    break

            iteration += 1

        return state

    def _synthesize(self, state: ResearchState) -> SynthesisResult:
        """Synthesize the final answer."""
        result = self.synthesizer.synthesize(
            original_query=state.original_query,
            evidence=state.evidence,
            sources=state.sources,
            research_state=state
        )

        state.add_trace_event(
            "synthesis_completed",
            "synthesis",
            "completed",
            metadata={
                "confidence_score": result.confidence_score,
                "evidence_items": len(state.evidence),
                "unsupported_claims": len(result.unsupported_claims)
            }
        )

        # Provenance tracking
        for ev in state.evidence:
            self.provenance.add_provenance(
                evidence_id=ev.evidence_id,
                content=ev.content,
                source_type=ev.source.source_type.value,
                source_title=ev.source.title,
                source_url=ev.source.url,
                subquestion_id=ev.subquestion_id
            )

        return result

    def _format_result(self, state: ResearchState, result: SynthesisResult) -> dict:
        """Format the final result for output."""
        return {
            "success": True,
            "query": state.original_query,
            "answer": result.final_answer,
            "confidence": result.confidence_score,
            "evidence": {
                "count": len(state.evidence),
                "verified_count": sum(1 for e in state.evidence if e.confidence >= 0.7),
                "by_source": self._get_evidence_by_source(state.evidence)
            },
            "sources": {
                "count": len(state.sources),
                "by_type": self._get_sources_by_type(state.sources),
            },
            "iterations": state.iteration,
            "research_id": state.research_id,
            "trace_location": self._export_trace_if_needed(state),
            "metrics": {
                "total_time_ms": self._get_total_time(state),
                "tool_calls": len(state.tool_calls),
                "memory_hits": len(state.retrieved_memories),
                "verification_status": state.verification_result.status.value if state.verification_result else "none"
            },
            "limitations": result.unsupported_claims,
            "citations": result.citations,
            "provenance": result.provenance_report
        }

    def _format_error(self, state: ResearchState, error: Exception) -> dict:
        """Format an error result."""
        return {
            "success": False,
            "error": str(error),
            "error_type": type(error).__name__,
            "research_id": state.research_id,
            "iterations_completed": state.iteration,
            "partial_evidence": len(state.evidence),
            "partial_sources": len(state.sources)
        }

    def _get_evidence_by_source(self, evidence) -> dict:
        """Get evidence counts by source type."""
        counts = {}
        for ev in evidence:
            st = ev.source.source_type.value
            counts[st] = counts.get(st, 0) + 1
        return counts

    def _get_sources_by_type(self, sources) -> dict:
        """Get source counts by type."""
        counts = {}
        for source in sources:
            st = source.source_type.value
            counts[st] = counts.get(st, 0) + 1
        return counts

    def _export_trace_if_needed(self, state: ResearchState) -> Optional[str]:
        """Export trace if tracing is enabled."""
        if config.observability.tracing_enabled:
            return self.trace_manager.export_trace(state.research_id)
        return None

    def _get_total_time(self, state: ResearchState) -> int:
        """Get total research time in milliseconds."""
        if state.completed_at and state.created_at:
            return int((state.completed_at - state.created_at).total_seconds() * 1000)
        return 0


# Global agent instance (singleton pattern for memory persistence)
_agent_instance: Optional[ResearchAgent] = None


def get_research_agent() -> ResearchAgent:
    """Get the global research agent instance."""
    global _agent_instance
    if _agent_instance is None:
        _agent_instance = ResearchAgent()
    return _agent_instance