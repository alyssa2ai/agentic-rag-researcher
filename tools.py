"""
Tool definitions for the AI Research Agent

This module provides the tools used by the research agent:
- search_tool: Web search via DuckDuckGo
- wiki_tool: Wikipedia lookups
- save_tool: Persistent file storage

Author: Alyssa
License: MIT
"""

from langchain_community.tools import WikipediaQueryRun, DuckDuckGoSearchRun
from langchain_community.utilities import WikipediaAPIWrapper
from langchain_core.tools import tool
from pydantic import BaseModel, Field
from datetime import datetime


# --- Tool Input Schemas ---
class SearchInput(BaseModel):
    """Input schema for web search tool."""
    query: str = Field(description="The search query to look up on the web.")


class WikiInput(BaseModel):
    """Input schema for Wikipedia lookup tool."""
    query: str = Field(description="The topic to look up on Wikipedia.")


class SaveInput(BaseModel):
    """Input schema for file saving tool."""
    data: str = Field(description="The structured research data to save to a text file.")


# --- Tool Functions and Definitions ---

@tool("save_to_file", args_schema=SaveInput)
def save_to_txt(data: str) -> str:
    """
    Saves research data to a text file with timestamp.
    
    Use this tool to persist important research findings for later reference.
    
    Args:
        data: The research data to save
        
    Returns:
        Success message with filename
    """
    filename = "research_output.txt"
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    formatted_text = f"--- Research Output ---\nTimestamp: {timestamp}\n\n{data}\n\n"

    with open(filename, "a", encoding="utf-8") as f:
        f.write(formatted_text)
    
    return f"Data successfully saved to {filename}"


save_tool = save_to_txt

# Initialize web search
search = DuckDuckGoSearchRun()

@tool("web_search", args_schema=SearchInput)
def web_search(query: str) -> str:
    """
    Search the web for current information and news.
    
    Use this tool for up-to-date information, recent events, and current data
    on any topic.
    
    Args:
        query: The search query
        
    Returns:
        Search results from the web
    """
    return search.run(query)


search_tool = web_search

# Initialize Wikipedia lookup
api_wrapper = WikipediaAPIWrapper(top_k_results=1, doc_content_chars_max=100)

@tool("wikipedia_lookup", args_schema=WikiInput)
def wiki_lookup(query: str) -> str:
    """
    Look up comprehensive information on Wikipedia.
    
    Use this tool for well-researched topic overviews, historical information,
    and encyclopedic knowledge.
    
    Args:
        query: The topic to look up
        
    Returns:
        Wikipedia summary and relevant information
    """
    return api_wrapper.run(query)


wiki_tool = wiki_lookup