"""
Evidence Verifier for Agentic RAG Researcher v2.0

Verifies evidence quality, checks for contradictions, and determines if more research is needed.
"""

import time
from dataclasses import dataclass
from typing import List, Dict, Any, Optional
from collections import defaultdict

from state import (
    ResearchState, Evidence, VerificationStatus, VerificationResult, SourceType
)
from config import config


@dataclass
class VerificationCriteria:
    """Criteria for evidence verification."""
    min_sources_per_claim: int = 2
    min_confidence: float = 0.5
    source_diversity_weight: float = 0.2
    contradiction_threshold: float = 0.7


class Verifier:
    """
    Verifies collected evidence for quality and completeness.

    The verifier performs several checks:
    1. Source coverage - Are there enough sources?
    2. Evidence strength - Do sources agree?
    3. Contradiction detection - Are there conflicting claims?
    4. Gap analysis - What information is still missing?
    5. Confidence assessment - How confident can we be?

    The verification is based on observable properties, not calibrated probability.
    """

    def __init__(self, confidence_threshold: float = None):
        self.confidence_threshold = confidence_threshold or config.research.confidence_threshold
        self.criteria = VerificationCriteria()
        self._contradiction_cache: Dict[str, float] = {}

    def verify(self, state: ResearchState) -> VerificationResult:
        """
        Verify the current research state and determine if more research is needed.

        Args:
            state: Current research state

        Returns:
            VerificationResult with recommendations
        """
        start_time = time.time()

        # Step 1: Assess source coverage
        source_coverage = self._assess_source_coverage(state)

        # Step 2: Check for contradictions
        contradictions = self._detect_contradictions(state)

        # Step 3: Identify evidence gaps
        gaps = self._identify_gaps(state)

        # Step 4: Assess weak evidence
        weak_evidence = self._assess_weak_evidence(state)

        # Step 5: Determine overall confidence
        confidence_score = self._calculate_confidence(
            state, source_coverage, contradictions, gaps
        )

        # Step 6: Make recommendation
        recommendation = self._make_recommendation(
            state, confidence_score, gaps, contradictions
        )

        # Step 7: Determine verification status
        status = self._determine_status(
            state, confidence_score, gaps, contradictions
        )

        duration_ms = (time.time() - start_time) * 1000

        # Update state with verification result
        verification_result = VerificationResult(
            status=status,
            confidence_score=confidence_score,
            evidence_gaps=gaps,
            contradictions=contradictions,
            recommendation=recommendation,
            supporting_sources=self._get_supporting_sources(state),
            weak_evidence=weak_evidence
        )

        state.verification_result = verification_result

        # Add trace event
        state.add_trace_event(
            event_type="verification_completed",
            component="verifier",
            status="completed",
            duration_ms=duration_ms,
            metadata={
                "confidence_score": confidence_score,
                "recommendation": recommendation,
                "status": status.value,
                "gaps_count": len(gaps),
                "contradictions_count": len(contradictions)
            }
        )

        return verification_result

    def _assess_source_coverage(self, state: ResearchState) -> Dict[str, Any]:
        """
        Assess how well sources cover the research question.

        Returns:
            Coverage assessment dictionary
        """
        if not state.evidence:
            return {
                "total_sources": 0,
                "by_type": {},
                "has_multiple_sources": False,
                "coverage_score": 0.0
            }

        # Count sources by type
        by_type = defaultdict(int)
        for ev in state.evidence:
            by_type[ev.source.source_type.value] += 1

        # Check if we have multiple independent sources
        has_multiple = len(by_type) >= 2 or len(state.evidence) >= 3

        # Calculate coverage score (simple heuristic)
        coverage_score = min(1.0, len(state.evidence) / 5.0)  # 5+ evidence items = full coverage

        return {
            "total_sources": len(state.evidence),
            "by_type": dict(by_type),
            "has_multiple_sources": has_multiple,
            "coverage_score": coverage_score
        }

    def _detect_contradictions(self, state: ResearchState) -> List[Dict[str, Any]]:
        """
        Detect contradictions between sources.

        This is a simplified heuristic-based detection. A real implementation
        would use NLP to compare semantic content.

        Args:
            state: Current research state

        Returns:
            List of detected contradictions
        """
        contradictions = []

        if len(state.evidence) < 2:
            return contradictions

        # Simple keyword-based contradiction detection
        # Look for negated claims in the same topic
        negation_indicators = [
            ("not", "but", "however", "although"),
            ("increase", "decrease"),
            ("positive", "negative"),
            ("supports", "opposes", "rejects"),
            ("true", "false"),
        ]

        for i, ev1 in enumerate(state.evidence):
            for ev2 in state.evidence[i+1:]:
                content1 = ev1.content.lower()
                content2 = ev2.content.lower()

                # Check for negation patterns
                for neg_set in negation_indicators:
                    found_in_1 = any(neg in content1 for neg in neg_set)
                    found_in_2 = any(neg in content2 for neg in neg_set)

                    if found_in_1 and found_in_2:
                        # Check if they're in the same subquestion context
                        if ev1.subquestion_id == ev2.subquestion_id:
                            contradictions.append({
                                "type": "potential_negation",
                                "evidence_1": ev1.evidence_id,
                                "evidence_2": ev2.evidence_id,
                                "description": "Conflicting indicators found in same context",
                                "severity": "medium"
                            })

        return contradictions[:5]  # Limit to top 5 contradictions

    def _identify_gaps(self, state: ResearchState) -> List[str]:
        """
        Identify gaps in the evidence.

        Args:
            state: Current research state

        Returns:
            List of identified gaps
        """
        gaps = []

        # Check if we have any evidence at all
        if len(state.evidence) == 0:
            gaps.append("No evidence collected")
            return gaps

        # Check for source diversity
        source_types = set(ev.source.source_type.value for ev in state.evidence)
        if len(source_types) == 1:
            gaps.append("Only one source type used; consider additional source types")

        # Check for subquestion coverage
        if state.research_plan and state.research_plan.subquestions:
            completed_subquestions = sum(
                1 for sq in state.research_plan.subquestions if sq.completed
            )
            total_subquestions = len(state.research_plan.subquestions)

            if completed_subquestions < total_subquestions:
                gaps.append(
                    f"Incomplete coverage: {completed_subquestions}/{total_subquestions} "
                    f"subquestions completed"
                )

        # Check for low-relevance evidence
        low_relevance_count = sum(
            1 for ev in state.evidence if ev.relevance_score < 0.5
        )
        if low_relevance_count > len(state.evidence) / 2:
            gaps.append(
                "Many evidence items have low relevance; "
                "consider refining the search strategy"
            )

        # Check for confidence distribution
        avg_confidence = sum(ev.confidence for ev in state.evidence) / len(state.evidence)
        if avg_confidence < 0.5:
            gaps.append(
                "Overall evidence confidence is low; "
                "consider additional verification"
            )

        return gaps

    def _assess_weak_evidence(self, state: ResearchState) -> List[str]:
        """
        Identify weak evidence items.

        Args:
            state: Current research state

        Returns:
            List of weak evidence identifiers
        """
        weak_evidence = []

        for ev in state.evidence:
            reasons = []

            if ev.confidence < 0.4:
                reasons.append("low_confidence")

            if ev.relevance_score < 0.4:
                reasons.append("low_relevance")

            if ev.source.source_type == SourceType.MEMORY:
                # Memory evidence is inherently less certain
                reasons.append("memory_source")

            if len(ev.content) < 50:
                reasons.append("insufficient_content")

            if reasons:
                weak_evidence.append(
                    f"{ev.evidence_id}: {', '.join(reasons)}"
                )

        return weak_evidence

    def _calculate_confidence(
            self, state: ResearchState,
            source_coverage: Dict[str, Any],
            contradictions: List[Dict],
            gaps: List[str]) -> float:
        """
        Calculate confidence score based on observable properties.

        This is a heuristic, NOT a calibrated probability.
        """
        # Base score from evidence count
        if len(state.evidence) == 0:
            return 0.0

        evidence_score = min(1.0, len(state.evidence) / 5.0) * 0.4

        # Source diversity bonus
        source_diversity = min(1.0, len(source_coverage["by_type"]) / 3.0) * 0.2

        # Average confidence of evidence
        avg_evidence_conf = sum(ev.confidence for ev in state.evidence) / len(state.evidence)
        confidence_score = avg_evidence_conf * 0.3

        # Penalty for contradictions
        contradiction_penalty = len(contradictions) * 0.05

        # Penalty for gaps
        gap_penalty = len(gaps) * 0.03

        # Calculate final score
        final_score = evidence_score + source_diversity + confidence_score
        final_score -= contradiction_penalty + gap_penalty

        # Clamp to [0, 1]
        return max(0.0, min(1.0, round(final_score, 2)))

    def _make_recommendation(
            self, state: ResearchState,
            confidence_score: float,
            gaps: List[str],
            contradictions: List[Dict]) -> str:
        """
        Make a recommendation based on verification results.

        Returns:
            Recommendation string: "synthesize" or "research_more"
        """
        # Check iteration limit
        if state.iteration >= state.max_iterations:
            return "synthesize"  # Can't research more, must synthesize

        # Check if we have enough evidence to synthesize
        if len(state.evidence) < self.criteria.min_sources_per_claim:
            return "research_more"

        # Check if confidence meets threshold
        if confidence_score >= self.confidence_threshold:
            return "synthesize"

        # Check for critical gaps
        critical_gaps = [
            g for g in gaps if "No evidence" in g or "Incomplete" in g
        ]
        if critical_gaps:
            return "research_more"

        # Check contradiction severity
        severe_contradictions = [
            c for c in contradictions if c.get("severity") == "high"
        ]
        if severe_contradictions:
            return "research_more"

        # Default: if we have some evidence and confidence is reasonable, synthesize
        if confidence_score >= 0.4 and len(state.evidence) >= 2:
            return "synthesize"

        # Otherwise, research more
        return "research_more"

    def _determine_status(
            self, state: ResearchState,
            confidence_score: float,
            gaps: List[str],
            contradictions: List[Dict]) -> VerificationStatus:
        """
        Determine the overall verification status.
        """
        if len(contradictions) > 2:
            return VerificationStatus.CONFLICTING

        if confidence_score >= self.confidence_threshold:
            if not gaps:
                return VerificationStatus.VERIFIED
            else:
                return VerificationStatus.VERIFIED  # Still verified, with caveats

        if len(gaps) > 2:
            return VerificationStatus.INSUFFICIENT

        # Check if we have any evidence
        if len(state.evidence) == 0:
            return VerificationStatus.INSUFFICIENT

        # Check if we have minimum evidence
        if len(state.evidence) < 2:
            return VerificationStatus.INSUFFICIENT

        return VerificationStatus.VERIFIED  # Default to verified with low confidence

    def _get_supporting_sources(self, state: ResearchState) -> List[str]:
        """Get list of source IDs that support the research."""
        return [
            ev.source.source_id for ev in state.evidence
            if ev.confidence >= 0.6
        ]