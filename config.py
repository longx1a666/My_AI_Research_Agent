"""配置模块 — 从 .env 加载环境变量，提供全局配置对象。"""

import os
from dataclasses import dataclass, field
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Config:
    """AI Research Agent 全局配置。"""

    # ── LLM ──────────────────────────────────────────
    model_name: str = "deepseek-chat"
    model_temperature: float = 0.0
    max_tokens: int = 4096
    api_key: str = field(default_factory=lambda: os.getenv("DEEPSEEK_API_KEY", ""))

    # ── Research Agent ───────────────────────────────
    max_iterations: int = 3
    max_search_results_per_step: int = 5

    # ── Search ───────────────────────────────────────
    search_provider: str = "duckduckgo"  # duckduckgo | tavily | brave
    tavily_api_key: str = field(default_factory=lambda: os.getenv("TAVILY_API_KEY", ""))
    brave_api_key: str = field(default_factory=lambda: os.getenv("BRAVE_API_KEY", ""))

    # ── Memory ───────────────────────────────────────
    long_term_memory_enabled: bool = True

    def validate(self) -> None:
        """验证必要配置是否存在。"""
        if not self.api_key:
            raise ValueError("DEEPSEEK_API_KEY 未在 .env 中设置")


_config: Config | None = None


def get_config() -> Config:
    """获取全局配置单例。"""
    global _config
    if _config is None:
        _config = Config()
        _config.validate()
    return _config


def create_model(temperature: float | None = None):
    """创建 DeepSeek 聊天模型实例。

    使用直接导入而非 init_chat_model，确保在缺少依赖时
    能尽早给出清晰的错误提示。

    Args:
        temperature: 模型温度，默认使用全局配置中的值

    Returns:
        ChatDeepSeek 实例
    """
    from langchain_deepseek import ChatDeepSeek

    config = get_config()
    return ChatDeepSeek(
        model=config.model_name,
        temperature=temperature if temperature is not None else config.model_temperature,
        api_key=config.api_key,
    )
