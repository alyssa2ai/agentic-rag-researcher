from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain.agents import AgentExecutor, create_openai_tools_agent 
from tools import search_tool, wiki_tool, save_tool
from langchain_groq import ChatGroq

load_dotenv()

# Use the free Groq model
llm = ChatGroq(model_name="llama3-8b-8192")

prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            """
            You are a research assistant that will help generate a research paper.
            Answer the user query and use necessary tools. 
            After finding the information, format the output nicely.
            """,
        ),
        ("human", "{query}"),
        ("placeholder", "{agent_scratchpad}"), 
    ]
)

tools = [search_tool, wiki_tool, save_tool]

agent = create_openai_tools_agent(
    llm=llm,
    prompt=prompt,
    tools=tools
)

agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True)
query = input("What can I help you research? ")

raw_response = agent_executor.invoke({"query": query})
print("\n--- FINAL RESPONSE ---")
print(raw_response.get("output"))