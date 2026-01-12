# AI Research Agent 🤖

A sophisticated multi-tool AI research assistant that leverages LangChain, LangGraph, and Groq's language models to conduct intelligent research by searching the web and Wikipedia, then synthesizing findings into well-formatted responses.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

## 🌟 Features

- **Intelligent Research**: Uses AI to understand research queries and find relevant information
- **Multi-Source Integration**: Combines web searches (DuckDuckGo) and Wikipedia lookups
- **Tool-Calling Agent**: Leverages ReACT (Reasoning + Acting) pattern for effective tool usage
- **LLM-Powered**: Integrated with Groq's high-performance language models
- **File Output**: Automatically saves research findings with timestamps
- **Conversation History**: Maintains context throughout research sessions

## 📋 Requirements

- Python 3.11 or higher
- Groq API Key (free at [console.groq.com](https://console.groq.com))

## 🚀 Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/Alyssa-286/Research-agent.git
cd Research-agent
```

### 2. Create Virtual Environment

```bash
python -m venv venv

# On Windows
.\venv\Scripts\Activate.ps1

# On macOS/Linux
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key_here
```

Get your free Groq API key:

1. Visit [console.groq.com](https://console.groq.com)
2. Sign up for a free account
3. Generate an API key
4. Copy and paste it into `.env`

### 5. Run the Agent

```bash
python main.py
```

Then enter your research query:

```
What can I help you research? Tell me about quantum computing
```

### Alternative: Pipe Input (Non-Interactive)

```bash
echo "Your research topic" | python main.py
```

## 📁 Project Structure

```
Research-agent/
├── main.py                 # Main entry point and agent orchestration
├── tools.py                # Tool definitions (search, wiki, save)
├── requirements.txt        # Python dependencies
├── .env.example            # Environment variables template
├── .gitignore              # Git ignore rules
├── LICENSE                 # MIT License
├── README.md               # This file
└── research_output.txt     # Generated research findings (auto-created)
```

## 🛠️ Architecture

### Components

**Main Agent** (`main.py`):

- Initializes the Groq language model
- Creates a ReACT agent with tool-calling capabilities
- Manages conversation flow and output formatting

**Tools** (`tools.py`):

- `search_tool`: DuckDuckGo web search integration
- `wiki_tool`: Wikipedia API integration for knowledge base queries
- `save_tool`: Persistent file storage for research findings

**LLM Configuration**:

- Model: `llama-3.3-70b-versatile` (Groq)
- Framework: LangChain + LangGraph
- Agent Pattern: ReACT (Reasoning + Acting)

## 🔄 Workflow

```
User Query
    ↓
AI Agent (ReACT)
    ├── Think (Analyze query)
    ├── Plan (Decide which tools to use)
    ├── Execute (Call search/wiki tools)
    ├── Observe (Analyze results)
    └── Loop (Repeat if needed)
    ↓
Synthesized Response
    ↓
Optional File Storage
```

## 📦 Dependencies

| Package             | Version | Purpose                         |
| ------------------- | ------- | ------------------------------- |
| langchain           | ~1.2    | LLM orchestration framework     |
| langgraph           | ~1.0    | Agent state management          |
| langchain-groq      | ~1.1    | Groq LLM integration            |
| langchain-community | ~0.4    | Community integrations          |
| duckduckgo-search   | ~3.9    | Web search capability           |
| wikipedia           | ~1.4    | Wikipedia API wrapper           |
| python-dotenv       | ~1.2    | Environment variable management |
| pydantic            | ~2.1    | Data validation                 |

## 🔧 Configuration

### Environment Variables

```env
GROQ_API_KEY=<your-groq-api-key>          # Required: Groq API authentication
ANTHROPIC_API_KEY=<optional>              # Optional: For Anthropic models
```

### Model Selection

To use a different Groq model, edit `main.py`:

```python
llm = ChatGroq(model_name="YOUR_MODEL_NAME")
```

Available Groq models:

- `llama-3.3-70b-versatile` (recommended)
- `mixtral-8x7b-32768`
- `gemma2-9b-it`

## 📊 Example Usage

### Research on AI Safety

```bash
python main.py
What can I help you research? What are the key challenges in AI safety?
```

### Research on Climate Change

```bash
echo "Impact of climate change on global agriculture" | python main.py
```

### Research on Machine Learning

```bash
python main.py
What can I help you research? How does transfer learning work?
```

## 📝 Output Format

Research findings are saved to `research_output.txt` with:

- Timestamp of query
- Query text
- Wikipedia summaries and relevant information
- Structured, readable format

Example output:

```
--- Research Output ---
Timestamp: 2026-01-12 14:30:45

Query: What is machine learning?

Page: Machine learning
Summary: Machine learning (ML) is a field of study in artificial intelligence...
```

## 🚀 Performance

- **Query Response Time**: 2-5 seconds (depends on query complexity)
- **Search Results**: Top 3-5 most relevant sources
- **Output**: Formatted text suitable for research papers and reports

## 🔐 Security

- API keys are stored locally in `.env` file
- `.env` is excluded from Git (see `.gitignore`)
- Never commit credentials to version control
- Use environment variables in production

## 🤝 Contributing

Contributions are welcome! To contribute:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit changes (`git commit -m 'Add AmazingFeature'`)
4. Push to branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

### Development Setup

```bash
# Install with dev dependencies
pip install -r requirements.txt

# Run with verbose output
python main.py
```

## 📚 Learning Resources

- [LangChain Documentation](https://python.langchain.com/)
- [LangGraph Guide](https://langchain-ai.github.io/langgraph/)
- [Groq API Docs](https://console.groq.com/docs)
- [ReACT Paper](https://react-lm.github.io/)

## 🐛 Troubleshooting

### "ModuleNotFoundError" errors

```bash
# Ensure venv is activated and all dependencies installed
pip install -r requirements.txt
```

### "GROQ_API_KEY not found"

```bash
# Check .env file exists and is properly formatted
cat .env
```

### Slow responses

- Check internet connection
- Verify Groq API status
- Try a simpler query first

## 📄 License

This project is licensed under the MIT License - see [LICENSE](LICENSE) file for details.

## 👤 Author

Created by **Alyssa** - AI/ML enthusiast building intelligent research tools

## 🙏 Acknowledgments

- [LangChain](https://www.langchain.com/) - for the excellent orchestration framework
- [Groq](https://groq.com/) - for fast and free language models
- [Wikipedia API](https://www.mediawiki.org/wiki/API/PHP) - for knowledge base access
- [DuckDuckGo](https://duckduckgo.com/) - for privacy-respecting search

## 📞 Support

For issues, feature requests, or questions:

1. Check existing [GitHub Issues](https://github.com/Alyssa-286/Research-agent/issues)
2. Create a new issue with clear description and steps to reproduce
3. Include Python version, OS, and error messages

---

**Made with ❤️ for researchers and AI enthusiasts**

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
