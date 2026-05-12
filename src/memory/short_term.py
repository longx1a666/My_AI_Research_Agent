"""短时记忆 — 基于 LangGraph MemorySaver 的线程级状态持久化。"""

from langgraph.checkpoint.memory import MemorySaver


def create_checkpointer() -> MemorySaver:
    """创建短期记忆检查点保存器。

    在开发环境中使用 MemorySaver（内存存储），
    生产环境可替换为 SqliteSaver 或 PostgresSaver。

    Returns:
        MemorySaver 实例
    """
    return MemorySaver()
