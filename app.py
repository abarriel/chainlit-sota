"""Chainlit application — Deep Agent frontend."""

from __future__ import annotations

import uuid

import chainlit as cl
from langchain_core.messages import HumanMessage
from langgraph.checkpoint.memory import MemorySaver

from agent import build_agent
from tools import get_custom_tools


@cl.on_chat_start
async def on_chat_start():
    """Initialize a new deep agent session."""
    checkpointer = MemorySaver()
    agent = build_agent(tools=get_custom_tools(), checkpointer=checkpointer)
    thread_id = str(uuid.uuid4())

    cl.user_session.set("agent", agent)
    cl.user_session.set("thread_id", thread_id)

    await cl.Message(content="Deep Agent is ready. How can I help you?").send()


@cl.on_message
async def on_message(message: cl.Message):
    """Handle an incoming user message by streaming the agent response."""
    agent = cl.user_session.get("agent")
    thread_id = cl.user_session.get("thread_id")

    config = {"configurable": {"thread_id": thread_id}}
    input_messages = {"messages": [HumanMessage(content=message.content)]}

    # Prepare a streaming response message
    response_msg = cl.Message(content="")
    await response_msg.send()

    # Track active tool steps so we can close them when tools finish
    active_steps: dict[str, cl.Step] = {}

    async for event in agent.astream_events(
        input_messages, version="v2", config=config
    ):
        kind = event["event"]

        # --- Stream LLM tokens to the UI ---
        if kind == "on_chat_model_stream":
            chunk = event["data"]["chunk"]
            content = chunk.content if isinstance(chunk.content, str) else ""
            if content:
                await response_msg.stream_token(content)

        # --- Show tool invocations as Steps ---
        elif kind == "on_tool_start":
            run_id = event.get("run_id", "")
            tool_name = event.get("name", "tool")
            step = cl.Step(name=tool_name, type="tool")
            step.input = str(event["data"].get("input", ""))
            await step.send()
            active_steps[run_id] = step

        elif kind == "on_tool_end":
            run_id = event.get("run_id", "")
            step = active_steps.pop(run_id, None)
            if step:
                output = event["data"].get("output", "")
                step.output = str(output)[:2000]  # Truncate large outputs
                await step.update()

    # Finalize the streamed message
    await response_msg.update()
