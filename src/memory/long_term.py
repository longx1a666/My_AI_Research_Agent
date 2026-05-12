"""长时记忆 — 基于 LangGraph InMemoryStore 的跨会话知识持久化。"""

from typing import Any

from langgraph.store.memory import InMemoryStore


def create_store() -> InMemoryStore:
    """创建长期记忆存储。

    使用 InMemoryStore 进行开发，
    生产环境可替换为持久化存储后端。

    Returns:
        配置了嵌入索引的 InMemoryStore 实例
    """
    # 简单的嵌入函数（生产环境应使用真实 embedding model）
    def _embed(texts: list[str]) -> list[list[float]]:
        return [[0.0] * 4 for _ in texts]

    return InMemoryStore(index={"embed": _embed, "dims": 4})


def save_research(
    store: InMemoryStore,
    research_id: str,
    topic: str,
    summary: str,
    metadata: dict[str, Any] | None = None,
) -> None:
    """保存一份已批准的研究报告到长期记忆中。

    Args:
        store: InMemoryStore 实例
        research_id: 唯一研究 ID
        topic: 研究主题
        summary: 最终研究报告
        metadata: 额外的元数据（计划、来源等）
    """
    namespace = ("research_reports",)
    store.put(
        namespace,
        research_id,
        {
            "topic": topic,
            "summary": summary,
            "metadata": metadata or {},
        },
    )


def load_research(
    store: InMemoryStore, research_id: str | None = None, topic_query: str | None = None
) -> list[dict[str, Any]]:
    """从长期记忆中检索研究报告。

    Args:
        store: InMemoryStore 实例
        research_id: 按 ID 检索特定报告（可选）
        topic_query: 按主题语义搜索（可选）

    Returns:
        匹配的研究报告列表
    """
    namespace = ("research_reports",)

    if research_id:
        item = store.get(namespace, research_id)
        return [{"key": research_id, "value": item.value}] if item else []

    if topic_query:
        items = store.search(namespace, query=topic_query)
        return [{"key": item.key, "value": item.value} for item in items]

    # 列出所有研究（仅开发环境有用）
    items = store.search(namespace)
    return [{"key": item.key, "value": item.value} for item in items]
