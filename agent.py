"""Deep agent factory and configuration."""

from __future__ import annotations

from langchain_core.tools import BaseTool
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph.state import CompiledStateGraph

from config import DEEP_AGENT_MODEL, SYSTEM_PROMPT


def build_agent(
    model: str | None = None,
    tools: list[BaseTool] | None = None,
    system_prompt: str | None = None,
    checkpointer: MemorySaver | None = None,
) -> CompiledStateGraph:
    """Create and return a configured deep agent.

    Args:
        model: Model identifier in ``provider:model`` format.
        tools: Additional tools beyond the deep agent builtins.
        system_prompt: Custom system prompt prepended to the base prompt.
        checkpointer: LangGraph checkpointer for conversation memory.

    Returns:
        A compiled LangGraph graph ready for streaming invocation.
    """
    from deepagents import create_deep_agent

    return create_deep_agent(
        model=model or DEEP_AGENT_MODEL,
        tools=tools or [],
        system_prompt=system_prompt or SYSTEM_PROMPT,
        checkpointer=checkpointer,
    )
