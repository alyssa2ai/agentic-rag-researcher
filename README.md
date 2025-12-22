# Research RAG Agent

An AI-powered research assistant that leverages LangChain and LLMs to gather, process, and save research information from multiple sources.

## Features

- **Web Search**: Search the web using DuckDuckGo for current information
- **Wikipedia Lookup**: Access Wikipedia for comprehensive topic information
- **Data Persistence**: Save research results to text files with timestamps
- **LLM-Powered**: Uses Groq's Llama 3 model for intelligent research assistance
- **Agent-Based Architecture**: LangChain agent framework for tool orchestration

## Tech Stack

- **LangChain**: Agent framework and tools integration
- **Groq API**: LLM inference (Llama 3-8B model)
- **DuckDuckGo Search**: Web search functionality
- **Wikipedia API**: Wikipedia content retrieval
- **Python 3.x**: Core language

## Installation

1. Clone the repository:

```bash
git clone https://github.com/Alyssa-286/research-rag-agent.git
cd research-rag-agent
```

2. Create and activate a virtual environment:

```bash
python -m venv venv
# On Windows:
.\venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate
```

3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Set up environment variables:
   Create a `.env` file in the root directory and add your API keys:

```
GROQ_API_KEY=your_groq_api_key
```

## Usage

Run the agent:

```bash
python main.py
```

Follow the prompt to enter your research query. The agent will:

1. Process your query
2. Search for relevant information from multiple sources
3. Format and save the results

Results are saved to `research_output.txt` with timestamps.

## Project Structure

- `main.py` - Main entry point for the agent
- `tools.py` - Tool definitions (search, Wikipedia, save)
- `requirements.txt` - Python dependencies
- `research_output.txt` - Generated research results

## Available Tools

- **search**: DuckDuckGo web search
- **wikipedia**: Wikipedia lookup
- **save_text_to_file**: Save structured research data

## Future Enhancements

See `STATUS.md` for planned features and improvements.

## License

MIT
