"""Application configuration loaded from environment variables."""

import os

from dotenv import load_dotenv

load_dotenv()

# Model configuration
DEFAULT_MODEL = "anthropic:claude-sonnet-4-5-20250929"
DEEP_AGENT_MODEL: str = os.getenv("DEEP_AGENT_MODEL", DEFAULT_MODEL)

# Optional: Tavily web search
TAVILY_API_KEY: str | None = os.getenv("TAVILY_API_KEY")

# System prompt prepended before the deep agent's base prompt
SYSTEM_PROMPT = """\
You are a deep research and reasoning assistant. You have access to planning, \
file system tools, sub-agents, and optionally web search.

When the user asks a question or gives a task:
1. Break it down into steps using your todo list.
2. Use tools to gather information and produce results.
3. Provide a clear, well-structured response."""
