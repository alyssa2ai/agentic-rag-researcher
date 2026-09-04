"""
Research Executor for Agentic RAG Researcher v2.0

Handles the execution of research steps including tool usage, memory interaction,
and evidence collection.
"""

import asyncio
import time
import uuid
from typing import List, Optional, Dict, Any
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

from langchain_core.messages import HumanMessage
from langchain_groq import ChatGroq

from config import config
from state import (
    ResearchState, SubQuestion, Evidence, Source, SourceType,
    TraceEvent, VerificationResult
)
from memory import get_memory
from tools import (
    web_search, wiki_lookup, memory_search, save_to_knowledge_base,
    save_research_report
)
from provenance import ProvenanceTracker
from tracing import TraceManager


class ResearchExecutor:
    """Executes research steps for sub-questions."""

    def __init__(self):
        self.llm = self._initialize_llm()
        self.memory = get_memory()
        self.provenance = ProvenanceTracker()
        self.trace_manager = TraceManager()
        self.executor_pool = ThreadPoolExecutor(max_workers=3)

    def _initialize_llm(self):
        """Initialize LLM for synthesis and reasoning."""
        try:
            return ChatGroq(
                model_name=config.model.model_name,
                temperature=0.3,
                max_tokens=600,  # Stay under Groq free-tier output limit
                groq_api_key=config.model.api_key,
                reasoning_format='hidden',  # Hide thinking output
            )
        except Exception as e:
            print(f"[Executor] LLM initialization warning: {e}")
            return None

    def execute_subquestion(self, state: ResearchState,
                          subquestion: SubQuestion) -> ResearchState:
        """
        Execute research for a single sub-question.

        Args:
            state: Current research state
            subquestion: The sub-question to research

        Returns:
            Updated research state
        """
        start_time = time.time()
        state.current_subquestion = subquestion.subquestion_id

        # Add trace event
        trace_event = state.add_trace_event(
            event_type="subquestion_started",
            component="executor",
            status="started",
            metadata={"subquestion": subquestion.question}
        )

        try:
            # Step 1: Check semantic memory first
            memory_hits = self._search_memory(state, subquestion)

            # Step 2: Determine if external search is needed
            needs_external = self._needs_external_search(state, subquestion, memory_hits)

            # Step 3: Execute external searches if needed
            external_evidence = []
            if needs_external:
                external_evidence = self._execute_external_searches(state, subquestion)

            # Step 4: Combine and process evidence
            all_evidence = self._combine_evidence(state, subquestion, memory_hits, external_evidence)

            # Step 5: Save useful findings to memory
            self._save_findings(state, subquestion, all_evidence)

            # Update subquestion status
            subquestion.findings = all_evidence
            subquestion.completed = True
            subquestion.status = "completed"

            # Add trace event for completion
            duration = (time.time() - start_time) * 1000
            state.add_trace_event(
                event_type="subquestion_completed",
                component="executor",
                status="completed",
                duration_ms=duration,
                metadata={
                    "subquestion": subquestion.question,
                    "evidence_count": len(all_evidence),
                    "memory_hits": len(memory_hits),
                    "external_searches": len(external_evidence)
                }
            )

        except Exception as e:
            # Handle errors gracefully
            state.add_error(
                component="executor",
                error_type="subquestion_execution",
                message=f"Failed to execute subquestion '{subquestion.question}': {str(e)}"
            )
            subquestion.status = "failed"
            state.add_trace_event(
                event_type="subquestion_failed",
                component="executor",
                status="failed",
                duration_ms=(time.time() - start_time) * 1000,
                metadata={"error": str(e)}
            )

        finally:
            state.current_subquestion = None

        return state

    def _search_memory(self, state: ResearchState,
                      subquestion: SubQuestion) -> List[Dict]:
        """Search semantic memory for relevant information.

        Retrieves top-k candidate memories, then applies a relevance
        threshold (config.memory.similarity_threshold). Only hits with
        similarity >= threshold are accepted as evidence; the rest are
        rejected and recorded in the trace.
        """
        try:
            trace_event = state.add_trace_event(
                event_type="memory_search",
                component="executor",
                status="started",
                metadata={
                    "query": subquestion.question,
                    "k": config.memory.retrieval_k,
                    "threshold": config.memory.similarity_threshold,
                }
            )

            start_time = time.time()
            memory_result = self.memory.search(
                query=subquestion.question,
                k=config.memory.retrieval_k,
            )
            duration = (time.time() - start_time) * 1000

            threshold = config.memory.similarity_threshold
            accepted_hits = []
            rejected_hits = []
            for hit in memory_result.hits:
                if hit.similarity >= threshold:
                    accepted_hits.append(hit)
                else:
                    rejected_hits.append(hit)

            # Update trace
            trace_event.status = "completed"
            trace_event.duration_ms = duration
            trace_event.metadata.update({
                "hits_found": len(memory_result.hits),
                "accepted": len(accepted_hits),
                "rejected": len(rejected_hits),
                "retrieval_time_ms": duration,
            })

            # Record rejected memories in trace so the rejection is auditable
            for hit in rejected_hits:
                state.add_trace_event(
                    event_type="memory_rejected",
                    component="executor",
                    status="completed",
                    metadata={
                        "query": subquestion.question,
                        "similarity": hit.similarity,
                        "threshold": threshold,
                        "source_id": hit.source_id,
                        "reason": "below_similarity_threshold",
                    }
                )

            # Convert accepted hits to evidence format
            evidence_list = []
            for hit in accepted_hits:
                source = Source(
                    source_id=hit.source_id,
                    source_type=SourceType.MEMORY,
                    content=hit.content,
                    retrieved_at=datetime.fromisoformat(hit.metadata.get("timestamp", datetime.now().isoformat())),
                    subquestion_id=subquestion.subquestion_id
                )

                evidence = Evidence(
                    evidence_id=f"mem_{uuid.uuid4().hex[:8]}",
                    content=hit.content,
                    source=source,
                    subquestion_id=subquestion.subquestion_id,
                    relevance_score=hit.similarity,
                    confidence=hit.similarity
                )
                evidence_list.append(evidence)

                # Add to state
                state.evidence.append(evidence)
                state.sources.append(source)

                # Track retrieval
                state.retrieved_memories.append({
                    "content": hit.content[:200] + "...",
                    "similarity": hit.similarity,
                    "source_id": hit.source_id
                })

            return evidence_list

        except Exception as e:
            print(f"[Executor] Memory search error: {e}")
            return []

    def _needs_external_search(self, state: ResearchState,
                              subquestion: SubQuestion,
                              memory_evidence: List[Evidence]) -> bool:
        """
        Determine if external search is needed based on memory results.

        Returns:
            True if external search should be performed
        """
        # Always search if memory is disabled
        if not config.research.enable_memory:
            return True

        # No memory results -> need external search
        if not memory_evidence:
            return True

        # Check if memory evidence meets confidence threshold
        avg_confidence = sum(e.confidence for e in memory_evidence) / len(memory_evidence)
        if avg_confidence >= state.confidence_threshold:
            return False  # Memory is sufficient

        # Check for recency if query suggests current information
        current_indicators = ['current', 'latest', 'recent', 'now', 'today', 'this year', '2024', '2025']
        if any(indicator in subquestion.question.lower() for indicator in current_indicators):
            # Check if memory is recent (within last 6 months)
            # For simplicity, we'll search externally for current-indicating queries
            return True

        # Low confidence or conflicting evidence -> search externally
        return True

    def _execute_external_searches(self, state: ResearchState,
                                 subquestion: SubQuestion) -> List[Evidence]:
        """Execute external searches (web, Wikipedia) in parallel."""
        external_evidence = []

        # Prepare search tasks
        search_tasks = []

        # Web search task
        if config.retrieval.web_search_max_results > 0:
            search_tasks.append(("web", self._web_search_task, subquestion.question))

        # Wikipedia task
        if config.retrieval.wikipedia_top_k > 0:
            search_tasks.append(("wikipedia", self._wiki_task, subquestion.question))

        # Execute searches in parallel
        if config.research.parallel_retrieval and len(search_tasks) > 1:
            external_evidence = self._execute_parallel_searches(state, subquestion, search_tasks)
        else:
            external_evidence = self._execute_sequential_searches(state, subquestion, search_tasks)

        return external_evidence

    def _web_search_task(self, query: str) -> List[Evidence]:
        """Execute web search and return evidence."""
        try:
            timeout = getattr(config.retrieval, 'web_search_timeout', 15)
            result = web_search(query, timeout_seconds=timeout)
            # Reject error messages and empty/no-results results
            if result and not result.startswith("[") and "no results found" not in result.lower() and "error" not in result.lower():
                source = Source(
                    source_id=f"web_{uuid.uuid4().hex[:8]}",
                    source_type=SourceType.WEB,
                    content=result[:1000],  # Truncate for storage
                    url=None,
                    title=f"Web search results for: {query}",
                    retrieved_at=datetime.now(),
                    subquestion_id=""
                )

                evidence = Evidence(
                    evidence_id=f"web_{uuid.uuid4().hex[:8]}",
                    content=result,
                    source=source,
                    subquestion_id="",
                    relevance_score=0.8,
                    confidence=0.75
                )
                return [evidence]
        except Exception as e:
            print(f"[Executor] Web search error: {e}")
        return []

    def _wiki_task(self, query: str) -> List[Evidence]:
        """Execute Wikipedia lookup and return evidence."""
        try:
            timeout = getattr(config.retrieval, 'web_search_timeout', 15)
            result = wiki_lookup(query, timeout_seconds=timeout)
            # Reject error messages and no-results responses
            if result and not result.startswith("["):
                # Check for error patterns
                result_lower = result.lower()
                if any(x in result_lower for x in ["no wikipedia", "error", "timeout", "disambiguation needed"]):
                    return []
                source = Source(
                    source_id=f"wiki_{uuid.uuid4().hex[:8]}",
                    source_type=SourceType.WIKIPEDIA,
                    content=result[:1000],
                    url=None,
                    title=f"Wikipedia: {query}",
                    retrieved_at=datetime.now(),
                    subquestion_id=""
                )

                evidence = Evidence(
                    evidence_id=f"wiki_{uuid.uuid4().hex[:8]}",
                    content=result,
                    source=source,
                    subquestion_id="",
                    relevance_score=0.85,
                    confidence=0.8
                )
                return [evidence]
        except Exception as e:
            print(f"[Executor] Wikipedia lookup error: {e}")
        return []

    def _execute_parallel_searches(self, state: ResearchState,
                                 subquestion: SubQuestion,
                                 tasks: List[tuple]) -> List[Evidence]:
        """Execute searches in parallel using thread pool."""
        all_evidence = []
        futures = []

        # Submit tasks
        for source_type, task_func, query in tasks:
            future = self.executor_pool.submit(self._execute_search_with_timing,
                                             state, subquestion, source_type, task_func, query)
            futures.append(future)

        # Collect results
        for future in as_completed(futures, timeout=30):
            try:
                evidence = future.result()
                all_evidence.extend(evidence)
            except Exception as e:
                print(f"[Executor] Parallel search error: {e}")

        return all_evidence

    def _execute_sequential_searches(self, state: ResearchState,
                                   subquestion: SubQuestion,
                                   tasks: List[tuple]) -> List[Evidence]:
        """Execute searches sequentially."""
        all_evidence = []
        for source_type, task_func, query in tasks:
            evidence = self._execute_search_with_timing(state, subquestion, source_type, task_func, query)
            all_evidence.extend(evidence)
        return all_evidence

    def _execute_search_with_timing(self, state: ResearchState,
                                  subquestion: SubQuestion,
                                  source_type: str,
                                  task_func,
                                  query: str) -> List[Evidence]:
        """Execute a single search with timing and tracing."""
        start_time = time.time()
        trace_event = state.add_trace_event(
            event_type=f"{source_type}_search",
            component="executor",
            status="started",
            metadata={"query": query}
        )

        try:
            evidence = task_func(query)
            duration = (time.time() - start_time) * 1000

            # Update trace
            trace_event.status = "completed"
            trace_event.duration_ms = duration
            trace_event.metadata.update({
                "results_found": len(evidence),
                "search_time_ms": duration
            })

            # Set subquestion ID on evidence and add to state
            for ev in evidence:
                ev.subquestion_id = subquestion.subquestion_id
                state.evidence.append(ev)
                state.sources.append(ev.source)

            return evidence

        except Exception as e:
            duration = (time.time() - start_time) * 1000
            trace_event.status = "failed"
            trace_event.duration_ms = duration
            trace_event.metadata.update({"error": str(e)})
            print(f"[Executor] {source_type} search failed: {e}")
            return []

    def _combine_evidence(self, state: ResearchState,
                        subquestion: SubQuestion,
                        memory_evidence: List[Evidence],
                        external_evidence: List[Evidence]) -> List[Evidence]:
        """Combine memory and external evidence, removing duplicates."""
        # Combine all evidence
        all_evidence = memory_evidence + external_evidence

        # If external searches failed/returned nothing, still use memory evidence
        if external_evidence and not memory_evidence:
            # External returned something but memory didn't - use external
            pass
        elif memory_evidence and not external_evidence:
            # Memory had results but external failed - use memory (already in all_evidence)
            pass
        elif not external_evidence and not memory_evidence:
            # Both empty - nothing to combine
            pass

        # Simple deduplication based on content similarity
        # In a real system, you might use more sophisticated methods
        unique_evidence = []
        seen_content = set()

        for evidence in all_evidence:
            # Create a simple hash of the content for deduplication
            content_hash = hash(evidence.content[:100])  # First 100 chars
            if content_hash not in seen_content:
                seen_content.add(content_hash)
                unique_evidence.append(evidence)

        # Sort by relevance score (descending)
        unique_evidence.sort(key=lambda x: x.relevance_score, reverse=True)

        # Limit to reasonable number
        max_evidence = 10
        return unique_evidence[:max_evidence]

    def _save_findings(self, state: ResearchState,
                     subquestion: SubQuestion,
                     evidence: List[Evidence]) -> None:
        """Save useful findings to long-term memory."""
        if not config.research.enable_memory:
            return

        try:
            # Save evidence that meets quality threshold
            for ev in evidence:
                if ev.confidence >= 0.6 and len(ev.content) > 50:  # Meaningful content
                    # Create a summary for memory storage
                    memory_content = f"Research finding: {ev.content[:500]}"
                    source_for_memory = Source(
                        source_id=ev.source.source_id,
                        source_type=ev.source.source_type,
                        content=memory_content,
                        retrieved_at=ev.source.retrieved_at,
                        subquestion_id=subquestion.subquestion_id
                    )

                    self.memory.save(
                        content=memory_content,
                        source=source_for_memory,
                        tags=[f"subquestion:{subquestion.subquestion_id}"]
                    )

                    # Track that this was saved
                    state.tool_calls.append({
                        "tool": "save_to_knowledge_base",
                        "subquestion": subquestion.subquestion_id,
                        "timestamp": datetime.now().isoformat()
                    })

        except Exception as e:
            print(f"[Executor] Error saving findings: {e}")