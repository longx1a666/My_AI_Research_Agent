"""条件路由逻辑 — 根据 critic 输出决定是否继续循环。"""

from typing import Literal

from langgraph.graph import END

from config import get_config
from src.graph.state import ResearchState

_config = get_config()


def should_continue(state: ResearchState) -> Literal["planner", END]:
    """在 critic 节点之后决定路由。

    - 若 critique == "APPROVED" → 结束流水线
    - 若 iteration_count >= max_iterations → 强制结束
    - 否则 → 返回 planner 重新规划（附 critique 作为反馈）

    Args:
        state: 当前研究状态

    Returns:
        "planner" 以继续循环，或 END 以结束
    """
    critique = state.get("critique", "")
    iteration = state.get("iteration_count", 0)

    if critique.strip().upper() == "APPROVED":
        return END

    if iteration >= _config.max_iterations:
        return END

    return "planner"
