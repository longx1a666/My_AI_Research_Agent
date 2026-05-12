"""Graph 构建器 — 组装完整的 AI Research Agent StateGraph。"""

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from src.graph.state import ResearchState
from src.graph.router import should_continue
from src.nodes.planner import planner_node
from src.nodes.search_agent import search_agent_node
from src.nodes.summarizer import summarizer_node
from src.nodes.critic import critic_node
from src.memory.short_term import create_checkpointer


def build_graph() -> CompiledStateGraph:
    """构建并编译 AI Research Agent 的 StateGraph。

    图结构：

        START → planner → search_agent → summarizer → critic
                     ↑                                      │
                     └──────── (critique feedback) ─────────┘
                                                            ↓
                                                          END

    Returns:
        已编译的 CompiledStateGraph，可直接调用 invoke()
    """
    # ── 创建 StateGraph ─────────────────────────────────
    builder = StateGraph(ResearchState)

    # ── 注册节点 ────────────────────────────────────────
    builder.add_node("planner", planner_node)
    builder.add_node("search_agent", search_agent_node)
    builder.add_node("summarizer", summarizer_node)
    builder.add_node("critic", critic_node)

    # ── 添加边 ──────────────────────────────────────────
    # START → planner
    builder.add_edge(START, "planner")

    # planner → search_agent
    builder.add_edge("planner", "search_agent")

    # search_agent → summarizer
    builder.add_edge("search_agent", "summarizer")

    # summarizer → critic
    builder.add_edge("summarizer", "critic")

    # critic → [planner | END]（条件路由）
    builder.add_conditional_edges(
        "critic",
        should_continue,
        {
            "planner": "planner",
            END: END,
        },
    )

    # ── 编译（带 checkpointer 实现短时记忆）─────────────
    checkpointer = create_checkpointer()
    graph = builder.compile(checkpointer=checkpointer)

    return graph
