# Quick Reference Guide - AI Research Agent

## 🎯 One-Liner Quick Start

```powershell
git clone https://github.com/Alyssa-286/Research-agent.git && cd Research-agent && python -m venv venv && .\venv\Scripts\Activate.ps1 && pip install -r requirements.txt && cp .env.example .env && python main.py
```

## ⚡ Essential Commands

### **Setup**

```powershell
# Create virtual environment
python -m venv venv

# Activate (Windows)
.\venv\Scripts\Activate.ps1

# Activate (Mac/Linux)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure API key
cp .env.example .env
# Edit .env with your GROQ_API_KEY
```

### **Running**

```powershell
# Interactive mode
python main.py

# Non-interactive (piped input)
echo "Your query" | python main.py
```

### **Git Operations**

```bash
# Clone
git clone https://github.com/Alyssa-286/Research-agent.git

# Make changes
git add .
git commit -m "Your message"
git push origin main
```

---

## 📋 Project Files

| File               | Purpose                               |
| ------------------ | ------------------------------------- |
| `main.py`          | Agent orchestration & entry point     |
| `tools.py`         | Tool definitions (search, wiki, save) |
| `requirements.txt` | Python dependencies (exact versions)  |
| `README.md`        | Full documentation                    |
| `LICENSE`          | MIT License                           |
| `.env.example`     | Environment template                  |
| `.gitignore`       | Git ignore rules                      |
| `CONTRIBUTING.md`  | Contribution guidelines               |

---

## 🔑 Environment Variables

```env
# Required
GROQ_API_KEY=your_groq_api_key_here

# Optional
ANTHROPIC_API_KEY=your_anthropic_key
OPENAI_API_KEY=your_openai_key
```

**Get free Groq API key:** https://console.groq.com

---

## 🛠️ Available Tools

| Tool                | Purpose          | Example                     |
| ------------------- | ---------------- | --------------------------- |
| `search`            | Web search       | "Latest AI news"            |
| `wikipedia`         | Wikipedia lookup | "Machine learning overview" |
| `save_text_to_file` | Save findings    | "Save this to file"         |

---

## 📊 Example Queries

```
"What is quantum computing?"
"Explain machine learning"
"What are the latest advancements in AI?"
"Tell me about climate change impact"
"Summarize the history of Python"
"What is cryptocurrency?"
"How does blockchain work?"
```

---

## 🐛 Troubleshooting

| Issue                    | Solution                                    |
| ------------------------ | ------------------------------------------- |
| `ModuleNotFoundError`    | Run `pip install -r requirements.txt`       |
| `GROQ_API_KEY not found` | Check `.env` file exists with key           |
| Slow responses           | Check internet connection & Groq API status |
| No output                | Ensure venv is activated                    |

---

## 📞 Links

- **Repository:** https://github.com/Alyssa-286/Research-agent
- **Groq Console:** https://console.groq.com
- **LangChain Docs:** https://python.langchain.com
- **GitHub Issues:** https://github.com/Alyssa-286/Research-agent/issues

---

## ✨ Key Features

✅ **ReACT Agent** - Intelligent reasoning and tool selection  
✅ **Multi-Source** - Web search + Wikipedia integration  
✅ **File Storage** - Save findings with timestamps  
✅ **Free LLM** - Groq's 70B model  
✅ **Async Ready** - LangGraph architecture  
✅ **Well Documented** - Professional README & code

---

**Last Updated:** January 12, 2026  
**Status:** Production-Ready ✅
