# Research Agent (Portfolio-Ready)

Multi-tool research assistant built with LangChain + LangGraph + Groq. It searches the web, consults Wikipedia, and saves results. A full RAG stack (ChromaDB + HuggingFace embeddings) is included and documented; Groq function-calling has a known limitation, so the agent ships with RAG tools disabled by default. RAG still works via direct calls or with LLMs that support richer function-calling.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)

## Highlights (Recruiter-Friendly)

- ReACT agent orchestration (LangGraph) with Groq LLMs
- Tools: DuckDuckGo search, Wikipedia lookup, timestamped file save
- RAG stack ready: ChromaDB + all-MiniLM-L6-v2 embeddings (manual/direct use)
- Lazy embedding init (first-use download), persistent vector store
- Comprehensive docs: quickstart, visual overview, architecture, interview talking points

## Quick Start

```bash
git clone https://github.com/Alyssa-286/Research-agent.git
cd Research-agent
python -m venv venv
./venv/Scripts/Activate.ps1   # Windows
pip install -r requirements.txt

echo "GROQ_API_KEY=your_key" > .env
python main.py
```

Example prompt:

```
What can I help you research? What are the top 5 causes of apple tree leaf diseases? Save key findings.
```

## RAG Usage (Manual / Direct)

Groq’s current tool-calling format struggles with the RAG tools. They are kept out of the agent’s tool list by default. Use them directly:

```python
from tools import save_to_knowledge_base, search_knowledge_base

save_to_knowledge_base.invoke({"content": "AI is the science of making machines intelligent."})
results = search_knowledge_base.invoke({"content": "What is artificial intelligence?"})
print(results)
```

If you switch to an LLM with robust function-calling, add the RAG tools back to the `tools` list in main.py:

```python
from tools import search_tool, wiki_tool, save_tool, save_to_knowledge_base, search_knowledge_base
tools = [search_tool, wiki_tool, save_tool, save_to_knowledge_base, search_knowledge_base]
```

## Project Structure

```
main.py                     # Agent orchestration (Groq + LangGraph)
tools.py                    # Tools (web, wiki, file, RAG helpers)
requirements.txt            # Dependencies (LangChain, Chroma, embeddings, torch)
research_output.txt         # Saved findings (auto-created)
research_db/                # ChromaDB vector store (gitignored)
RAG_QUICKSTART.md           # User guide
RAG_GUIDE.md                # In-depth RAG explanation
RAG_ARCHITECTURE.md         # Technical deep dive
RAG_IMPLEMENTATION_SUMMARY.md  # Exec summary & interview notes
RAG_VISUAL_OVERVIEW.md      # Visual walkthrough
RAG_DOCUMENTATION_INDEX.md  # Doc navigator
RAG_STATUS.md               # Groq tool-calling limitation notes
RAG_SOLUTION.md             # Workaround summary (manual RAG usage)
RAG_COMPLETION_REPORT.txt   # Completed work and talking points
STATUS.md                   # Backlog / roadmap
test_rag.py                 # Quick local RAG smoke test
```

## Current Tools (Agent)

- `web_search` — DuckDuckGo
- `wikipedia_lookup` — Wikipedia
- `save_to_file` — Append structured findings to research_output.txt

## Models

- Default: Groq `llama-3.3-70b-versatile`
- To change: edit `ChatGroq(model_name="...")` in main.py

## Known Limitation (Transparent Note)

- Groq function-calling currently rejects the RAG tools. Core agent runs fine; RAG works via direct calls or with other LLMs that support function-calling more flexibly. See [RAG_STATUS.md](RAG_STATUS.md) and [RAG_SOLUTION.md](RAG_SOLUTION.md) for details and workarounds.

## Security

- Keep `.env` local (ignored by git). Do not commit API keys.

## License

MIT
