"""Search Agent 节点 — 对每个计划步骤执行信息搜索和收集。

使用 ReAct 风格的 tool-calling 循环：
LLM 决定是调用工具还是返回最终答案。
"""

from typing import Any

from langchain.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langgraph.runtime import Runtime

from config import create_model
from src.graph.state import ResearchState
from src.prompts.search_prompt import SEARCH_SYSTEM_PROMPT
from src.tools.registry import get_tools

# 每个步骤最大的工具调用轮数
_MAX_TOOL_ROUNDS = 3


def search_agent_node(state: ResearchState, runtime: Runtime) -> dict[str, Any]:
    """对计划中每个待处理步骤执行搜索。

    对每个步骤运行一个 ReAct 循环：
    - LLM 决定调用哪些工具
    - 执行工具并将结果反馈给 LLM
    - 当 LLM 返回最终答案时停止

    Args:
        state: 当前研究状态
        runtime: LangGraph 运行时上下文

    Returns:
        包含 search_results 和更新后 plan 的状态字典
    """
    model = create_model()
    tools = get_tools()
    tools_by_name = {tool.name: tool for tool in tools}
    model_with_tools = model.bind_tools(tools)

    plan = state.get("plan", [])
    topic = state.get("research_topic", "")
    all_messages: list = []
    all_results: list[dict[str, Any]] = []
    updated_plan = []

    # 按 step_number 排序
    sorted_steps = sorted(plan, key=lambda s: s.get("step_number", 0))

    for step in sorted_steps:
        step_num = step.get("step_number", "?")
        description = step.get("description", "无描述")
        status = step.get("status", "pending")

        # 跳过已完成的步骤
        if status == "done":
            updated_plan.append(step)
            continue

        # 构建步骤专用消息
        step_messages = [
            SystemMessage(content=SEARCH_SYSTEM_PROMPT),
            HumanMessage(
                content=f"## 研究主题\n{topic}\n\n"
                f"## 当前步骤 (Step {step_num})\n{description}\n\n"
                f"请搜索并收集与此步骤相关的信息。"
            ),
        ]

        # ReAct 循环
        round_count = 0
        while round_count < _MAX_TOOL_ROUNDS:
            round_count += 1
            response = model_with_tools.invoke(step_messages)
            step_messages.append(response)

            # 检查是否有 tool calls
            if not response.tool_calls:
                # LLM 返回最终答案
                all_results.append({
                    "step_number": step_num,
                    "description": description,
                    "content": response.content,
                })
                break

            # 执行工具调用
            for tool_call in response.tool_calls:
                tool_name = tool_call.get("name", "")
                tool_args = tool_call.get("args", {})
                tool = tools_by_name.get(tool_name)

                if tool:
                    try:
                        # invoke() 同时支持同步和异步工具
                        observation = tool.invoke(tool_args)
                    except Exception as e:
                        observation = f"工具执行错误: {str(e)}"
                else:
                    observation = f"未找到工具: {tool_name}"

                step_messages.append(
                    ToolMessage(content=str(observation), tool_call_id=tool_call["id"])
                )

        # 如果达到最大轮数仍无最终答案
        if round_count >= _MAX_TOOL_ROUNDS and not all_results:
            all_results.append({
                "step_number": step_num,
                "description": description,
                "content": "搜索未完成（达到最大轮数限制）。",
            })

        # 标记步骤为完成
        updated_plan.append({**step, "status": "done"})
        all_messages.extend(step_messages)

    return {
        "search_results": all_results,
        "plan": updated_plan,
        "messages": all_messages,
    }
