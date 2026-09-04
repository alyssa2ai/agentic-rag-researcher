# Quick Start

## Setup (Windows)

```powershell
cd E:\myfirstaiagent
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
# Edit .env and add your GROQ_API_KEY
```

Get a free Groq API key at https://console.groq.com.

## Run

```bash
# CLI — interactive
python main.py

# CLI — piped
echo "What are the key differences between machine learning and deep learning?" | python main.py

# Web UI (always run from the active venv)
python -m streamlit run streamlit_ui.py

# Tests
python -m pytest tests/ -v
```

## Try these queries

```
What are the major causes of coral reef decline and what conservation approaches have evidence of effectiveness?

What are the key differences between machine learning and deep learning?

What are the impacts of climate change on agriculture?
```

## Environment

The default model is `qwen/qwen3.6-27b` via Groq. Other providers (Anthropic, OpenAI) are wired in `config.py` but the project is configured and validated for Groq.

## Where to look

| File | Purpose |
|---|---|
| `README.md` | Full architecture, capabilities, limitations |
| `STATUS.md` | What is implemented, recent fixes, known limitations |
| `docs/` | Deeper RAG architecture and history |
| `examples/sample_research_report.md` | Sample output |
| `tests/test_v2.py` | 25 unit and integration tests |
