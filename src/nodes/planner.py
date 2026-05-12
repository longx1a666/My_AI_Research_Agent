"""Planner 节点 — 将研究主题分解为可操作的研究步骤。"""

import json
from typing import Any

from langchain.messages import HumanMessage, SystemMessage
from langgraph.runtime import Runtime

from config import create_model
from src.graph.state import ResearchState
from src.prompts.planner_prompt import PLANNER_SYSTEM_PROMPT


def planner_node(state: ResearchState, runtime: Runtime) -> dict[str, Any]:
    """分析研究主题和 critique 反馈，生成/更新研究计划。

    Args:
        state: 当前研究状态
        runtime: LangGraph 运行时上下文

    Returns:
        包含更新后 plan 和 iteration_count 的状态字典
    """
    model = create_model()

    topic = state.get("research_topic", "")
    critique = state.get("critique", "")
    current_plan = state.get("plan", [])
    iteration = state.get("iteration_count", 0)

    # 构建提示
    if critique and critique.strip().upper() != "APPROVED":
        # 这是循环迭代 — 带有 critique 反馈
        user_message = f"""\
## 研究主题
{topic}

## 之前的研究审核反馈
{critique}

## 已完成的步骤
{json.dumps([s for s in current_plan if s.get('status') == 'done'], ensure_ascii=False, indent=2)}

请根据以上反馈，规划新的研究步骤以填补指出的缺口。
"""
    else:
        # 首次规划
        user_message = f"## 研究主题\n{topic}"

    messages = [
        SystemMessage(content=PLANNER_SYSTEM_PROMPT),
        HumanMessage(content=user_message),
    ]

    response = model.invoke(messages)
    plan = _parse_plan(response.content)

    # 更新迭代计数
    new_iteration = iteration + 1

    return {
        "plan": plan,
        "iteration_count": new_iteration,
        "messages": [response],
    }


def _parse_plan(content: str) -> list[dict[str, Any]]:
    """从 LLM 响应中解析研究计划。

    支持 JSON 代码块和纯 JSON 两种格式。
    """
    # 尝试提取 JSON 代码块
    content = content.strip()
    if "```json" in content:
        start = content.index("```json") + 7
        end = content.index("```", start)
        content = content[start:end].strip()
    elif "```" in content:
        start = content.index("```") + 3
        end = content.index("```", start)
        content = content[start:end].strip()

    try:
        data = json.loads(content)
        steps = data.get("steps", data) if isinstance(data, dict) else data
    except json.JSONDecodeError:
        # 回退：将纯文本作为单个步骤
        return [{"step_number": 1, "description": content[:500], "status": "pending"}]

    # 规范化
    result = []
    for i, step in enumerate(steps, 1):
        if isinstance(step, str):
            result.append({"step_number": i, "description": step, "status": "pending"})
        elif isinstance(step, dict):
            result.append({
                "step_number": step.get("step_number", i),
                "description": step.get("description", str(step)),
                "status": step.get("status", "pending"),
            })

    return result if result else [{"step_number": 1, "description": "深入研究该主题", "status": "pending"}]
