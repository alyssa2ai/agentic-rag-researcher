"""
Streamlit UI for Agentic RAG Researcher v2.0

A simple, functional UI for demonstrating the research agent.
"""

import streamlit as st
import json
import time
from datetime import datetime

from research_agent import get_research_agent
from config import config
from memory import get_memory


def init_session_state():
    """Initialize session state variables."""
    if 'agent' not in st.session_state:
        st.session_state.agent = get_research_agent()
    if 'result' not in st.session_state:
        st.session_state.result = None
    if 'memory_stats' not in st.session_state:
        st.session_state.memory_stats = None


def main():
    """Main Streamlit app."""
    st.set_page_config(
        page_title="Agentic RAG Researcher v2.0",
        page_icon="🔬",
        layout="wide"
    )

    init_session_state()

    # Title
    st.title("🔬 Agentic RAG Researcher v2.0")
    st.markdown("**A cognitive research agent with memory, verification, and provenance**")

    # Sidebar
    with st.sidebar:
        st.header("⚙️ Configuration")

        st.subheader("Research Settings")
        max_iterations = st.slider(
            "Max Iterations",
            min_value=1,
            max_value=5,
            value=config.research.max_iterations,
            help="Maximum research iterations to perform"
        )

        confidence_threshold = st.slider(
            "Confidence Threshold",
            min_value=0.0,
            max_value=1.0,
            value=config.research.confidence_threshold,
            step=0.05,
            help="Minimum confidence to consider verification complete"
        )

        enable_memory = st.checkbox(
            "Enable Memory",
            value=config.research.enable_memory,
            help="Use persistent vector memory for past research"
        )

        enable_verification = st.checkbox(
            "Enable Verification",
            value=config.research.enable_verification,
            help="Verify evidence quality before synthesis"
        )

        st.divider()

        st.subheader("System Info")
        st.text(f"Model: {config.model.model_name}")
        st.text(f"Embedding: {config.memory.embedding_model}")
        st.text(f"Memory: {config.memory.persist_directory}")

        st.divider()

        st.subheader("Memory Statistics")
        if st.button("Refresh Memory Stats"):
            with st.spinner("Loading memory statistics..."):
                memory = get_memory()
                if memory.initialize():
                    st.session_state.memory_stats = memory.get_stats()
                else:
                    st.session_state.memory_stats = {"error": "Failed to initialize"}

        if st.session_state.memory_stats:
            st.json(st.session_state.memory_stats)

    # Main content area
    tab_research, tab_demo, tab_about = st.tabs(["🔍 Research", "🎯 Demo", "ℹ️ About"])

    with tab_research:
        st.header("Start a Research Session")

        # Query input
        query = st.text_area(
            "Enter your research query:",
            placeholder="e.g., What are the impacts of climate change on agriculture?",
            height=100
        )

        col1, col2 = st.columns([1, 5])
        with col1:
            run_button = st.button("🚀 Start Research", type="primary", use_container_width=True)

        # Run research
        if run_button and query:
            st.session_state.result = None
            with st.spinner("Researching... This may take 30-60 seconds."):
                start_time = time.time()
                try:
                    result = st.session_state.agent.run(query)
                    elapsed = time.time() - start_time
                    result['elapsed_seconds'] = elapsed
                    st.session_state.result = result
                except Exception as e:
                    st.error(f"Research failed: {e}")
                    st.session_state.result = {"success": False, "error": str(e)}

        # Display results
        if st.session_state.result:
            result = st.session_state.result

            if result.get("success"):
                display_results(result)
            else:
                st.error(f"Research failed: {result.get('error', 'Unknown error')}")

    with tab_demo:
        st.header("Demo Queries")
        st.markdown("Click any example to run it.")

        demo_queries = [
            "What are the main causes of climate change and their impacts on agriculture?",
            "How do vaccines work and what are their main types?",
            "What are the key differences between machine learning and deep learning?",
            "What are the major renewable energy sources and their advantages?",
        ]

        cols = st.columns(2)
        for i, query in enumerate(demo_queries):
            with cols[i % 2]:
                if st.button(f"📌 {query[:50]}...", key=f"demo_{i}", use_container_width=True):
                    st.session_state.result = None
                    with st.spinner("Running demo query..."):
                        result = st.session_state.agent.run(query)
                        st.session_state.result = result
                        st.rerun()

    with tab_about:
        st.header("About Agentic RAG Researcher v2.0")
        st.markdown("""
        This is a research agent that combines:

        - **Planning**: Decomposes complex queries into sub-questions
        - **Memory**: Persistent vector storage using ChromaDB
        - **Execution**: Multi-source research (web, Wikipedia, memory)
        - **Verification**: Evidence quality assessment
        - **Synthesis**: Grounded answer generation
        - **Provenance**: Source tracking and citation
        - **Observability**: Trace export for analysis

        ### Architecture

        ```
        User Query → Planner → Executor → Verifier → (Re-plan or Synthesize) → Answer
                          ↑         ↑          ↑
                          └── Memory Search ─────┘
        ```

        ### Confidence Score

        The confidence score is a **heuristic** based on:
        - Number of evidence items
        - Source diversity
        - Average evidence confidence
        - Penalty for contradictions and gaps

        It is **not** a calibrated probability.

        ### Limitations

        - Single-agent design (no multi-agent collaboration)
        - Limited contradiction detection (heuristic-based)
        - Memory grows monotonically (no automatic pruning)
        - Embedding model fixed (all-MiniLM-L6-v2)
        """)


def display_results(result):
    """Display research results in a structured way."""
    # Top-level metrics
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        confidence = result.get('confidence', 0)
        confidence_color = "🟢" if confidence >= 0.7 else "🟡" if confidence >= 0.4 else "🔴"
        st.metric(
            "Confidence",
            f"{confidence:.2f}",
            help="Heuristic confidence score (0-1)"
        )

    with col2:
        st.metric("Iterations", result.get('iterations', 0))

    with col3:
        st.metric("Evidence Items", result.get('evidence', {}).get('count', 0))

    with col4:
        st.metric("Sources", result.get('sources', {}).get('count', 0))

    st.divider()

    # Main answer
    st.subheader("📄 Research Answer")
    st.markdown(result.get('answer', 'No answer generated.'))

    st.divider()

    # Tabs for detailed information
    tab_answer, tab_evidence, tab_sources, tab_trace, tab_metadata = st.tabs([
        "📋 Answer",
        "🔍 Evidence",
        "📚 Sources",
        "🔎 Trace",
        "📊 Metadata"
    ])

    with tab_answer:
        st.markdown("### Full Answer")
        st.text_area(
            "Answer text",
            value=result.get('answer', ''),
            height=400,
            disabled=True
        )

    with tab_evidence:
        st.markdown("### Evidence Summary")

        evidence = result.get('evidence', {})
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Total Evidence", evidence.get('count', 0))
            st.metric("Verified", evidence.get('verified_count', 0))

        with col2:
            st.markdown("**By Source Type**")
            for source_type, count in evidence.get('by_source', {}).items():
                st.text(f"  • {source_type}: {count}")

        # Limitations
        if result.get('limitations'):
            st.markdown("### ⚠️ Limitations")
            for limitation in result['limitations']:
                st.warning(limitation)

    with tab_sources:
        st.markdown("### Citations")
        citations = result.get('citations', [])
        if citations:
            for citation in citations:
                st.text(f"📌 {citation}")
        else:
            st.info("No citations generated.")

        st.markdown("### Source Distribution")
        sources = result.get('sources', {})
        for source_type, count in sources.get('by_type', {}).items():
            st.text(f"  • {source_type}: {count}")

    with tab_trace:
        st.markdown("### Research Trace")

        # Try to load the trace file
        if result.get('trace_location'):
            try:
                with open(result['trace_location'], 'r') as f:
                    trace_data = json.load(f)

                # Display trace summary
                summary = trace_data.get('summary', {})
                col1, col2, col3 = st.columns(3)

                with col1:
                    st.metric("Total Events", summary.get('total_events', 0))
                with col2:
                    st.metric("Components", len(summary.get('by_component', {})))
                with col3:
                    st.metric("Status Types", len(summary.get('by_status', {})))

                # Display events
                st.markdown("#### Recent Events")
                events = trace_data.get('events', [])
                for event in events[-10:]:  # Last 10 events
                    status_emoji = {
                        'started': '🟡',
                        'completed': '🟢',
                        'failed': '🔴'
                    }.get(event.get('status', ''), '⚪')

                    st.text(
                        f"{status_emoji} [{event.get('timestamp', '')[:19]}] "
                        f"{event.get('component', '')}: {event.get('event_type', '')}"
                    )
            except Exception as e:
                st.error(f"Could not load trace: {e}")
        else:
            st.info("Tracing not enabled or trace not exported.")

    with tab_metadata:
        st.markdown("### Research Metadata")

        metadata = {
            "Research ID": result.get('research_id', 'N/A'),
            "Query": result.get('query', 'N/A'),
            "Status": "Success" if result.get('success') else "Failed",
            "Confidence": result.get('confidence', 0),
            "Iterations": result.get('iterations', 0),
            "Total Time (ms)": result.get('metrics', {}).get('total_time_ms', 0),
            "Memory Hits": result.get('metrics', {}).get('memory_hits', 0),
            "Tool Calls": result.get('metrics', {}).get('tool_calls', 0),
            "Verification Status": result.get('metrics', {}).get('verification_status', 'N/A'),
        }

        for key, value in metadata.items():
            st.text(f"**{key}**: {value}")

        st.divider()

        st.markdown("### Full Result (JSON)")
        st.json(result)


if __name__ == "__main__":
    main()