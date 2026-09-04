# Agentic RAG Researcher v2.0

A stateful, evidence-aware research agent that plans a query, retrieves from semantic memory and the open web, verifies what it has found, and produces a grounded, cited answer with a complete execution trace.

## What this project is

A research assistant built around a cognitive loop:

```
Planning
  → Memory-aware retrieval
    → Evidence collection
      → Verification
        → Bounded re-research (if needed)
          → Synthesis with citations and provenance
            → Trace export
```

The agent is not a single LLM call. It is a small research workflow that breaks a query into sub-questions, decides what to retrieve, gates retrieval on memory relevance, and refuses to silently fabricate when evidence is missing.

## Why v2.0 exists

Version 1.0 of this project had the infrastructure for a RAG system (vector store, embeddings, semantic search, web tools, Wikipedia tool) but the live agent did not actually invoke those tools inside its workflow. The LLM fell back to web search and Wikipedia only, while vector memory sat disconnected and was used manually.

v2.0 is the architectural fix:

- The agent now checks semantic memory before external retrieval, with a relevance threshold.
- Retrieved memory and external search feed a shared evidence model.
- Evidence is verified and either accepted as sufficient or the loop re-runs bounded iterations.
- Every step is recorded in a structured trace.
- The result reports a truthful status (`success` / `degraded` / `partial` / `insufficient_evidence`) rather than always `success=True`.

## Architecture

```
                       User Query
                           │
                           ▼
                   ┌───────────────┐
                   │   Planner     │  decomposes query, generates sub-questions
                   └───────┬───────┘
                           ▼
                   ┌───────────────┐
                   │   Executor    │  memory search (with threshold)
                   │               │  + web search (ddgs, 15s timeout)
                   │               │  + Wikipedia REST (15s timeout)
                   │               │  → evidence collection
                   └───────┬───────┘
                           ▼
                   ┌───────────────┐
                   │   Verifier    │  quality, contradiction, gap detection
                   │               │  → recommendation: synthesize | research_more
                   └───────┬───────┘
                           │
              ┌────────────┴─────────────┐
              ▼                          ▼
       recommendation=           recommendation=
       synthesize                research_more (bounded by max_iterations)
              │                          │
              ▼                          └────────► back to Executor
       ┌───────────────┐
       │  Synthesizer  │  grounded answer + citations + provenance
       └───────┬───────┘
               ▼
        Final Result + JSON trace
```

## Core capabilities

| Capability | What it does |
|---|---|
| Planning | Splits a multi-part query into focused sub-questions. Heuristic decomposition is reliable; LLM decomposition is also wired but rate-limited on free-tier Groq. |
| Semantic memory | ChromaDB + `all-MiniLM-L6-v2`. Accepts hits above a similarity threshold, rejects the rest, and records rejections in the trace. |
| External retrieval | Web (DuckDuckGo via the `ddgs` package) and Wikipedia (direct REST API), both wrapped in 15s timeouts. |
| Evidence model | Each piece of evidence carries source, content, relevance, confidence, and a sub-question link. |
| Verification | Heuristic contradiction detection, gap identification, and confidence scoring. |
| Bounded iteration | `max_iterations` is enforced; the agent cannot loop forever. |
| Provenance | Every evidence item is tied to a `Source` with type, URL, title, and timestamp. |
| Observability | Every step is a `TraceEvent`. Traces are exported to `research_traces/` as JSON. |
| Truthful reporting | `success` is only `True` when evidence was actually collected. |

## Module overview

| File | Purpose |
|---|---|
| `state.py` | Typed dataclasses: `ResearchState`, `Evidence`, `Source`, `SubQuestion`, `ResearchPlan`, `VerificationResult`, `TraceEvent`. |
| `config.py` | Declarative `Config` loaded from environment. All tunables live here. |
| `planner.py` | Decomposes a query into sub-questions; uses heuristic splitting (LLM path is also present). |
| `executor.py` | Runs memory search and external retrieval, collects evidence, saves findings to memory. |
| `verifier.py` | Scores evidence, detects contradictions, identifies gaps, returns a `VerificationResult` with a `synthesize` / `research_more` recommendation. |
| `synthesis.py` | Builds a final answer from verified evidence with citations and limitations. |
| `memory.py` | ChromaDB + HuggingFace path with a TF-IDF fallback for environments without sentence-transformers. |
| `tools.py` | Web search, Wikipedia lookup, knowledge-base save/load, research report save. |
| `provenance.py` | Source authority assessment, content hashing, citation formatting. |
| `tracing.py` | Trace export and event summary. |
| `research_agent.py` | The orchestrator that wires planner → executor → verifier → synthesizer. |
| `main.py` | CLI entry point. |
| `streamlit_ui.py` | Web UI. |
| `evaluation.py` | Benchmark scaffolding (`BenchmarkSuite`, comparison runner). Not a published benchmark. |

## Example workflow

**Query:**
> What are the major causes of coral reef decline and what conservation approaches have evidence of effectiveness?

**What the agent does:**

1. **Plan** — splits the query into causes and conservation.
2. **For each sub-question** —
   - Search semantic memory (with a similarity threshold).
   - If memory is insufficient, call web search and Wikipedia.
   - Save useful findings back to memory.
3. **Verify** — assess evidence count, source diversity, contradictions, and confidence.
4. **Loop or synthesize** — bounded by `max_iterations`.
5. **Export trace** — JSON file under `research_traces/`.

**Example result shape:**

```json
{
  "status": "degraded",
  "success": true,
  "evidence": { "count": 10, "verified_count": 6 },
  "sources": { "count": 10, "by_type": { "wikipedia": 6, "web": 4 } },
  "iterations": 1,
  "metrics": {
    "tool_calls": 7,
    "memory_hits": 6,
    "verification_status": "verified",
    "total_time_ms": 28000
  }
}
```

`status` is one of:

- `success` — sufficient verified evidence.
- `degraded` — process completed but confidence/quality is lower than ideal.
- `partial` — some evidence collected but verification flagged issues.
- `insufficient_evidence` — no usable evidence; `success` is `False`.

A second example you can run:

> What are the key differences between machine learning and deep learning?

## Evidence and provenance

Every evidence item carries:

- A `Source` (web / wikipedia / memory) with URL, title, retrieved-at timestamp.
- A relevance score (memory hit similarity, or 0.8–0.85 for external search).
- A confidence score (used by the verifier and synthesizer).
- A sub-question link, so you can trace an answer back to where it came from.

The synthesizer formats citations from these sources. The CLI prints a `LIMITATIONS` section whenever the verifier flags gaps.

## Reliability

The agent is built to fail honestly, not to appear successful when it is not.

- **Relevance gating** — memory hits below `config.memory.similarity_threshold` are rejected and recorded as `memory_rejected` events.
- **Bounded research** — the executor loops at most `config.research.max_iterations` times.
- **Timeouts** — both web search and Wikipedia are wrapped in `ThreadPoolExecutor` timeouts (default 15s). The CLI never hangs.
- **Graceful degradation** — if the embedding model is not available, `memory.py` falls back to a TF-IDF implementation. If external search returns errors, the agent still uses whatever it has.
- **Truthful status** — `success` reflects evidence quality, not whether the process completed.

## Observability

Every run produces a trace:

- One `research_started` event.
- `planning_completed`.
- For each sub-question: `subquestion_started`, `memory_search`, `web_search`, `wikipedia_search`, `subquestion_completed`.
- For each rejected memory: `memory_rejected`.
- `verification_completed`.
- `synthesis_completed`.
- `research_completed`.

Traces are exported as JSON to `./research_traces/trace_<research_id>_<timestamp>.json`. They include duration, status, iteration number, and per-event metadata.

## Evaluation

`evaluation.py` provides `BenchmarkSuite` and a comparative runner. It is scaffolding for running repeated experiments — not a published benchmark. Use it to test changes against your own query sets; do not treat its results as general benchmarks of the system.

## Installation (Windows)

```powershell
cd E:\myfirstaiagent
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Environment

Create a `.env` file in the project root (do not commit it):

```
GROQ_API_KEY=your_groq_api_key_here
```

Get a free key at https://console.groq.com. The default model is `qwen/qwen3.6-27b`. The `.env.example` file is a safe template.

## Usage

### CLI

```bash
python main.py
```

You will be prompted for a query. The agent runs the full research loop, prints the final answer, and writes a JSON trace under `research_traces/`.

### Streamlit

Always invoke Streamlit from the active virtual environment:

```bash
python -m streamlit run streamlit_ui.py
```

Open the URL it prints (typically `http://localhost:8501`). The UI shows the query, the final answer, evidence, sources, the status (`success` / `degraded` / `partial` / `insufficient_evidence`), and a trace timeline.

### Tests

```bash
python -m pytest tests/ -v
```

The suite covers state models, configuration, provenance, tracing, planner fallbacks, synthesizer, verifier, the executor, and an end-to-end integration test.

## Project structure

```
agentic-rag-researcher/
├── state.py               # Typed state and evidence models
├── config.py              # Declarative configuration
├── memory.py              # ChromaDB + HuggingFace memory (with TF-IDF fallback)
├── planner.py             # Query decomposition
├── executor.py            # Memory search + external retrieval + evidence collection
├── verifier.py            # Evidence verification and confidence scoring
├── synthesis.py           # Final answer construction
├── provenance.py          # Source tracking and citations
├── tracing.py             # Trace event export
├── tools.py               # Web, Wikipedia, knowledge-base, report tools
├── research_agent.py      # Orchestrator
├── main.py                # CLI entry point
├── streamlit_ui.py        # Web UI
├── evaluation.py          # Benchmark scaffolding
├── requirements.txt
├── README.md
├── STATUS.md
├── QUICK_START.md
├── CONTRIBUTING.md
├── LICENSE
├── .env.example
├── tests/
│   └── test_v2.py
├── docs/
│   ├── RAG_ARCHITECTURE.md
│   ├── RAG_GUIDE.md
│   ├── RAG_IMPLEMENTATION_SUMMARY.md
│   ├── RAG_SOLUTION.md
│   └── RAG_VISUAL_OVERVIEW.md
└── examples/
    └── sample_research_report.md
```

`research_db/`, `research_traces/`, `__pycache__/`, `.pytest_cache/`, and `.env` are excluded by `.gitignore` and never committed.

## Known limitations

- **Groq free-tier rate limits** constrain LLM-based planning. The planner falls back to a heuristic decomposition that splits on `and` and otherwise treats the query as a single sub-question. This is reliable but less expressive than the LLM path.
- **Qwen is a thinking model.** On Groq, the LLM clients set `reasoning_format="hidden"` so the chain-of-thought stays in reasoning tokens and only the final answer is returned. If you switch to a non-thinking model, the parameter is still accepted as `None`.
- **Confidence is heuristic**, not a calibrated probability. It is useful for ranking, not as an absolute correctness signal.
- **Contradiction detection is keyword/heuristic**, not semantic. It catches obvious negation patterns and miss-aligned indicator sets, but not subtle conflicts.
- **Memory has no automatic pruning.** Old findings accumulate. Delete `research_db/` if you want a clean slate.
- **Single-agent.** No multi-agent collaboration or debate.

## Future work

- Swap the heuristic planner for a rate-limit-aware LLM planner.
- Replace keyword contradiction detection with embedding-based comparison.
- Add a memory-pruning pass that down-weights low-relevance, stale entries.
- Add a tiny evaluation harness for regressions: run a fixed query set on each commit.
- Add structured tool-calling (function-calling) so the LLM can drive retrieval explicitly, instead of the orchestrator pre-allocating web + Wikipedia per sub-question.

## License

MIT. See `LICENSE`.
