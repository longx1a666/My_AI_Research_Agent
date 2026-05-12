"""Prompts 模块。"""

from src.prompts.planner_prompt import PLANNER_SYSTEM_PROMPT
from src.prompts.search_prompt import SEARCH_SYSTEM_PROMPT
from src.prompts.summarizer_prompt import SUMMARIZER_SYSTEM_PROMPT
from src.prompts.critic_prompt import CRITIC_SYSTEM_PROMPT

__all__ = [
    "PLANNER_SYSTEM_PROMPT",
    "SEARCH_SYSTEM_PROMPT",
    "SUMMARIZER_SYSTEM_PROMPT",
    "CRITIC_SYSTEM_PROMPT",
]
