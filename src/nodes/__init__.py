"""Nodes 模块 — 四个核心节点。

注意：节点函数延迟导入以避免与 graph 模块的循环依赖。
使用时请直接导入具体的节点模块：
    from src.nodes.planner import planner_node
    from src.nodes.search_agent import search_agent_node
    from src.nodes.summarizer import summarizer_node
    from src.nodes.critic import critic_node
"""

__all__ = ["planner_node", "search_agent_node", "summarizer_node", "critic_node"]


def __getattr__(name: str):
    """延迟加载节点函数。"""
    _imports = {
        "planner_node": "src.nodes.planner",
        "search_agent_node": "src.nodes.search_agent",
        "summarizer_node": "src.nodes.summarizer",
        "critic_node": "src.nodes.critic",
    }
    if name in _imports:
        import importlib
        mod = importlib.import_module(_imports[name])
        return getattr(mod, name)
    raise AttributeError(f"module 'src.nodes' has no attribute '{name}'")
