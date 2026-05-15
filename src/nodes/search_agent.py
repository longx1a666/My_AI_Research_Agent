"""Search Agent 节点 — 对每个计划步骤并行执行信息搜索和收集。

每个步骤独立运行 ReAct 风格的 tool-calling 循环，
多个步骤通过 asyncio.gather 并发执行，用 Semaphore 限制并发数。
"""

import asyncio
import re
from typing import Any

from langchain.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langgraph.runtime import Runtime

from config import create_model
from src.graph.state import ResearchState
from src.prompts.search_prompt import SEARCH_SYSTEM_PROMPT
from src.tools.registry import get_tools

_MAX_TOOL_ROUNDS = 3
_MAX_USELESS_ROUNDS = 2
_MAX_CONCURRENT_STEPS = 3

_USELESS_PATTERNS = [
    r"^未找到与.*相关的结果",
    r"^搜索时出错",
    r"^错误:",
    r"^抓取失败:",
    r"^网络请求错误:",
    r"^抓取页面时出错:",
]


def _is_useless_observation(obs: str) -> bool:
    """判断工具返回结果是否无效（空搜索、错误等）。"""
    if not obs or len(obs.strip()) < 20:
        return True
    for pattern in _USELESS_PATTERNS:
        if re.match(pattern, obs.strip()):
            return True
    return False


async def _search_single_step(
    step: dict[str, Any],
    topic: str,
    semaphore: asyncio.Semaphore,
) -> dict[str, Any]:
    """对单个研究步骤执行 ReAct 搜索循环。

    每个步骤创建独立的 model 实例，避免并发调用时的状态冲突。
    """
    step_num = step.get("step_number", "?")
    description = step.get("description", "无描述")

    async with semaphore:
        model = create_model()
        tools = get_tools()
        tools_by_name = {tool.name: tool for tool in tools}
        model_with_tools = model.bind_tools(tools)

        step_messages = [
            SystemMessage(content=SEARCH_SYSTEM_PROMPT),
            HumanMessage(
                content=f"## 研究主题\n{topic}\n\n"
                f"## 当前步骤 (Step {step_num})\n{description}\n\n"
                f"请搜索并收集与此步骤相关的信息。"
            ),
        ]

        round_count = 0
        useless_rounds = 0

        while round_count < _MAX_TOOL_ROUNDS:
            round_count += 1
            response = await model_with_tools.ainvoke(step_messages)
            step_messages.append(response)

            if not response.tool_calls:
                return {
                    "step_number": step_num,
                    "description": description,
                    "content": response.content,
                }

            round_useless = True
            for tool_call in response.tool_calls:
                tool_name = tool_call.get("name", "")
                tool_args = tool_call.get("args", {})
                tool = tools_by_name.get(tool_name)

                if tool:
                    try:
                        observation = await tool.ainvoke(tool_args)
                    except Exception as e:
                        observation = f"工具执行错误: {str(e)}"
                else:
                    observation = f"未找到工具: {tool_name}"

                obs_str = str(observation)
                step_messages.append(
                    ToolMessage(content=obs_str, tool_call_id=tool_call["id"])
                )

                if not _is_useless_observation(obs_str):
                    round_useless = False

            if round_useless:
                useless_rounds += 1
                if useless_rounds >= _MAX_USELESS_ROUNDS:
                    return {
                        "step_number": step_num,
                        "description": description,
                        "content": (
                            "此步骤经多轮搜索未获取到有效数据。"
                            "可能原因：目标时间段的数据尚未公开、信息不存在于公开网络中，"
                            "或搜索关键词无法匹配到相关结果。"
                        ),
                    }
            else:
                useless_rounds = 0

        return {
            "step_number": step_num,
            "description": description,
            "content": "搜索未完成（达到最大轮数限制）。",
        }


async def search_agent_node(
    state: ResearchState, runtime: Runtime
) -> dict[str, Any]:
    """对计划中每个待处理步骤并行执行搜索。

    通过 Semaphore 控制并发上限（默认 3），避免触发 API 速率限制。

    Args:
        state: 当前研究状态
        runtime: LangGraph 运行时上下文

    Returns:
        包含 search_results 和更新后 plan 的状态字典
    """
    plan = state.get("plan", [])
    topic = state.get("research_topic", "")

    sorted_steps = sorted(plan, key=lambda s: s.get("step_number", 0))
    pending_steps = [s for s in sorted_steps if s.get("status") != "done"]
    done_steps = [s for s in sorted_steps if s.get("status") == "done"]

    if not pending_steps:
        return {"search_results": [], "plan": done_steps}

    semaphore = asyncio.Semaphore(_MAX_CONCURRENT_STEPS)

    tasks = [
        _search_single_step(step, topic, semaphore)
        for step in pending_steps
    ]
    new_results = list(await asyncio.gather(*tasks))

    updated_plan = list(done_steps)
    for step in pending_steps:
        updated_plan.append({**step, "status": "done"})

    return {
        "search_results": new_results,
        "plan": updated_plan,
    }
