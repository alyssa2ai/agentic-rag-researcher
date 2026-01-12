# RAG Quick Start Guide

**Quick Navigation:**

- 🚀 [Running the Agent](#-running-the-agent)
- 💾 [Saving to Knowledge Base](#-saving-to-knowledge-base)
- 🔍 [Searching Knowledge Base](#-searching-knowledge-base)
- 📊 [Example Workflows](#-example-workflows)

---

## 🚀 Running the Agent

```bash
python main.py
```

Then type your research question and press Enter. The agent will respond with `What can I help you research?` prompt.

---

## 💾 Saving to Knowledge Base

### How to Ask

Be **explicit** that you want to save findings:

```
"Research Python async/await patterns. Save key points to knowledge base."
```

### What Happens

1. Agent searches web + Wikipedia
2. Gathers information
3. Calls `save_to_knowledge_base` tool
4. Stores findings as semantic vectors
5. Returns confirmation: "Successfully saved to knowledge base"

### Under the Hood

```
Your query
    ↓
[Web Search] + [Wikipedia] + [Synthesis]
    ↓
[HuggingFace Embeddings Convert text → 384D vectors]
    ↓
[ChromaDB Store vectors locally]
    ↓
"Successfully saved to knowledge base."
```

---

## 🔍 Searching Knowledge Base

### Automatic Behavior

The agent will **automatically** search the knowledge base when:

1. You ask a question similar to previously researched topics
2. The semantic similarity is > threshold

### Example

**Session 1:**

```
You: "What's the best way to grow tomatoes? Save findings."
Agent: [Saves to knowledge base]
```

**Session 2 (same terminal or later):**

```
You: "How do I care for my tomato plants?"
Agent:
  1. Checks knowledge base → Finds tomato growing research (89% match!)
  2. Returns previous findings first
  3. Also searches web for additional info
```

### Manual Search

You can also explicitly ask for a search:

```
"Search the knowledge base for information about machine learning."
```

---

## 📊 Example Workflows

### Workflow 1: Build a Research Knowledge Base

```
Session 1:
  You: "Research renewable energy types. Save findings."
  Agent: [Web search] → [Saves to KB]

Session 2:
  You: "How does solar power compare to wind?"
  Agent: [Checks KB first] → "Found related research..."
         → Returns previous renewable energy info
         → Adds new comparison

Session 3:
  You: "What about tidal energy?"
  Agent: [Checks KB] → Finds renewable research
         → Adds tidal to existing knowledge base
```

### Workflow 2: Historical Research Archive

```
Session 1:
  You: "What caused the Great Depression? Save."
  Agent: [Researches] → [Saves to KB]

Session 2:
  You: "How did that affect unemployment?"
  Agent: [Checks KB] → Finds Great Depression research
         → Uses knowledge to answer specifically
```

### Workflow 3: Technical Learning

```
Session 1:
  You: "Explain React hooks. Save to knowledge base."
  Agent: [Researches] → [Saves]

Session 2:
  You: "How do I use useEffect?"
  Agent: [Checks KB] → Finds React hooks research
         → Provides context-specific answer
```

---

## 📈 Knowledge Base Growth

Your knowledge base grows over time:

```
After 1 query:   1 vector stored     (89KB approx)
After 5 queries: ~5-10 vectors       (100KB approx)
After 50 queries: ~50-100 vectors    (500KB approx)
After 500 queries: ~500+ vectors     (2-5MB approx)
```

**Note:** File size is small because vectors are 384 dimensions, not full text.

---

## 🎯 Best Practices

### ✅ DO

- **Be specific**: "Research machine learning algorithms. Save."
- **Ask follow-ups**: Previous research context speeds up responses
- **Build on knowledge**: Use related questions to expand understanding
- **Explicitly save**: Only save what you want to remember

### ❌ DON'T

- **Expect automatic save**: You must ask to save
- **Forget about context**: Agent knows previous research
- **Overload queries**: Keep questions focused for better results
- **Expect web search avoidance**: Agent uses KB if relevant, else searches web

---

## 🔧 Managing Your Knowledge Base

### View What's Stored

```bash
ls -la ./research_db/
```

You'll see ChromaDB's internal files:

- `chroma-collections.parquet`
- `chroma-embeddings.parquet`
- Other metadata files

### Clear Knowledge Base (Start Fresh)

```bash
rm -r ./research_db/
```

Next run will create a fresh database.

### Backup Knowledge Base

```bash
# Copy the entire research_db folder
cp -r ./research_db/ ./research_db_backup_[DATE]/
```

---

## ⚡ Performance Tips

### First RAG Use

- **First call**: ~2 minutes (downloads 90MB embedding model)
- **Subsequent calls**: < 100ms (instant)

### Optimize Queries

- Specific terms → Better semantic matching
- Domain vocabulary → More accurate results
- Related follow-ups → Faster agent thinking

### Monitor Performance

```
Agent will print: [RAG] Initializing embeddings... (first time only, please wait)
Then: [RAG] Embeddings ready!
```

This only happens once per session.

---

## 🆘 Common Issues

| Issue                   | Solution                                               |
| ----------------------- | ------------------------------------------------------ |
| Agent doesn't search KB | Make sure you asked to save first in this session      |
| Results seem irrelevant | Try more specific query terms                          |
| Takes 2 min first time  | Normal! Embedding model downloading (90MB)             |
| Nothing saved           | Check if you used phrase like "save to knowledge base" |

---

## 📊 What Gets Stored

When you save with `save_to_knowledge_base`, the agent stores:

```
Original Text:
"Apple trees suffer from powdery mildew, a fungal disease causing
white coating on leaves and potential defoliation."

Stored As:
- Original text (for retrieval)
- 384-dimensional embedding vector
- Metadata (timestamp, source)

Searchable By:
- "powdery mildew"
- "fungal diseases"
- "apple tree leaf problems"
- "white coating on leaves"
- etc.
```

All through semantic similarity!

---

## 🚀 Next Level: Building a Domain Expert

By following this workflow, you can build a **specialized knowledge base**:

```
Day 1: Research & save → 10 vectors
Day 7: Research & save → 50 vectors
Month 1: Research & save → 200+ vectors

Result: Agent becomes expert in your domain!
```

Example:

```
"Query about marine biology"
→ Agent searches its saved marine research
→ Answers with domain-specific context
→ Adds new findings
→ Becomes more expert each day!
```

---

**🎓 Educational Note**: This is how advanced AI systems are built. You're now using techniques employed by major companies for their RAG systems!

For detailed technical information, see [RAG_GUIDE.md](RAG_GUIDE.md)
