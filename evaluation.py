"""
Evaluation Framework for Agentic RAG Researcher v2.0

Provides benchmarking and evaluation capabilities.
"""

import json
import time
from typing import List, Dict, Any, Optional, Callable
from pathlib import Path
from dataclasses import dataclass, field


@dataclass
class BenchmarkResult:
    """Result of a single benchmark run."""
    question: str
    expected_keywords: List[str] = field(default_factory=list)
    expected_answers: List[str] = field(default_factory=list)
    success: bool = False
    confidence: float = 0.0
    execution_time_ms: float = 0.0
    evidence_count: int = 0
    citations: int = 0
    iterations: int = 0
    error: Optional[str] = None
    partial_results: bool = False
    methodology: Dict[str, Any] = field(default_factory=dict)


@dataclass
class BenchmarkSuite:
    """A collection of research questions for evaluation."""
    name: str
    questions: List[str] = field(default_factory=list)
    description: str = ""
    evaluation_criteria: List[str] = field(default_factory=list)

    def add_question(self, question: str, **kwargs):
        """Add a research question to the suite."""
        self.questions.append({
            "question": question,
            "expected": kwargs.get("expected", []),
            "criteria": kwargs.get("criteria", []),
        })


class EvaluationFramework:
    """
    Framework for evaluating the research agent's performance.

    Supports:
    - Running benchmarks against a suite of questions
    - Comparing v1.0 vs v2.0 performance
    - Collecting measurable metrics
    - Generating reports
    """

    def __init__(self, agent):
        self.agent = agent

    def run_benchmark(self, suite: BenchmarkSuite) -> List[BenchmarkResult]:
        """
        Run a benchmark suite.

        Args:
            suite: BenchmarkSuite containing research questions

        Returns:
            List of BenchmarkResult for each question
        """
        results = []

        for item in suite.questions:
            question = item["question"]
            expected = item.get("expected", [])

            print(f"\nEvaluating: {question[:80]}...")

            start_time = time.time()

            try:
                result = self.agent.run(question)

                elapsed_ms = (time.time() - start_time) * 1000

                # Analyze result
                analysis = self._analyze_result(
                    result, question, expected, elapsed_ms
                )

                benchmark_result = BenchmarkResult(
                    question=question,
                    expected_keywords=expected,
                    success=analysis["success"],
                    confidence=analysis.get("confidence", 0.0),
                    execution_time_ms=elapsed_ms,
                    evidence_count=analysis.get("evidence_count", 0),
                    citations=analysis.get("citations", 0),
                    iterations=analysis.get("iterations", 0),
                    error=analysis.get("error"),
                    partial_results=analysis.get("partial_results", False),
                    methodology=analysis.get("methodology", {}),
                )

                results.append(benchmark_result)

            except Exception as e:
                elapsed_ms = (time.time() - start_time) * 1000
                print(f"  Error: {e}")

                benchmark_result = BenchmarkResult(
                    question=question,
                    success=False,
                    execution_time_ms=elapsed_ms,
                    error=str(e),
                )
                results.append(benchmark_result)

        return results

    def _analyze_result(
        self,
        result: dict,
        question: str,
        expected: List[str],
        elapsed_ms: float,
    ) -> Dict[str, Any]:
        """Analyze a research result against expected outcomes."""
        analysis = {
            "success": result.get("success", False),
            "confidence": result.get("confidence", 0.0),
            "evidence_count": 0,
            "citations": result.get("citations", []).__len__() if result.get("success") else 0,
            "iterations": result.get("iterations", 0),
            "error": result.get("error"),
            "partial_results": False,
            "methodology": {},
        }

        if result.get("success"):
            # Count evidence items
            evidence = result.get("evidence", {})
            analysis["evidence_count"] = evidence.get("count", 0)

            # Check for expected keywords in answer
            answer = result.get("answer", "")
            if answer:
                found_keywords = [
                    kw for kw in expected if kw.lower() in answer.lower()
                ]
                analysis["partial_results"] = len(found_keywords) > 0
                analysis["found_keywords_count"] = len(found_keywords)
            else:
                analysis["found_keywords_count"] = 0

            # Check methodology
            analysis["methodology"] = {
                "iterations": analysis["iterations"],
                "verification_status": result.get("metrics", {}).get(
                    "verification_status", "unknown"
                ),
            }

        return analysis

    def run_comparative_benchmark(
        self,
        v2_suite: BenchmarkSuite,
        v1_results: List[BenchmarkResult] = None,
    ) -> Dict[str, Any]:
        """
        Run comparative benchmark between v2.0 and v1.0 baseline.

        Args:
            v2_suite: BenchmarkSuite for v2.0
            v1_results: Benchmark results from v1.0 (optional)

        Returns:
            Comparative analysis dictionary
        """
        v2_results = self.run_benchmark(v2_suite)

        comparison = {
            "v2_suite_name": v2_suite.name,
            "v2_total_questions": len(v2_suite.questions),
            "v2_results": v2_results,
        }

        # Calculate v2 metrics
        if v2_results:
            success_count = sum(1 for r in v2_results if r.success)
            avg_confidence = sum(r.confidence for r in v2_results) / len(v2_results)
            avg_time = sum(r.execution_time_ms for r in v2_results) / len(v2_results)
            avg_evidence = sum(r.evidence_count for r in v2_results) / len(v2_results)

            comparison["v2_metrics"] = {
                "success_rate": success_count / len(v2_results),
                "avg_confidence": avg_confidence,
                "avg_execution_time_ms": avg_time,
                "avg_evidence_items": avg_evidence,
            }

        # Compare with v1.0 if provided
        if v1_results:
            v1_success_rate = None
            if v1_results:
                v1_success_count = sum(1 for r in v1_results if r.success)
                v1_success_rate = v1_success_count / len(v1_results)

            comparison["comparison"] = {
                "v1_success_rate": v1_success_rate,
                "v2_success_rate": comparison["v2_metrics"]["success_rate"]
                if comparison["v2_metrics"]
                else None,
                "improvement": None,
            }

            # Calculate improvement if both have success rates
            if v1_success_rate is not None and comparison["v2_metrics"]:
                v2_rate = comparison["v2_metrics"]["success_rate"]
                if v1_success_rate > 0:
                    improvement_pct = ((v2_rate - v1_success_rate) / v1_success_rate) * 100
                    comparison["comparison"]["improvement_pct"] = improvement_pct

        return comparison

    def export_results(
        self,
        results: List[BenchmarkResult],
        filepath: str,
    ):
        """Export benchmark results to JSON file."""
        try:
            export_path = Path(filepath)
            export_path.parent.mkdir(parents=True, exist_ok=True)

            export_data = {
                "exported_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "total_questions": len(results),
                "successful": sum(1 for r in results if r.success),
                "results": [r.__dict__ for r in results],
            }

            with open(export_path, "w", encoding="utf-8") as f:
                json.dump(export_data, f, indent=2, ensure_ascii=False)

            return str(export_path)

        except Exception as e:
            print(f"[Evaluation] Export failed: {e}")
            return None


# Global evaluation instance
_evaluation_instance: Optional[EvaluationFramework] = None


def get_evaluation_framework(agent) -> EvaluationFramework:
    """Get the evaluation framework instance."""
    global _evaluation_instance
    _evaluation_instance = EvaluationFramework(agent)
    return _evaluation_instance