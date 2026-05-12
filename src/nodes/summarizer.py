"""Summarizer 节点 — 将所有搜索结果为研究主题综合为一份结构化报告。"""

from typing import Any

from langchain.messages import HumanMessage, SystemMessage
from langgraph.runtime import Runtime

from config import create_model
from src.graph.state import ResearchState
from src.prompts.summarizer_prompt import SUMMARIZER_SYSTEM_PROMPT


def summarizer_node(state: ResearchState, runtime: Runtime) -> dict[str, Any]:
    """将所有 search_results 综合为一份 Markdown 格式的研究报告。

    Args:
        state: 当前研究状态
        runtime: LangGraph 运行时上下文

    Returns:
        包含 summary 和 messages 的状态字典
    """
    model = create_model()

    topic = state.get("research_topic", "")
    search_results = state.get("search_results", [])
    plan = state.get("plan", [])

    # 构建搜索结果摘要
    results_text = _format_search_results(search_results, plan)

    messages = [
        SystemMessage(content=SUMMARIZER_SYSTEM_PROMPT),
        HumanMessage(
            content=f"## 研究主题\n{topic}\n\n"
            f"## 研究计划\n{_format_plan(plan)}\n\n"
            f"## 搜索结果\n{results_text}\n\n"
            f"请根据以上信息撰写一份全面的研究报告。"
        ),
    ]

    response = model.invoke(messages)

    return {
        "summary": response.content,
        "messages": [response],
    }


def _format_plan(plan: list[dict[str, Any]]) -> str:
    """格式化计划为可读文本。"""
    if not plan:
        return "（无计划）"
    lines = []
    for step in plan:
        num = step.get("step_number", "?")
        desc = step.get("description", "")
        status = step.get("status", "pending")
        lines.append(f"  Step {num} [{status}]: {desc}")
    return "\n".join(lines)


def _format_search_results(
    results: list[dict[str, Any]], plan: list[dict[str, Any]]
) -> str:
    """格式化搜索结果为可读文本。"""
    if not results:
        return "（无搜索结果）"

    # 按步骤分组
    by_step: dict[int, list[dict]] = {}
    for r in results:
        sn = r.get("step_number", 0)
        if sn not in by_step:
            by_step[sn] = []
        by_step[sn].append(r)

    formatted = []
    for step_num in sorted(by_step.keys()):
        step_results = by_step[step_num]
        formatted.append(f"### Step {step_num} 的搜索结果\n")
        for r in step_results:
            formatted.append(r.get("content", ""))
            formatted.append("\n---\n")

    return "\n".join(formatted)
