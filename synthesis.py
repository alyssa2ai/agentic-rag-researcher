"""
Answer Synthesis for Agentic RAG Researcher v2.0

Synthesizes the final answer from collected evidence.
"""

import time
from dataclasses import dataclass
from typing import List, Optional, Dict, Any
from datetime import datetime

from provenance import ProvenanceTracker
from state import Evidence, Source


@dataclass
class SynthesisResult:
    """Result of answer synthesis."""
    final_answer: str
    confidence_score: float
    evidence_summary: str
    citations: List[str]
    provenance_report: Dict[str, Any]
    unsupported_claims: List[str]
    research_metadata: Dict[str, Any]


class Synthesizer:
    """
    Synthesizes the final answer from collected research evidence.

    Key design principles:
    - Never make unsupported claims
    - Always ground statements in collected evidence
    - Report uncertainty when evidence is insufficient
    - Preserve source provenance
    """

    def __init__(self):
        self.provenance = ProvenanceTracker()

    def synthesize(self,
                   original_query: str,
                   evidence: List[Evidence],
                   sources: List[Source],
                   research_state) -> SynthesisResult:
        """
        Synthesize the final answer from collected evidence.

        Args:
            original_query: The user's original research query
            evidence: List of evidence items
            sources: List of source objects
            research_state: Current research state

        Returns:
            SynthesisResult containing the final answer and metadata
        """
        start_time = time.time()

        # Step 1: Categorize evidence by confidence
        verified_evidence = []
        unverified_evidence = []

        for ev in evidence:
            if ev.confidence >= 0.7:
                verified_evidence.append(ev)
            else:
                unverified_evidence.append(ev)

        # Step 2: Build answer parts from verified evidence
        answer_parts = self._build_answer_parts(verified_evidence)

        # Step 3: Identify gaps and unsupported claims
        unsupported_claims = self._identify_unsupported_claims(
            answer_parts, unverified_evidence, evidence
        )

        # Step 4: Generate citations from provenance
        citations = self._generate_citations_from_evidence(evidence, sources)

        # Step 5: Calculate overall confidence
        confidence_score = self._calculate_confidence(
            verified_evidence, unverified_evidence
        )

        # Step 6: Build provenance report
        provenance_report = self._build_provenance_report(evidence, sources)

        # Step 7: Create evidence summary
        evidence_summary = self._build_evidence_summary(verified_evidence)

        # Step 8: Compose final answer
        final_answer = self._compose_final_answer(
            original_query, answer_parts, confidence_score, evidence_summary, unsupported_claims
        )

        # Step 9: Research metadata
        research_metadata = {
            "iteration_count": getattr(research_state, 'iteration', 0),
            "max_iterations": getattr(research_state, 'max_iterations', 3),
            "evidence_count": len(evidence),
            "verified_evidence_count": len(verified_evidence),
            "unverified_evidence_count": len(unverified_evidence),
            "synthesis_time_ms": (time.time() - start_time) * 1000,
        }

        return SynthesisResult(
            final_answer=final_answer,
            confidence_score=confidence_score,
            evidence_summary=evidence_summary,
            citations=citations,
            provenance_report=provenance_report,
            unsupported_claims=unsupported_claims,
            research_metadata=research_metadata
        )

    def _build_answer_parts(self, verified_evidence: List[Evidence]) -> List[Dict[str, Any]]:
        """Build answer parts from verified evidence."""
        parts = []

        if not verified_evidence:
            return [{"topic": "general", "content": "Insufficient evidence to answer the query", "confidence": 0.0}]

        # Sort by confidence (descending)
        sorted_evidence = sorted(verified_evidence, key=lambda x: x.confidence, reverse=True)

        for ev in sorted_evidence:
            content = ev.content
            # Determine a simple topic label from the first few words
            words = content.split()[:10]
            topic = " ".join(words) if words else "general"

            parts.append({
                "topic": topic,
                "content": content[:300] + ("..." if len(content) > 300 else ""),
                "confidence": ev.confidence,
                "source_type": ev.source.source_type.value,
                "evidence_id": ev.evidence_id,
            })

        return parts

    def _identify_unsupported_claims(self,
                                    answer_parts: List[Dict[str, Any]],
                                    unverified_evidence: List[Evidence],
                                    all_evidence: List[Evidence]) -> List[str]:
        """Identify claims in the answer that lack sufficient evidence."""
        unsupported = []

        # Check if there's insufficient evidence overall
        if len(all_evidence) == 0:
            unsupported.append("No evidence was retrieved to support any conclusions")
            return unsupported

        # Check for low-confidence evidence
        for part in answer_parts:
            if part.get("confidence", 0) < 0.3:
                content_preview = part.get('content', '')[:100]
                unsupported.append(f"Low-confidence claim: {content_preview}...")

        # If we have very few evidence items, flag the answer as tentative
        if len(all_evidence) < 2:
            unsupported.append(
                "Insufficient evidence for comprehensive answer; "
                "conclusions should be treated as tentative"
            )

        # Flag answers that rely on unverified evidence
        if len(unverified_evidence) > len([e for e in all_evidence if e.confidence >= 0.7]):
            unsupported.append(
                "A significant portion of the evidence is unverified; "
                "consider additional research for higher confidence"
            )

        return unsupported

    def _generate_citations_from_evidence(
            self, evidence: List[Evidence], sources: List[Source]) -> List[str]:
        """Generate citations from evidence and sources."""
        citations = []
        seen_citations = set()

        # Generate citations from evidence sources
        for ev in evidence:
            source = ev.source
            citation = self._format_source_citation(source)
            if citation and citation not in seen_citations:
                seen_citations.add(citation)
                citations.append(citation)

        # Also add citations from sources not in evidence
        for source in sources:
            citation = self._format_source_citation(source)
            if citation and citation not in seen_citations:
                seen_citations.add(citation)
                citations.append(citation)

        return citations

    def _format_source_citation(self, source: Source) -> Optional[str]:
        """Format a source as a citation."""
        if source.source_type.value == 'memory':
            return None  # Skip memory citations in final output

        # Simple citation format
        citation = f"[{source.source_type.value.upper()}]"

        if source.title:
            citation += f" {source.title}"

        # Add time info
        try:
            citation += f" (Retrieved: {source.retrieved_at.strftime('%Y-%m-%d')})"
        except Exception:
            pass

        return citation if len(citation) > 3 else None

    def _calculate_confidence(
            self, verified_evidence: List[Evidence],
            unverified_evidence: List[Evidence]) -> float:
        """
        Calculate overall confidence in the answer.

        Heuristic based on observable properties, not calibrated probability.
        """
        # Base confidence from verified evidence
        if verified_evidence:
            base_conf = sum(ev.confidence for ev in verified_evidence) / len(verified_evidence)
        else:
            base_conf = 0.3  # Low base for insufficient evidence

        # Penalize for unverified evidence
        penalty = len(unverified_evidence) * 0.05

        # Cap at reasonable range
        confidence = max(0.0, min(1.0, base_conf - penalty))

        # If very few evidence items, reduce confidence further
        if len(verified_evidence) < 2:
            confidence *= 0.7

        return round(confidence, 2)

    def _build_evidence_summary(self, verified_evidence: List[Evidence]) -> str:
        """Build a summary of the evidence used."""
        if not verified_evidence:
            return "No evidence could be verified."

        # Summarize key points
        summary_parts = []
        for ev in verified_evidence[:5]:  # Top 5 items
            content_preview = ev.content[:150]
            summary_parts.append(content_preview)

        summary = " | ".join(summary_parts)
        summary += f" ({len(verified_evidence)} verified sources)"

        return summary

    def _build_provenance_report(
            self, evidence: List[Evidence], sources: List[Source]) -> Dict[str, Any]:
        """Build a provenance report for the research."""
        # Source distribution
        source_summary = {}
        for source in sources:
            s_type = source.source_type.value
            source_summary[s_type] = source_summary.get(s_type, 0) + 1

        # Evidence by source type
        evidence_by_source = {}
        for ev in evidence:
            s_type = ev.source.source_type.value
            evidence_by_source[s_type] = evidence_by_source.get(s_type, 0) + 1

        return {
            "total_evidence_items": len(evidence),
            "total_sources": len(sources),
            "source_distribution": source_summary,
            "evidence_by_source": evidence_by_source,
            "provenance_records": len(self.provenance.records),
        }

    def _compose_final_answer(
            self, original_query: str,
            answer_parts: List[Dict[str, Any]],
            confidence_score: float,
            evidence_summary: str,
            unsupported_claims: List[str]) -> str:
        """Compose the final formatted answer."""
        # Build the answer structure
        answer_sections = []

        # Opening statement
        answer_sections.append(f"# Research Question: {original_query}\n")

        # Main answer sections
        if answer_parts and any(p.get("confidence", 0) > 0 for p in answer_parts):
            answer_sections.append("## Findings\n")
            for i, part in enumerate(answer_parts, 1):
                confidence_indicator = ""
                if part.get("confidence", 0) >= 0.7:
                    confidence_indicator = " ✅"
                elif part.get("confidence", 0) >= 0.4:
                    confidence_indicator = " ⚠️"
                else:
                    confidence_indicator = " ❌"

                answer_sections.append(f"**{i}.** {part['content']}{confidence_indicator}\n")
        else:
            answer_sections.append("_Insufficient evidence to provide a definitive answer._\n")

        # Evidence summary
        answer_sections.append(f"\n## Evidence Summary\n{evidence_summary}\n")

        # Confidence score
        confidence_label = ""
        if confidence_score >= 0.7:
            confidence_label = "High confidence"
        elif confidence_score >= 0.4:
            confidence_label = "Moderate confidence"
        else:
            confidence_label = "Low confidence (insufficient evidence)"

        answer_sections.append(f"\n## Confidence\n{confidence_label} ({confidence_score})\n")

        # Unsupported claims section (transparency)
        if unsupported_claims:
            answer_sections.append("\n## Important Limitations\n")
            for claim in unsupported_claims:
                answer_sections.append(f"- {claim}")
            answer_sections.append("")

        # Research metadata footer
        answer_sections.append(
            f"\n---\n*Research synthesis completed with {len(answer_parts)} evidence items. "
            f"See trace for detailed execution history.*"
        )

        return "\n".join(answer_sections)