# tools.py

from langchain_community.tools import WikipediaQueryRun, DuckDuckGoSearchRun
from langchain_community.utilities import WikipediaAPIWrapper
from langchain.tools import Tool
from pydantic import BaseModel, Field
from datetime import datetime

# --- Tool Input Schemas ---
class SearchInput(BaseModel):
    query: str = Field(description="The search query to look up on the web.")

class WikiInput(BaseModel):
    query: str = Field(description="The topic to look up on Wikipedia.")

class SaveInput(BaseModel):
    data: str = Field(description="The structured research data to save to a text file.")

# --- Tool Functions and Definitions ---

def save_to_txt(data: str):
    """Saves data to a text file with a timestamp."""
    filename = "research_output.txt"
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    formatted_text = f"--- Research Output ---\nTimestamp: {timestamp}\n\n{data}\n\n"

    with open(filename, "a", encoding="utf-8") as f:
        f.write(formatted_text)
    
    return f"Data successfully saved to {filename}"

save_tool = Tool.from_function(
    func=save_to_txt,
    name="save_text_to_file",
    description="Saves structured research data to a text file.",
    args_schema=SaveInput
)

search = DuckDuckGoSearchRun()
search_tool = Tool.from_function(
    func=search.run,
    name="search",
    description="Search the web for information.",
    args_schema=SearchInput
)

api_wrapper = WikipediaAPIWrapper(top_k_results=1, doc_content_chars_max=100)
wiki_tool = Tool.from_function(
    func=api_wrapper.run,
    name="wikipedia",
    description="Look up a topic on Wikipedia.",
    args_schema=WikiInput
)