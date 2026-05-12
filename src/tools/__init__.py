"""Tools 模块。"""

from src.tools.web_search import web_search
from src.tools.web_scraper import fetch_page
from src.tools.registry import get_tools

__all__ = ["web_search", "fetch_page", "get_tools"]
