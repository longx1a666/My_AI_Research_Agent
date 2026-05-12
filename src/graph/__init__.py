"""Graph 模块 — StateGraph 定义、路由和构建。"""

from src.graph.state import ResearchState
from src.graph.router import should_continue

# build_graph 延迟导入以避免循环依赖
# 使用时请: from src.graph.builder import build_graph


def get_build_graph():
    """延迟导入 build_graph 以避免循环依赖。"""
    from src.graph.builder import build_graph
    return build_graph


__all__ = ["ResearchState", "should_continue", "get_build_graph"]
