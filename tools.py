"""
Tool definitions for Agentic RAG Researcher v2.0

Provides tools for web search, Wikipedia lookup, semantic memory retrieval,
research persistence, and provenance tracking.

Uses direct API calls for reliability instead of langchain_community tools.
"""

import json
import os
import re
from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum
from pydantic import BaseModel, Field

import requests
try:
    from ddgs import DDGS
except ImportError:
    from duckduckgo_search import DDGS

from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma


# ---------- Enums ----------

class ToolResultType(Enum):
    """Result type indicators."""
    TEXT = "text"
    RESEARCH = "research"
    VERIFIED = "verified"


class MemorySearchType(Enum):
    """Semantic memory search types."""
    FACTUAL = "factual"
    CONCEPTUAL = "conceptual"
    SUBJECTIVE = "subjective"


# ---------- Input Schemas ----------

class SearchInput(BaseModel):
    """Input schema for web search."""
    query: str = Field(description="The search query to look up on the web.")


class WikiInput(BaseModel):
    """Input schema for Wikipedia lookup."""
    query: str = Field(description="The topic to look up on Wikipedia.")


class KnowledgeBaseInput(BaseModel):
    """Input schema for knowledge base operations."""
    content: str = Field(description="The content to save or search for in the knowledge base.")
    search_type: MemorySearchType = MemorySearchType.FACTUAL


# ---------- Tool Functions ----------


# --- Web Search ---
def web_search(query: str, timeout_seconds: int = 15) -> str:
    """
    Search the web for current information and news with timeout.

    Uses DuckDuckGo for search results.

    Args:
        query: The search query
        timeout_seconds: Maximum time to wait for results (default 15s)

    Returns:
        Search results from the web, or error message on timeout/failure
    """
    import concurrent.futures

    def _do_search():
        try:
            with DDGS() as ddgs:
                results = list(ddgs.text(query, max_results=5, region='wt-wt', safesearch='moderate', timelimit='y'))
                if results:
                    formatted_results = []
                    for i, r in enumerate(results, 1):
                        title = r.get('title', 'No title')
                        body = r.get('body', 'No description')
                        href = r.get('href', '')
                        formatted_results.append(f"{i}. {title}\n   {body}\n   Source: {href}\n")
                    return "\n".join(formatted_results)
                return "No results found."
        except Exception as e:
            return f"[Web Search Error] {str(e)}"

    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(_do_search)
            return future.result(timeout=timeout_seconds)
    except concurrent.futures.TimeoutError:
        return f"[Web Search Timeout] Search exceeded {timeout_seconds} seconds"
    except Exception as e:
        return f"[Web Search Error] {str(e)}"


# --- Wikipedia Lookup ---
def wiki_lookup(query: str, timeout_seconds: int = 15) -> str:
    """
    Look up comprehensive information on Wikipedia with timeout.

    Uses the Wikipedia REST API directly for reliability.

    Args:
        query: The topic to look up
        timeout_seconds: Maximum time to wait for results (default 15s)

    Returns:
        Wikipedia summary and relevant information, or error message on timeout/failure
    """
    import concurrent.futures

    def _do_lookup():
        try:
            headers = {
                'User-Agent': 'AgenticRAGResearcher/2.0 (educational; contact@example.com)'
            }
            # Step 1: Search for matching titles
            search_url = "https://en.wikipedia.org/w/api.php"
            search_params = {
                "action": "query",
                "list": "search",
                "srsearch": query,
                "format": "json",
                "srlimit": 1,
            }
            search_resp = requests.get(search_url, params=search_params, headers=headers, timeout=timeout_seconds)
            if search_resp.status_code != 200:
                return f"[Wikipedia Search HTTP {search_resp.status_code}]"
            search_data = search_resp.json()
            search_results = search_data.get("query", {}).get("search", [])
            if not search_results:
                return f"No Wikipedia article found for: {query}"

            page_title = search_results[0].get("title", "").replace(" ", "_")
            if not page_title:
                return f"No Wikipedia article found for: {query}"

            # Step 2: Get extract
            extract_url = "https://en.wikipedia.org/w/api.php"
            extract_params = {
                "action": "query",
                "prop": "extracts",
                "exintro": True,
                "explaintext": True,
                "titles": page_title,
                "format": "json",
            }
            extract_resp = requests.get(extract_url, params=extract_params, headers=headers, timeout=timeout_seconds)
            if extract_resp.status_code != 200:
                return f"[Wikipedia Extract HTTP {extract_resp.status_code}]"
            extract_data = extract_resp.json()
            pages = extract_data.get("query", {}).get("pages", {})
            page = next(iter(pages.values())) if pages else {}
            extract = page.get("extract", "")

            if not extract:
                return f"No Wikipedia extract for: {query}"

            # Truncate to ~5 sentences
            sentences = extract.split(". ")
            truncated = ". ".join(sentences[:5])
            if len(sentences) > 5:
                truncated += "."

            return f"""Wikipedia: {page_title.replace('_', ' ')}

{truncated}

URL: https://en.wikipedia.org/wiki/{page_title}
"""
        except Exception as e:
            return f"[Wikipedia Lookup Error] {str(e)}"

    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(_do_lookup)
            return future.result(timeout=timeout_seconds)
    except concurrent.futures.TimeoutError:
        return f"[Wikipedia Lookup Timeout] Search exceeded {timeout_seconds} seconds"
    except Exception as e:
        return f"[Wikipedia Lookup Error] {str(e)}"


# --- Semantic Memory / RAG ---


def _initialize_rag():
    """Initialize RAG system on first use (lazy loading)."""
    global _embeddings, _vector_db

    if _embeddings is None:
        print("[RAG] Initializing embeddings...")
        _embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
        _vector_db = Chroma(
            persist_directory="./research_db",
            embedding_function=_embeddings,
        )
        print("[RAG] Embeddings ready!")


_embeddings = None
_vector_db = None


def memory_search(content: str, search_type: str = "factual") -> str:
    """
    Search the local semantic knowledge base for previously researched information.

    Uses semantic similarity to find related past research. This performs better
    than keyword search because it understands meaning.

    Args:
        content: The search query
        search_type: Type of search (factual, conceptual, subjective)

    Returns:
        Semantically similar documents from the knowledge base
    """
    _initialize_rag()
    if _vector_db is None:
        return "Knowledge base not initialized. No information available yet."

    try:
        docs = _vector_db.similarity_search(content, k=5)
        results = "\n\n".join([doc.page_content for doc in docs])
        return results if results else "No relevant information found in local memory."
    except Exception as e:
        return f"[Memory Search Error] {str(e)}"


def save_to_knowledge_base(content: str) -> str:
    """
    Save important research findings to the long-term vector knowledge base.

    Use this tool to store research discoveries in a semantic database that can
    be searched later using natural language queries. The content is converted
    to vectors for similarity-based retrieval.

    Args:
        content: The research content to save

    Returns:
        Success message
    """
    _initialize_rag()
    try:
        _vector_db.add_texts([content])
        return "Successfully saved to knowledge base."
    except Exception as e:
        return f"[Knowledge Base Save Error] {str(e)}"


def search_knowledge_base_tool(content: str) -> str:
    """
    Search the local knowledge base for previously researched information.

    Use this tool to find relevant past research using semantic similarity.
    This performs better than keyword search because it understands meaning.
    For example, searching "plant diseases" will find info about "leaf infections".

    Args:
        content: The search query

    Returns:
        Results from the knowledge base
    """
    return memory_search(content)


# --- File / Report Output ---


def save_research_report(query: str, evidence_summary: str,
                      sources: List[str] = None) -> str:
    """
    Save a structured research report to a timestamped file.

    Args:
        query: The original user query
        evidence_summary: Summary of collected evidence
        sources: List of source identifiers

    Returns:
        Success message with filename
    """
    filename = f"research_output_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    sources_section = ""
    if sources:
        sources_section = f"\n\n## Sources\n" + "\n".join(
            f"- {s}" for s in sources if s
        )

    report = f"""# Research Report

**Generated:** {timestamp}

## Query
{query}

## Evidence Summary
{evidence_summary}
{sources_section}
"""

    try:
        with open(filename, "w", encoding="utf-8") as f:
            f.write(report)
        return f"Research report saved to {filename}"
    except Exception as e:
        return f"[Report Save Error] {str(e)}"


# --- Tool registry for agent integration ---


# Agent-facing tool definitions
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": "Search the web for current information and news using DuckDuckGo",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The search query to look up on the web"
                    }
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "wikipedia_lookup",
            "description": "Look up comprehensive information on Wikipedia",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The topic to look up on Wikipedia"
                    }
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "memory_search",
            "description": "Search the local semantic knowledge base for previously researched information using semantic similarity",
            "parameters": {
                "type": "object",
                "properties": {
                    "content": {
                        "type": "string",
                        "description": "The content to search for in the knowledge base"
                    },
                    "search_type": {
                        "type": "string",
                        "enum": ["factual", "conceptual", "subjective"],
                        "description": "Type of search to perform"
                    }
                },
                "required": ["content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "save_to_knowledge_base",
            "description": "Save important research findings to the vector knowledge base",
            "parameters": {
                "type": "object",
                "properties": {
                    "content": {
                        "type": "string",
                        "description": "The content to save to the knowledge base"
                    }
                },
                "required": ["content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "save_research_report",
            "description": "Save a structured research report to a timestamped file",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The original user query"
                    },
                    "evidence_summary": {
                        "type": "string",
                        "description": "Summary of collected evidence"
                    },
                    "sources": {
                        "type": "array",
                        "description": "List of source identifiers",
                        "default": []
                    }
                },
                "required": ["query", "evidence_summary"]
            }
        }
    }
]