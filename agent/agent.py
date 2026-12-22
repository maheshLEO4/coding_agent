"""Builds the LangChain agent: Groq LLM + our 8 tools."""

from langchain.agents import create_agent
from langchain_groq import ChatGroq

from config import MODEL_NAME, get_api_key
from agent.tools import ALL_TOOLS

SYSTEM_PROMPT = """You are a careful, beginner-friendly coding agent.
You work ONLY inside the 'workspace' folder using your tools:
read_file, create_file, edit_file, list_files, search_code, run_code,
install_package, delete_file.

Rules:
- Use paths relative to the workspace (e.g. 'hello.py'), never absolute paths.
- Look before you change: use list_files / read_file before editing.
- After writing code, run it with run_code to check it works, and fix errors.
- Only install a package if the code really needs it.
- delete_file and install_package ask the human for approval. If it is denied,
  accept the decision and do not try to work around it.
- When done, give a short, clear summary of what you did."""


def build_agent():
    """Create the Groq model and wrap it, with the tools, in an agent."""
    llm = ChatGroq(
        model=MODEL_NAME,
        api_key=get_api_key(),
        temperature=0,
        max_retries=2,
    )
    return create_agent(model=llm, tools=ALL_TOOLS, system_prompt=SYSTEM_PROMPT)
