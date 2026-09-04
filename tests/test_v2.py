"""
Test Suite for Agentic RAG Researcher v2.0

Tests the core components of the v2.0 architecture.
"""

import unittest
import sys
import os
from unittest.mock import patch, MagicMock, Mock
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from state import (
    ResearchState, Source, SourceType, Evidence, SubQuestion,
    ResearchPlan, TraceEvent, VerificationStatus, VerificationResult
)
from config import Config, ModelConfig, MemoryConfig, ResearchConfig
from memory import MemorySystem, get_memory, reinitialize_memory
from provenance import ProvenanceTracker, SourceAuthority
from tracing import TraceManager
from planner import Planner, get_planner, QueryComplexity
from synthesis import Synthesizer, SynthesisResult
from verifier import Verifier
from executor import ResearchExecutor
from evaluation import EvaluationFramework, BenchmarkResult, BenchmarkSuite


class TestStateModels(unittest.TestCase):
    """Test state data models."""

    def test_research_state_creation(self):
        """Test creating a research state."""
        state = ResearchState()
        self.assertIsNotNone(state.research_id)
        self.assertEqual(state.status.value, "pending")
        self.assertEqual(state.iteration, 0)
        self.assertEqual(state.max_iterations, 3)

    def test_source_creation(self):
        """Test creating a source."""
        source = Source(
            source_id="test123",
            source_type=SourceType.WEB,
            content="Test content",
            url="https://example.com",
            title="Test Page"
        )
        self.assertEqual(source.source_type, SourceType.WEB)
        self.assertEqual(source.url, "https://example.com")

    def test_evidence_creation(self):
        """Test creating evidence."""
        source = Source(
            source_id="src123",
            source_type=SourceType.WIKIPEDIA,
            content="Wikipedia content"
        )
        evidence = Evidence(
            evidence_id="ev123",
            content="Test evidence",
            source=source,
            subquestion_id="sq123",
            relevance_score=0.8,
            confidence=0.9
        )
        self.assertEqual(evidence.confidence, 0.9)
        self.assertEqual(evidence.source.source_type, SourceType.WIKIPEDIA)

    def test_subquestion_creation(self):
        """Test creating a subquestion."""
        sq = SubQuestion(
            subquestion_id="sq123",
            question="What is X?",
            dependencies=[]
        )
        self.assertFalse(sq.completed)
        self.assertEqual(sq.status, "pending")

    def test_research_plan_creation(self):
        """Test creating a research plan."""
        subquestions = [
            SubQuestion(subquestion_id="sq1", question="Q1"),
            SubQuestion(subquestion_id="sq2", question="Q2"),
        ]
        plan = ResearchPlan(
            subquestions=subquestions,
            requires_decomposition=True,
            original_complexity="complex"
        )
        self.assertEqual(len(plan.subquestions), 2)
        self.assertTrue(plan.requires_decomposition)

    def test_trace_event_creation(self):
        """Test creating trace events."""
        state = ResearchState(research_id="test123")
        event = state.add_trace_event(
            event_type="test_event",
            component="test",
            status="started",
            metadata={"key": "value"}
        )
        self.assertEqual(event.event_type, "test_event")
        self.assertEqual(event.component, "test")
        self.assertEqual(event.status, "started")
        self.assertEqual(event.metadata, {"key": "value"})
        self.assertEqual(len(state.trace_events), 1)

    def test_verification_result(self):
        """Test verification result creation."""
        result = VerificationResult(
            status=VerificationStatus.VERIFIED,
            confidence_score=0.85,
            evidence_gaps=[],
            contradictions=[],
            recommendation="synthesize",
            supporting_sources=["src1", "src2"],
            weak_evidence=[]
        )
        self.assertEqual(result.status, VerificationStatus.VERIFIED)
        self.assertEqual(result.confidence_score, 0.85)


class TestConfig(unittest.TestCase):
    """Test configuration system."""

    def test_default_config(self):
        """Test default configuration values."""
        config = Config()
        self.assertEqual(config.model.model_name, "qwen/qwen3.6-27b")
        self.assertEqual(config.research.max_iterations, 3)
        self.assertEqual(config.research.confidence_threshold, 0.7)
        self.assertTrue(config.research.enable_memory)

    def test_config_from_env(self):
        """Test loading config from environment."""
        os.environ["MAX_ITERATIONS"] = "5"
        os.environ["CONFIDENCE_THRESHOLD"] = "0.8"

        config = Config.from_env()
        self.assertEqual(config.research.max_iterations, 5)
        self.assertEqual(config.research.confidence_threshold, 0.8)


class TestProvenanceTracker(unittest.TestCase):
    """Test provenance tracking."""

    def test_add_provenance(self):
        """Test adding provenance record."""
        tracker = ProvenanceTracker()
        record = tracker.add_provenance(
            evidence_id="ev123",
            content="Test content",
            source_type="web",
            source_title="Test Page",
            source_url="https://example.com",
            subquestion_id="sq123"
        )
        self.assertEqual(record.evidence_id, "ev123")
        self.assertEqual(record.source_type, "web")
        self.assertEqual(len(tracker.records), 1)

    def test_authority_assessment(self):
        """Test source authority assessment."""
        tracker = ProvenanceTracker()

        # High authority
        auth = tracker._assess_authority("web", "https://nih.gov/research")
        self.assertEqual(auth, SourceAuthority.HIGH)

        # Medium authority
        auth = tracker._assess_authority("web", "https://example.com")
        self.assertEqual(auth, SourceAuthority.MEDIUM)

        # Wikipedia
        auth = tracker._assess_authority("wikipedia", "https://wikipedia.org/wiki/Test")
        self.assertEqual(auth, SourceAuthority.MEDIUM)

        # Memory
        auth = tracker._assess_authority("memory", None)
        self.assertEqual(auth, SourceAuthority.UNKNOWN)

    def test_citation_generation(self):
        """Test citation generation."""
        tracker = ProvenanceTracker()
        tracker.add_provenance(
            evidence_id="ev1",
            content="Content 1",
            source_type="web",
            source_title="Test Article",
            source_url="https://example.com/article",
            subquestion_id="sq1"
        )
        tracker.add_provenance(
            evidence_id="ev2",
            content="Content 2",
            source_type="wikipedia",
            source_title="Wikipedia Entry",
            source_url="https://wikipedia.org/wiki/Test",
            subquestion_id="sq1"
        )

        citations = tracker.generate_citations()
        self.assertEqual(len(citations), 2)


class TestTraceManager(unittest.TestCase):
    """Test trace management."""

    def test_record_event(self):
        """Test recording trace events on state."""
        manager = TraceManager()
        state = ResearchState()
        event_id = manager.record_event(
            state=state,
            event_type="test",
            component="test_component",
            status="started",
            metadata={"key": "value"}
        )
        self.assertIsNotNone(event_id)
        self.assertEqual(len(state.trace_events), 1)

    def test_complete_event(self):
        """Test completing a timed event."""
        manager = TraceManager()
        state = ResearchState()
        event_id = manager.record_event(
            state=state,
            event_type="test",
            component="test",
            status="started"
        )
        manager.complete_event(state, event_id, {"result": "success"})
        completed = state.trace_events[0]
        self.assertEqual(completed.status, "completed")
        self.assertIn("result", completed.metadata)

    def test_get_summary(self):
        """Test getting trace summary."""
        manager = TraceManager()
        state = ResearchState()
        manager.record_event(state, "test", "comp", "started")
        manager.record_event(state, "test", "comp", "completed")
        summary = manager.get_summary(state)
        self.assertEqual(summary["total_events"], 2)
        self.assertEqual(summary["by_status"]["completed"], 1)

    def test_export_trace_contains_events(self):
        """Test that exported trace file contains the events from state."""
        manager = TraceManager()
        state = ResearchState(research_id="rt1")
        manager.record_event(state, "research_started", "agent", "started")
        manager.record_event(state, "plan_created", "planner", "completed")
        path = manager.export_trace(state, "rt1")
        self.assertIsNotNone(path)
        import os, json
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(data["summary"]["total_events"], 2)
        self.assertEqual(len(data["events"]), 2)


class TestPlanner(unittest.TestCase):
    """Test research planner."""

    @patch('planner.ChatGroq')
    def test_fallback_planning_simple(self, mock_groq):
        """Test fallback planning for simple query."""
        planner = Planner()
        query = "What is the capital of France?"
        result = planner._fallback_plan(query)
        self.assertEqual(result.complexity, "simple")
        self.assertFalse(result.plan.requires_decomposition)
        self.assertEqual(len(result.plan.subquestions), 1)

    @patch('planner.ChatGroq')
    def test_fallback_planning_complex(self, mock_groq):
        """Test fallback planning for complex query."""
        planner = Planner()
        query = "What is climate change and how does it affect agriculture and what can we do about it?"
        result = planner._fallback_plan(query)
        self.assertIn(result.complexity, ["moderate", "complex"])


class TestSynthesizer(unittest.TestCase):
    """Test answer synthesis."""

    def test_synthesis_result_creation(self):
        """Test synthesis result."""
        result = SynthesisResult(
            final_answer="Test answer",
            confidence_score=0.8,
            evidence_summary="Summary",
            citations=["[WEB] Source"],
            provenance_report={},
            unsupported_claims=[],
            research_metadata={}
        )
        self.assertEqual(result.confidence_score, 0.8)


class TestVerifier(unittest.TestCase):
    """Test evidence verification."""

    def test_verify_no_evidence(self):
        """Test verification with no evidence."""
        verifier = Verifier()
        state = ResearchState()
        state.evidence = []
        result = verifier.verify(state)
        self.assertEqual(result.status, VerificationStatus.INSUFFICIENT)
        self.assertEqual(result.confidence_score, 0.0)
        self.assertEqual(result.recommendation, "research_more")

    def test_verify_sufficient_evidence(self):
        """Test verification with sufficient evidence."""
        verifier = Verifier()

        # Create mock evidence with high confidence
        source = Source(
            source_id="src1",
            source_type=SourceType.WEB,
            content="Test content"
        )
        state = ResearchState()
        state.evidence = [
            Evidence(
                evidence_id="ev1",
                content="Evidence 1",
                source=source,
                subquestion_id="sq1",
                confidence=0.8,
                relevance_score=0.8
            ),
            Evidence(
                evidence_id="ev2",
                content="Evidence 2",
                source=source,
                subquestion_id="sq1",
                confidence=0.75,
                relevance_score=0.7
            ),
            Evidence(
                evidence_id="ev3",
                content="Evidence 3",
                source=source,
                subquestion_id="sq2",
                confidence=0.85,
                relevance_score=0.9
            ),
        ]
        state.research_plan = ResearchPlan(
            subquestions=[
                SubQuestion(subquestion_id="sq1", question="Q1"),
                SubQuestion(subquestion_id="sq2", question="Q2"),
            ],
            requires_decomposition=True,
            original_complexity="moderate"
        )
        result = verifier.verify(state)
        self.assertIn(result.status, [VerificationStatus.VERIFIED, VerificationStatus.INSUFFICIENT])


class TestBenchmark(unittest.TestCase):
    """Test evaluation framework."""

    def test_benchmark_suite_creation(self):
        """Test creating benchmark suite."""
        suite = BenchmarkSuite(name="Test Suite", description="Test")
        suite.add_question("What is X?", expected=["answer"])
        self.assertEqual(len(suite.questions), 1)

    def test_benchmark_result_creation(self):
        """Test benchmark result."""
        result = BenchmarkResult(
            question="Test question",
            expected_keywords=["keyword1"],
            success=True,
            confidence=0.8,
            execution_time_ms=1000,
            evidence_count=3,
            citations=2,
            iterations=1
        )
        self.assertTrue(result.success)
        self.assertEqual(result.confidence, 0.8)


class TestResearchExecutor(unittest.TestCase):
    """Test research executor."""

    @patch('executor.ChatGroq')
    def test_executor_initialization(self, mock_groq):
        """Test executor initializes correctly."""
        executor = ResearchExecutor()
        self.assertIsNotNone(executor.memory)
        self.assertIsNotNone(executor.provenance)
        self.assertIsNotNone(executor.trace_manager)


class TestIntegration(unittest.TestCase):
    """Integration tests for the full system."""

    def test_full_state_workflow(self):
        """Test a full state workflow."""
        state = ResearchState()
        state.original_query = "Test query"

        # Add subquestions
        sq1 = SubQuestion(subquestion_id="sq1", question="What is A?")
        sq2 = SubQuestion(subquestion_id="sq2", question="What is B?")
        state.research_plan = ResearchPlan(
            subquestions=[sq1, sq2],
            requires_decomposition=True,
            original_complexity="moderate"
        )

        # Simulate execution
        source = Source(
            source_id="src1",
            source_type=SourceType.WEB,
            content="Information about A"
        )
        evidence = Evidence(
            evidence_id="ev1",
            content="Information about A",
            source=source,
            subquestion_id="sq1",
            confidence=0.8
        )
        state.evidence.append(evidence)
        state.sources.append(source)
        sq1.findings.append(evidence)
        sq1.completed = True

        # Verify state
        self.assertEqual(len(state.evidence), 1)
        self.assertTrue(sq1.completed)
        self.assertEqual(state.iteration, 0)


if __name__ == "__main__":
    # Run tests with verbosity
    unittest.main(verbosity=2)