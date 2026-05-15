"""配置模块 — 从 .env 加载环境变量，提供全局配置对象。"""

import os
from dataclasses import dataclass, field
from typing import Any

from dotenv import load_dotenv
from langchain_core.language_models import LanguageModelInput
from langchain_core.messages import AIMessage, BaseMessage

load_dotenv()


@dataclass(frozen=True)
class Config:
    """AI Research Agent 全局配置。"""

    # ── LLM ──────────────────────────────────────────
    model_name: str = "deepseek-v4-flash"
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


def _create_reasoning_model_class():
    """延迟创建 ChatDeepSeekWithReasoning 类，确保 ChatDeepSeek 已导入。"""
    from langchain_deepseek import ChatDeepSeek

    class ChatDeepSeekWithReasoning(ChatDeepSeek):
        """扩展 ChatDeepSeek，自动在 thinking 模式下传递 reasoning_content。

        DeepSeek v4-flash 的 thinking 模式要求每次请求时，
        之前 assistant 回复中的 reasoning_content 必须原样传回 API。
        LangChain 默认的 _convert_message_to_dict 不会将
        additional_kwargs 中的 reasoning_content 写入消息字典，
        因此需要在此处手动注入。
        """

        def _get_request_payload(
            self,
            input_: LanguageModelInput,
            *,
            stop: list[str] | None = None,
            **kwargs: Any,
        ) -> dict:
            payload = super()._get_request_payload(input_, stop=stop, **kwargs)

            # 获取原始消息列表（BaseMessage 对象）
            raw_messages: list[BaseMessage] = (
                input_ if isinstance(input_, list) else [input_]
            )

            # 将 reasoning_content 从 additional_kwargs 注入到消息字典中
            for raw_msg, msg_dict in zip(raw_messages, payload["messages"]):
                if (
                    isinstance(raw_msg, AIMessage)
                    and msg_dict.get("role") == "assistant"
                ):
                    rc = raw_msg.additional_kwargs.get("reasoning_content")
                    if rc is not None:
                        msg_dict["reasoning_content"] = rc

            return payload

    return ChatDeepSeekWithReasoning


def create_model(temperature: float | None = None):
    """创建 DeepSeek 聊天模型实例。

    使用 ChatDeepSeekWithReasoning 确保在 thinking 模式下
    能正确传递 reasoning_content。

    Args:
        temperature: 模型温度，默认使用全局配置中的值

    Returns:
        ChatDeepSeekWithReasoning 实例
    """
    from langchain_deepseek import ChatDeepSeek

    ChatDeepSeekWithReasoning = _create_reasoning_model_class()
    config = get_config()
    return ChatDeepSeekWithReasoning(
        model=config.model_name,
        temperature=temperature if temperature is not None else config.model_temperature,
        api_key=config.api_key,
    )
