# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Install
python -m venv venv && venv\Scripts\activate && pip install -r requirements.txt

# Run (interactive mode)
python main.py

# Run (single research query)
python main.py "Your research topic"

# Save research on exit
python main.py --save report.md

# List saved research
python main.py --list

# Tests
pytest tests/ -v

# Reasoning round-trip test
python test_reasoning.py
```

## Architecture

A 4-node LangGraph `StateGraph` that researches a topic through a self-correcting loop:

```
START → planner → search_agent → summarizer → critic
          ↑                                      |
          └──────── (gaps found) ────────────────┘
                                                    → END
```

**Nodes** (in `src/nodes/`):

- **planner** — decomposes topic into 3-5 concrete research steps (JSON). On re-entries, incorporates critic feedback to re-plan.
- **search_agent** — runs a ReAct tool-calling loop per step (max 3 tool rounds). Steps execute in parallel via `asyncio.gather` with `Semaphore(3)`. Stops early if 2 consecutive rounds yield no useful results.
- **summarizer** — synthesizes all search results into structured Markdown (exec summary, background, findings, analysis, conclusion).
- **critic** — reviews report for completeness/accuracy/depth. Returns `"APPROVED"` or specific improvement feedback. Temperature 0.0 for deterministic judgment.

**Routing** (`src/graph/router.py`): `should_continue()` routes back to planner if critique is not `"APPROVED"` and `iteration_count < max_iterations` (default 3).

**State** (`src/graph/state.py`): `ResearchState(TypedDict)` holds `topic`, `plan`, `search_results`, `report`, `critique`, `iteration_count`, and `chat_history`.

## Key design details

### DeepSeek reasoning_content workaround

`config.py` defines `ChatDeepSeekWithReasoning`, subclassing `ChatDeepSeek`. It overrides `_get_request_payload` to forward `reasoning_content` from `additional_kwargs` back to the API on subsequent turns. This is required for DeepSeek v4-flash thinking mode — the standard LangChain integration silently drops it.

### Lazy node imports to break circular dependency

`src/nodes/__init__.py` uses module-level `__getattr__` to lazily import node functions (`plan_research`, `run_search_agent`, `summarize`, `critique_report`). This breaks the circular dependency between `graph/` (which imports nodes) and `nodes/` (which reference graph state).

### Research loop design

The critic→planner feedback loop means the agent can discover gaps after seeing a full draft, then re-plan and re-search. Each iteration appends to `chat_history`, so the summarizer sees prior attempts. Max 3 iterations enforced in the router.

### Search agent early termination

The search agent tracks "useless rounds" — tool calls that return empty, error, or overly short results. After 2 consecutive useless rounds, it stops early instead of burning all 3 rounds. This logic is in `src/nodes/search_agent.py`.

### Prompts are externalized

All four system prompts live as plain strings in `src/prompts/` — no prompt templating library, just Python string constants. This keeps prompts editable without touching node logic.

### Memory (both in-memory only)

- Short-term: `MemorySaver` (LangGraph checkpointer) — thread-level conversation persistence, not durable.
- Long-term: `InMemoryStore` with a dummy embedding function — cross-session storage placeholder, not durable.
