"""ResearchState — LangGraph 共享状态的 TypedDict 定义。"""

import operator
from typing import Annotated, Any, TypedDict

from langchain.messages import AnyMessage


class ResearchState(TypedDict):
    """在研究流水线各节点间流转的共享状态。

    使用 `Annotated[..., operator.add]` 的字段表示追加语义
    （新值追加到已有列表，而非替换）。
    """

    # ── 对话历史（短时记忆）──────────────────────
    messages: Annotated[list[AnyMessage], operator.add]

    # ── 用户输入 ─────────────────────────────────
    research_topic: str

    # ── Planner 产物 ─────────────────────────────
    # [{"step": 1, "description": "...", "status": "pending|done"}]
    plan: list[dict[str, Any]]

    # ── SearchAgent 产物 ─────────────────────────
    search_results: Annotated[list[dict[str, Any]], operator.add]

    # ── Summarizer 产物 ──────────────────────────
    summary: str

    # ── Critic 产物 ──────────────────────────────
    critique: str

    # ── 循环控制 ─────────────────────────────────
    iteration_count: int

    # ── 最终输出 ─────────────────────────────────
    final_output: str

    # ── 长期记忆 ID ──────────────────────────────
    research_id: str
