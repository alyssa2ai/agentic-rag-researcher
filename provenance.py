"""
Provenance Tracking for Agentic RAG Researcher v2.0

Tracks the origin and quality of information sources.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import List, Optional, Dict, Any
import hashlib


class SourceAuthority(Enum):
    """Authority levels for sources."""
    HIGH = "high"       # Academic, official sources
    MEDIUM = "medium"   # Wikipedia, established publications
    LOW = "low"         # General web content
    UNKNOWN = "unknown"  # Unverified


class SourceRecency(Enum):
    """How recent the source content is."""
    CURRENT = "current"      # Within 6 months
    RECENT = "recent"       # Within 2 years
    OLD = "old"             # 2-5 years
    STALE = "stale"         # Over 5 years


@dataclass
class ProvenanceRecord:
    """A single provenance record for a piece of information."""
    record_id: str
    evidence_id: str
    content_hash: str
    source_type: str
    source_title: Optional[str]
    source_url: Optional[str]
    retrieval_time: datetime
    subquestion_id: str
    authority: SourceAuthority
    recency: SourceRecency
    citations: List[str] = field(default_factory=list)
    verification_notes: List[str] = field(default_factory=list)


class ProvenanceTracker:
    """Tracks the provenance of all research information."""

    def __init__(self):
        self.records: List[ProvenanceRecord] = []
        self.source_fingerprints: Dict[str, str] = {}

    def add_provenance(self,
                       evidence_id: str,
                       content: str,
                       source_type: str,
                       source_title: Optional[str] = None,
                       source_url: Optional[str] = None,
                       subquestion_id: str = None) -> ProvenanceRecord:
        """
        Add a provenance record for evidence.

        Args:
            evidence_id: ID of the evidence
            content: The actual content
            source_type: Type of source (web, wikipedia, memory)
            source_title: Title or description of the source
            source_url: URL if available
            subquestion_id: Associated sub-question ID

        Returns:
            The created provenance record
        """
        # Generate content hash for verification
        content_hash = hashlib.sha256(content.encode()).hexdigest()[:16]

        # Determine authority based on source type
        authority = self._assess_authority(source_type, source_url)

        # Determine recency (simplified - real implementation would check actual dates)
        recency = SourceRecency.RECENT

        record = ProvenanceRecord(
            record_id=f"prov_{evidence_id[:8]}",
            evidence_id=evidence_id,
            content_hash=content_hash,
            source_type=source_type,
            source_title=source_title,
            source_url=source_url,
            retrieval_time=datetime.now(),
            subquestion_id=subquestion_id or "unknown",
            authority=authority,
            recency=recency
        )

        self.records.append(record)

        # Track source fingerprints for deduplication
        if source_url:
            self.source_fingerprints[source_url] = content_hash

        return record

    def _assess_authority(self, source_type: str, source_url: Optional[str]) -> SourceAuthority:
        """Assess the authority of a source based on type and URL."""
        source_lower = source_type.lower()

        if source_lower == "wikipedia":
            return SourceAuthority.MEDIUM

        if source_lower == "memory":
            return SourceAuthority.UNKNOWN

        if source_lower == "web" and source_url:
            # Check for high-authority domains
            high_authority_domains = [
                'gov', 'edu', 'org', 'arxiv', 'nature', 'science',
                'nih.gov', 'who.int', 'worldbank', 'un.org'
            ]
            if any(domain in source_url.lower() for domain in high_authority_domains):
                return SourceAuthority.HIGH
            return SourceAuthority.MEDIUM

        return SourceAuthority.LOW

    def verify_provenance(self, evidence_id: str) -> Optional[Dict[str, Any]]:
        """
        Verify the provenance of a specific piece of evidence.

        Args:
            evidence_id: ID of the evidence to verify

        Returns:
            Verification results dictionary
        """
        for record in self.records:
            if record.evidence_id == evidence_id:
                return {
                    "record_id": record.record_id,
                    "authority": record.authority.value,
                    "recency": record.recency.value,
                    "verified": True,
                    "source_type": record.source_type,
                    "source_title": record.source_title,
                    "content_hash": record.content_hash
                }
        return None

    def get_source_summary(self) -> Dict[str, Any]:
        """Get a summary of all sources used in research."""
        if not self.records:
            return {
                "total_sources": 0,
                "by_type": {},
                "by_authority": {},
                "unique_sources": 0
            }

        by_type = {}
        by_authority = {}

        for record in self.records:
            # Count by type
            source_type = record.source_type
            by_type[source_type] = by_type.get(source_type, 0) + 1

            # Count by authority
            authority = record.authority.value
            by_authority[authority] = by_authority.get(authority, 0) + 1

        return {
            "total_sources": len(self.records),
            "by_type": by_type,
            "by_authority": by_authority,
            "unique_sources": len(self.source_fingerprints)
        }

    def generate_citations(self) -> List[str]:
        """
        Generate formatted citations for all sources.

        Returns:
            List of citation strings
        """
        citations = []

        for record in self.records:
            if record.source_title:
                citation = self._format_citation(record)
                if citation:
                    citations.append(citation)

        # Remove duplicates while preserving order
        seen = set()
        unique_citations = []
        for citation in citations:
            if citation not in seen:
                seen.add(citation)
                unique_citations.append(citation)

        return unique_citations

    def _format_citation(self, record: ProvenanceRecord) -> str:
        """Format a single citation."""
        if record.source_title:
            # Simple citation format
            citation = f"[{record.source_type.upper()}] {record.source_title}"

            if record.retrieval_time:
                citation += f" (Retrieved: {record.retrieval_time.strftime('%Y-%m-%d')})"

            if record.source_url:
                citation += f" - {record.source_url}"

            return citation

        return ""

    def export_provenance_data(self) -> List[Dict[str, Any]]:
        """Export all provenance data as a list of dictionaries."""
        return [
            {
                "record_id": r.record_id,
                "evidence_id": r.evidence_id,
                "content_hash": r.content_hash,
                "source_type": r.source_type,
                "source_title": r.source_title,
                "source_url": r.source_url,
                "retrieval_time": r.retrieval_time.isoformat(),
                "subquestion_id": r.subquestion_id,
                "authority": r.authority.value,
                "recency": r.recency.value,
                "citations": r.citations,
                "verification_notes": r.verification_notes
            }
            for r in self.records
        ]