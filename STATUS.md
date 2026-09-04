# Project Status

> **Last Updated:** September 4, 2026 | **Version:** 2.0.0 | **Health:** Stable — end-to-end validated

---

## Implemented and Working

### Core Agent
- [x] Orchestrator (`research_agent.py`) — planner → executor → verifier → synthesizer loop
- [x] Bounded iteration — `max_iterations` is enforced in the loop
- [x] Structured `ResearchState` with typed dataclasses
- [x] Truthful result status (`success` / `degraded` / `partial` / `insufficient_evidence`)
- [x] Graceful error handling with partial-result reporting

### Planning
- [x] Query decomposition into sub-questions (heuristic split; LLM path present but rate-limited)
- [x] Complexity classification (simple / moderate / complex)
- [x] Dependency tracking between sub-questions

### Retrieval
- [x] Semantic memory with ChromaDB + `all-MiniLM-L6-v2` (with TF-IDF fallback)
- [x] Relevance gating — memory hits below threshold are rejected and logged
- [x] Web search via DuckDuckGo (`ddgs` package, direct httpx-compatible)
- [x] Wikipedia via direct REST API (more reliable than the `wikipedia` library)
- [x] Both retrievers wrapped in 15-second timeouts

### Evidence and Verification
- [x] Shared `Evidence` model for memory, web, and Wikipedia hits
- [x] Heuristic contradiction detection (keyword-based)
- [x] Gap identification and evidence quality scoring
- [x] Confidence scoring (heuristic, not calibrated)

### Provenance and Tracing
- [x] Source authority assessment
- [x] Citation generation
- [x] Structured `TraceEvent` for every step
- [x] JSON trace export to `research_traces/`

### Memory
- [x] Persistent ChromaDB vector store
- [x] `similarity_search_with_score` (not bare `similarity_search`) so distance is real
- [x] Lazy initialization — embeddings load on first use
- [x] TF-IDF fallback when sentence-transformers is unavailable

### UI
- [x] CLI with status reporting (`main.py`)
- [x] Streamlit web interface (`streamlit_ui.py`)
- [x] Benchmark scaffolding (`evaluation.py`)

### Testing
- [x] 25/25 tests passing (`tests/test_v2.py`)

### Documentation
- [x] README, STATUS, QUICK_START, CONTRIBUTING
- [x] Inline docstrings and type hints throughout

---

## Architecture

```
User Query
    ↓
Planner (decompose into sub-questions)
    ↓
┌──────────────────────────────────────────┐
│  For each sub-question:                     │
│    1. Memory search (ChromaDB, thresholded)│
│    2. If insufficient → Web + Wikipedia    │
│    3. Collect evidence                    │
│    4. Save findings to memory             │
└──────────────────────────────────────────┘
    ↓
Verifier (quality, contradiction, gaps)
    ↓
Bounded loop or → Synthesizer
    ↓
Final answer + Provenance + Trace export
```

---

## Recent Fixes (September 4, 2026)

| Bug | Fix |
|-----|-----|
| `duckduckgo-search` 3.x calls `httpx.Client(proxies=…)` which was removed in httpx 0.28 | Replaced with `ddgs>=8.0` package |
| Wikipedia lookup failed with JSONDecodeError | Replaced `wikipedia` library with direct REST API calls |
| `success=True` even when zero evidence collected | Added `status` field with truthful values |
| Planner sent wrong prompt to LLM (`split("\n\n")[0]` took the first sentence) | Rewrote to send full prompt as single HumanMessage |
| Qwen thinking-model output consumed all `max_tokens`, leaving empty `response.content` | Set `reasoning_format="hidden"` on all LLM clients; adjusted `max_tokens` accordingly |
| Planner JSON template had bare `{` which broke Python's `.format()` call | Escaped as `{{}}` |

---

## Running

```bash
# Set up
pip install -r requirements.txt
echo "GROQ_API_KEY=your_key" > .env

# CLI
python main.py

# Web UI
python -m streamlit run streamlit_ui.py

# Tests
python -m pytest tests/ -v
```

---

## Known Limitations

| Limitation | Current workaround |
|---|---|
| Groq free-tier limits LLM planning to ~1000 output tokens/min | Heuristic planner is the default; LLM path is present but disabled |
| Qwen produces extensive thinking content | `reasoning_format="hidden"` suppresses it; `max_tokens=900` leaves room for content |
| Confidence score is heuristic | Useful for ranking, not as calibrated probability |
| Contradiction detection is keyword-based | Flags obvious negation patterns; not semantic similarity |
| Memory grows monotonically | Manual cleanup (`memory.reset()` or delete `research_db/`) |

---

## Not Implemented (Future Work)

- Semantic (embedding-based) contradiction detection
- Automatic memory pruning or TTL-based eviction
- Rate-limit-aware LLM planning (with caching or a non-rate-limited model)
- Structured tool-calling for explicit LLM-driven retrieval
- Formal regression harness with a fixed query set
- Multi-agent collaboration
