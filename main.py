"""
Agentic RAG Researcher v2.0 - Main Entry Point

A cognitive research agent with memory integration, verification, and provenance tracking.

Author: Alyssa
License: MIT
"""

import sys
import os

# Enable UTF-8 output for Windows PowerShell
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

from dotenv import load_dotenv
import warnings
warnings.filterwarnings("ignore", category=DeprecationWarning)

# Load environment variables from .env file
load_dotenv()

from research_agent import get_research_agent
from config import config
from state import ResearchState


def main():
    """Main function to run the research agent."""
    print("🔬 Agentic RAG Researcher v2.0")
    print("=" * 50)

    # Show configuration
    print(f"Model: {config.model.provider}/{config.model.model_name}")
    print(f"Max Iterations: {config.research.max_iterations}")
    print(f"Confidence Threshold: {config.research.confidence_threshold}")
    print(f"Tracing: {'Enabled' if config.observability.tracing_enabled else 'Disabled'}")
    print()

    # Get research query from user
    query = input("What can I help you research? ").strip()

    if not query:
        print("Error: Please provide a research query.")
        return

    # Initialize agent
    print("\nInitializing research agent...")
    agent = get_research_agent()

    print(f"\nStarting research: {query}")
    print("-" * 50)

    # Run research
    result = agent.run(query)

    # Display results
    print("\n" + "=" * 50)
    print("FINAL RESULT")
    print("=" * 50)

    if result["success"]:
        print(f"\n{result['answer']}")

        print("\n" + "-" * 50)
        print("RESEARCH METADATA")
        print("-" * 50)
        print(f"Research Status: {result.get('status', 'unknown').upper()}")
        print(f"Research ID: {result['research_id']}")
        print(f"Confidence: {result['confidence']:.2f}")
        print(f"Iterations: {result['iterations']}")
        print(f"Total Time: {result['metrics']['total_time_ms']:.0f}ms")
        print(f"Evidence Items: {result['evidence']['count']}")
        print(f"Verified Evidence: {result['evidence']['verified_count']}")
        print(f"Sources: {result['sources']['count']}")
        print(f"Memory Hits: {result['metrics']['memory_hits']}")
        print(f"Tool Calls: {result['metrics']['tool_calls']}")
        print(f"Verification: {result['metrics']['verification_status']}")

        if result['citations']:
            print("\nCITATIONS:")
            for citation in result['citations']:
                print(f"  - {citation}")

        if result['limitations']:
            print("\nLIMITATIONS:")
            for limitation in result['limitations']:
                print(f"  - {limitation}")

        if result['trace_location']:
            print(f"\nTrace exported to: {result['trace_location']}")

    else:
        # Insufficient evidence - report truthfully
        if 'error' in result:
            print(f"\nResearch failed: {result['error']}")
            print(f"Error type: {result['error_type']}")
            print(f"Iterations completed: {result['iterations_completed']}")
        else:
            print(f"\nResearch did not collect sufficient evidence.")
            print(f"Status: {result.get('status', 'insufficient_evidence')}")
            print(f"Evidence collected: {result.get('evidence', {}).get('count', 0)} items")
            if result.get('answer'):
                print(f"\n{result['answer']}")


def run_batch(queries: list[str]) -> list[dict]:
    """Run multiple queries in batch mode."""
    agent = get_research_agent()
    results = []

    for i, query in enumerate(queries):
        print(f"\n[{i+1}/{len(queries)}] {query}")
        result = agent.run(query)
        results.append(result)

    return results


if __name__ == "__main__":
    main()