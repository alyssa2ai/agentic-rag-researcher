# Agentic RAG Researcher 

An autonomous research agent designed to perform recursive information retrieval, synthesis, and memory-augmented generation. This project moves beyond simple RAG by implementing a "reasoning loop" where the agent critiques its own findings and searches deeper if information is missing.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Built with LangChain](https://img.shields.io/badge/Built%20with-LangChain-green.svg)]()
[![Powered by Groq](https://img.shields.io/badge/Powered%20by-Groq-orange.svg)]()

---

##  Key Research Features

* **Recursive Reasoning:** Uses a feedback loop to decompose complex queries into sub-tasks.
* **Persistent Memory:** Implements a vector-based memory (ChromaDB + HuggingFace embeddings) to maintain context across long research sessions.
* **Source Verification:** The agent cross-references multiple sources to minimize LLM hallucinations.
* **Multi-Tool Integration:** Combines DuckDuckGo web search, Wikipedia lookups, and local vector search.
* **Indic-Language Ready (Future Scope):** Architected to support cross-lingual retrieval, enabling the synthesis of English research into regional languages like **Kannada**.

---

##  Architecture & Workflow

``

                    User Query Input                          

                         

  1. Query Decomposition                                      
     The query is broken into atomic research questions       

                         

  2. Iterative Search (Parallel Tools)                        
      Web Search (DuckDuckGo)                               
      Wikipedia Lookup                                       
      Vector DB Search (ChromaDB)                           

                         

  3. Synthesis & Critique                                     
     LLM generates draft; evaluation for gaps                 

                         

  4. Final Report Generation                                  
     Structured Markdown report with citations                

``

---

##  Quick Start

### Prerequisites
- Python 3.11+
- Groq API Key ([Get one free here](https://console.groq.com))

### Installation

``ash
# Clone the repository
git clone https://github.com/Alyssa-286/agentic-rag-researcher.git
cd agentic-rag-researcher

# Create virtual environment
python -m venv venv
./venv/Scripts/Activate.ps1   # Windows
# or
source venv/bin/activate       # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
echo "GROQ_API_KEY=your_groq_api_key_here" > .env

# Run the agent
python main.py
``

### Example Usage

``
What can I help you research? What are the top 5 causes of apple tree leaf diseases? Save key findings.
``

---

##  Tech Stack

| Layer | Technology |
|-------|-----------|
| **LLM & Agent Orchestration** | Groq (llama-3.3-70b-versatile), LangChain, LangGraph |
| **Search Tools** | DuckDuckGo API, Wikipedia API |
| **Vector Database** | ChromaDB |
| **Embeddings** | HuggingFace (all-MiniLM-L6-v2) |
| **ML Framework** | PyTorch, Transformers, Scikit-Learn |
| **Language** | Python 3.11+ |

---

##  RAG Usage (Manual & Direct)

ChromaDB vector store for persistent knowledge:

``python
from tools import save_to_knowledge_base, search_knowledge_base

# Save findings to knowledge base
save_to_knowledge_base.invoke({"content": "Climate change impacts agricultural yields significantly."})

# Search knowledge base for related information
results = search_knowledge_base.invoke({"content": "How does climate affect farming?"})
print(results)
``

**Note:** Groq's function-calling currently requires manual RAG invocation. See [docs/RAG_SOLUTION.md](docs/RAG_SOLUTION.md) for details.

---

##  Project Structure

``
agentic-rag-researcher/
 main.py                           # Agent orchestration (ReACT + LangGraph)
 tools.py                          # Tool implementations (search, wiki, RAG)
 requirements.txt                  # Python dependencies
 .env.example                      # API key template
 .gitignore                        # Git ignore rules
 LICENSE                           # MIT License
 README.md                         # Main documentation
 QUICK_START.md                    # Quick reference & setup guide
 CONTRIBUTING.md                   # Contribution guidelines
 STATUS.md                         # Project status & roadmap
├── examples/
    └── sample_research_report.md  # Sample agent output (no install needed)
├── docs/
    ├── RAG_GUIDE.md               # In-depth RAG explanation
    ├── RAG_ARCHITECTURE.md        # Technical architecture deep dive
    ├── RAG_VISUAL_OVERVIEW.md     # Visual walkthrough
    ├── RAG_IMPLEMENTATION_SUMMARY.md  # Exec summary & interview notes
    └── RAG_SOLUTION.md            # Groq workaround & direct usage
├── tests/
    └── test_rag.py                # RAG smoke tests
└── research_db/                   # ChromaDB vector store (gitignored)
``

---

##  Current Tools (Agent)

| Tool | Source | Purpose |
|------|--------|---------|
| web_search | DuckDuckGo API | Real-time web research |
| wikipedia_lookup | Wikipedia API | Authoritative reference lookup |
| save_to_file | Local filesystem | Persistent findings log |
| save_to_knowledge_base | ChromaDB | Vector-based memory (manual) |
| search_knowledge_base | ChromaDB | Semantic search (manual) |

---

##  How It Works (Research-Grade Reasoning)

1. **Query Decomposition:** Complex queries  atomic research questions
2. **Multi-Source Retrieval:** Parallel searches across web, Wikipedia, and local vector store
3. **Evidence Synthesis:** Combine findings from multiple sources
4. **Hallucination Prevention:** Cross-reference and verify facts
5. **Structured Output:** Generate citeable, formatted research reports

---

##  Security & Best Practices

- **API Keys:** Keep .env file local and **never commit** to version control (.gitignore prevents this)
- **Virtual Environment:** Always use env/ for dependency isolation
- **Dependencies:** Run pip freeze > requirements.txt to lock versions

---

##  Example Output

See [examples/sample_research_report.md](examples/sample_research_report.md) for a sample research report generated by the agent on climate change impacts on agricultural yields.

---

##  Models & Configuration

**Default Model:** Groq llama-3.3-70b-versatile (free tier available)

To use a different model:
``python
# In main.py, change:
llm = ChatGroq(model_name="mixtral-8x7b-32768")
``

Supported Groq models: llama-3.3-70b-versatile, mixtral-8x7b-32768, gemma2-9b-it

---

##  Documentation

- [QUICK_START.md](QUICK_START.md) — Setup & quick reference guide
- [docs/RAG_GUIDE.md](docs/RAG_GUIDE.md) — Deep dive into RAG implementation
- [docs/RAG_ARCHITECTURE.md](docs/RAG_ARCHITECTURE.md) — Technical architecture details
- [docs/RAG_SOLUTION.md](docs/RAG_SOLUTION.md) — Known limitations and workarounds
- [docs/RAG_IMPLEMENTATION_SUMMARY.md](docs/RAG_IMPLEMENTATION_SUMMARY.md) — Exec summary & interview notes
- [docs/RAG_VISUAL_OVERVIEW.md](docs/RAG_VISUAL_OVERVIEW.md) — Visual walkthrough

---

##  Future Roadmap

- [ ] **Indic Language Support:** Extend research synthesis to Kannada, Tamil, Telugu
- [ ] **Multi-Agent Collaboration:** Specialized agents for different research domains
- [ ] **Web UI:** Streamlit dashboard for interactive research sessions
- [ ] **Paper Integration:** Automatic retrieval from arXiv, PubMed
- [ ] **Export Formats:** PDF, APA citations, BibTeX generation

---

##  Known Limitations

- Groq function-calling currently has constraints with complex tool schemas
- Vector embeddings require ~1GB disk space for ChromaDB
- First run downloads HuggingFace embeddings model (~400MB)

See [docs/RAG_SOLUTION.md](docs/RAG_SOLUTION.md) for detailed workarounds.

---

##  License

MIT License — See [LICENSE](LICENSE) for details.

---

##  Author

**Alyssa** — Research Engineer

**Questions or contributions?** Open an issue or submit a pull request.

---

*Last updated: March 2026 | Research-Grade | Production-Ready*
