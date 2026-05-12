"""工具注册表 — 收集所有可用工具。"""

from langchain.tools import BaseTool

from src.tools.web_search import web_search
from src.tools.web_scraper import fetch_page


def get_tools() -> list[BaseTool]:
    """返回 research agent 可用的所有工具列表。

    Returns:
        工具列表
    """
    return [web_search, fetch_page]
