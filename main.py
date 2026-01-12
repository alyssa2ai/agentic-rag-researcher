"""
AI Research Agent - Main Entry Point

A sophisticated research assistant that uses LangChain and Groq's language models
to conduct intelligent research through web search and Wikipedia lookups.

Author: Alyssa
License: MIT
"""

import sys
import os

# Enable UTF-8 output for Windows PowerShell
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langgraph.prebuilt import create_react_agent
from langchain_core.messages import HumanMessage
from tools import search_tool, wiki_tool, save_tool, save_to_knowledge_base, search_knowledge_base
from langchain_groq import ChatGroq
import warnings
warnings.filterwarnings("ignore", category=DeprecationWarning)

# Load environment variables from .env file
load_dotenv()

# Initialize the language model
# Using Groq's free API with llama-3.3-70b-versatile model
llm = ChatGroq(model_name="llama-3.3-70b-versatile")

# Define the system prompt and agent behavior
prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            """You are an expert research assistant with access to powerful search and information retrieval tools.

Your responsibilities:
1. Understand complex research queries
2. Use appropriate tools (web search, Wikipedia) to find relevant information
3. Synthesize findings into clear, well-structured responses
4. Save important findings to persistent storage when requested
5. Check your knowledge base FIRST before searching the web for previously researched topics
6. Build a permanent knowledge base by saving key discoveries

You have LONG-TERM MEMORY through a vector knowledge base:
- Before searching the web, check if you've already researched this topic
- Save important discoveries so you can reference them in future conversations
- Use semantic search to find related information even when keywords differ

Always be thorough, accurate, and provide sources when available.
Format your responses in a clear, readable manner suitable for research papers.""",
        ),
        ("placeholder", "{messages}"), 
    ]
)

# Initialize tools for the agent
# Note: Only including the 3 proven tools. RAG tools need additional setup.
tools = [search_tool, wiki_tool, save_tool]

# Create the ReACT agent with tool-calling capabilities
agent_executor = create_react_agent(
    model=llm,
    tools=tools,
    prompt=prompt
)

def main():
    """Main function to run the research agent."""
    # Get research query from user
    query = input("What can I help you research? ")
    
    if not query.strip():
        print("Error: Please provide a research query.")
        return
    
    # Execute the agent with the query
    raw_response = agent_executor.invoke({"messages": [("user", query)]})
    
    # Format and display the response
    print("\n--- FINAL RESPONSE ---")
    if "messages" in raw_response:
        for msg in raw_response["messages"]:
            if hasattr(msg, 'content'):
                print(msg.content)

if __name__ == "__main__":
    main()