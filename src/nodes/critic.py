"""Critic 节点 — 审查研究报告质量，决定是批准还是需要改进。"""

from typing import Any

from langchain.messages import HumanMessage, SystemMessage
from langgraph.runtime import Runtime

from config import create_model
from src.graph.state import ResearchState
from src.prompts.critic_prompt import CRITIC_SYSTEM_PROMPT


def critic_node(state: ResearchState, runtime: Runtime) -> dict[str, Any]:
    """审查研究报告并给出反馈。

    对照原始主题和研究计划检查报告质量。
    若满意则返回 "APPROVED"，否则返回具体改进建议。

    Args:
        state: 当前研究状态
        runtime: LangGraph 运行时上下文

    Returns:
        包含 critique、final_output（若批准）和 messages 的状态字典
    """
    model = create_model(temperature=0.0)  # critic 需要一致、可预测的判断

    topic = state.get("research_topic", "")
    summary = state.get("summary", "")
    plan = state.get("plan", [])

    messages = [
        SystemMessage(content=CRITIC_SYSTEM_PROMPT),
        HumanMessage(
            content=f"## 研究主题\n{topic}\n\n"
            f"## 研究计划\n{_format_plan(plan)}\n\n"
            f"## 研究报告\n{summary}\n\n"
            f"请审核以上报告。"
        ),
    ]

    response = model.invoke(messages)

    critique = response.content.strip()

    # 判断是否批准
    is_approved = critique.upper().startswith("APPROVED")

    result: dict[str, Any] = {
        "critique": "APPROVED" if is_approved else critique,
        "messages": [response],
    }

    # 若批准，将 summary 设为最终输出
    if is_approved:
        result["final_output"] = summary

    return result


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
