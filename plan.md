# Chainlit Frontend + Deep Agent Backend — Implementation Plan

## Overview

Build a conversational AI application using **Chainlit** as the frontend/UI layer and **LangChain Deep Agents** (`deepagents`) as the backend reasoning engine. The deep agent provides planning, sub-agent delegation, file system access, and sustained multi-step reasoning — exposed through Chainlit's real-time streaming chat interface.

---

## Architecture

```
User ──► Chainlit UI (React) ──► Chainlit Backend (FastAPI + Socket.IO)
                                        │
                                        ▼
                                  app.py handlers
                                  (@cl.on_chat_start, @cl.on_message)
                                        │
                                        ▼
                              Deep Agent (LangGraph CompiledGraph)
                              ┌─────────────────────────────┐
                              │  create_deep_agent()         │
                              │  ├── Planning (todo tool)    │
                              │  ├── File System tools       │
                              │  ├── Shell execution         │
                              │  ├── Sub-agent spawning      │
                              │  └── Custom tools (search)   │
                              └─────────────────────────────┘
                                        │
                                        ▼
                                  LLM Provider
                          (Anthropic Claude / OpenAI / etc.)
```

---

## Project Structure

```
chainlit-sota/
├── app.py                    # Main Chainlit application entry point
├── agent.py                  # Deep agent factory and configuration
├── tools.py                  # Custom tools for the deep agent (web search, etc.)
├── config.py                 # App-level settings (model selection, API keys)
├── requirements.txt          # Python dependencies
├── pyproject.toml            # Project metadata (PEP 621)
├── .env.example              # Template for required environment variables
├── .chainlit/
│   └── config.toml           # Chainlit UI/feature configuration
├── public/
│   └── logo.png              # (optional) Custom logo/avatar
└── chainlit.md               # Welcome screen markdown
```

---

## Step-by-Step Implementation

### Step 1: Project Scaffolding & Dependencies

**Files:** `pyproject.toml`, `requirements.txt`

Dependencies:
- `chainlit>=2.9` — Frontend framework
- `deepagents>=0.4` — Deep agent harness (LangGraph-based)
- `langchain-anthropic` — Anthropic Claude model support
- `langchain-openai` — OpenAI model support (optional, for flexibility)
- `tavily-python` — Web search tool for deep research (optional)
- `python-dotenv` — Environment variable loading

### Step 2: Environment Configuration

**Files:** `.env.example`, `config.py`

Required environment variables:
- `ANTHROPIC_API_KEY` — For Claude models (default provider)
- `OPENAI_API_KEY` — For OpenAI models (optional alternative)
- `TAVILY_API_KEY` — For web search capability (optional)
- `DEEP_AGENT_MODEL` — Model identifier (default: `anthropic:claude-sonnet-4-5-20250929`)

`config.py` reads these values and exposes them as typed settings for the rest of the app.

### Step 3: Deep Agent Backend

**File:** `agent.py`

Create a factory function that builds and returns a configured deep agent:

```python
from deepagents import create_deep_agent
from langchain.chat_models import init_chat_model

def build_agent(model_name: str, tools: list = None, system_prompt: str = None):
    model = init_chat_model(model_name)
    return create_deep_agent(
        model=model,
        tools=tools or [],
        system_prompt=system_prompt or DEFAULT_SYSTEM_PROMPT,
    )
```

Key design decisions:
- The agent is created **per session** (in `@cl.on_chat_start`) so each user gets an isolated agent instance with its own planning state and file context.
- The returned `CompiledGraph` supports `astream()` for async token streaming directly into Chainlit.
- A LangGraph `MemorySaver` checkpointer is used so the agent retains conversation context across messages within a session.

### Step 4: Custom Tools (Optional)

**File:** `tools.py`

Define any custom tools the deep agent should have beyond its built-in set:

- **Web Search** (via Tavily): Enables the agent to search the web for real-time information during deep research tasks.
- Additional domain-specific tools can be added here.

### Step 5: Chainlit Application (Core Integration)

**File:** `app.py`

This is the main integration point connecting Chainlit's UI to the deep agent backend:

#### `@cl.on_chat_start`
- Initialize the deep agent via `build_agent()`
- Store the agent and a LangGraph checkpointer thread ID in `cl.user_session`
- Optionally send a welcome message

#### `@cl.on_message`
- Retrieve the agent from `cl.user_session`
- Create an empty `cl.Message(content="")`
- Stream the agent's response using `agent.astream_events()` (v2 API)
- Filter for `"on_chat_model_stream"` events tagged with the final model
- Call `await msg.stream_token(token)` for each content chunk
- Finalize with `await msg.update()`
- Display intermediate steps (tool calls, planning) as Chainlit `Step` elements for observability

#### Streaming Strategy

Use `astream_events(version="v2")` rather than `astream()` to get granular control:

```python
async for event in agent.astream_events(input_msg, version="v2", config=config):
    kind = event["event"]
    if kind == "on_chat_model_stream":
        content = event["data"]["chunk"].content
        if content:
            await msg.stream_token(content)
    elif kind == "on_tool_start":
        # Show tool usage as a Chainlit Step
        ...
    elif kind == "on_tool_end":
        # Complete the Step with output
        ...
```

This gives users real-time visibility into:
- The agent's streamed text responses
- Tool invocations (search, file operations, planning)
- Sub-agent activity

### Step 6: Chainlit Configuration

**File:** `.chainlit/config.toml`

```toml
[project]
enable_telemetry = false
session_timeout = 3600
allow_origins = ["*"]

[features]
prompt_playground = false
unsafe_allow_html = false

[features.spontaneous_file_upload]
enabled = true
accept = ["*/*"]
max_files = 5
max_size_mb = 10

[UI]
name = "Deep Agent"
description = "Deep research and reasoning agent"
default_expand_messages = true
```

### Step 7: Welcome Screen

**File:** `chainlit.md`

Markdown content displayed when a user first opens the app. Briefly explains capabilities:
- Deep research and multi-step reasoning
- Web search integration
- Planning and task breakdown
- File analysis (if uploads enabled)

### Step 8: Running the Application

```bash
chainlit run app.py --watch
```

The `--watch` flag enables hot-reloading during development.

---

## Key Design Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Agent per session | Yes | Isolated planning/file state per user |
| Streaming method | `astream_events` v2 | Granular control over tool steps + final output |
| Model default | Claude Sonnet 4.5 | Default for deepagents, strong reasoning |
| Checkpointing | `MemorySaver` (in-memory) | Simple for dev; swap to PostgreSQL for prod |
| Tool display | Chainlit Steps | Users see what the agent is doing in real time |
| Web search | Tavily (optional) | Clean LangChain integration, good for research |

---

## Implementation Order

1. **Project scaffolding** — `pyproject.toml`, `requirements.txt`, `.env.example`
2. **Config module** — `config.py` for centralized settings
3. **Agent factory** — `agent.py` with `build_agent()`
4. **Custom tools** — `tools.py` (web search)
5. **Chainlit app** — `app.py` with streaming integration
6. **Chainlit config** — `.chainlit/config.toml`, `chainlit.md`
7. **Test run** — Verify streaming, tool display, and session isolation
8. **Commit & push** — Push to branch

---

## Future Enhancements (Out of Scope for Initial Setup)

- PostgreSQL-backed chat persistence via Chainlit's data layer
- OAuth/password authentication
- Chat profiles for different agent configurations (research vs. coding vs. analysis)
- File upload processing pipeline
- Deployment configuration (Docker, cloud)
