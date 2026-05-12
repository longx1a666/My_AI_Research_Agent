"""DuckDuckGo 网页搜索工具。"""

from langchain.tools import tool


@tool
def web_search(query: str, max_results: int = 5) -> str:
    """搜索网页，返回相关结果的标题、URL 和摘要。

    Args:
        query: 搜索关键词
        max_results: 返回的最大结果数，默认 5

    Returns:
        JSON 格式的搜索结果列表
    """
    try:
        try:
            from ddgs import DDGS
        except ImportError:
            from duckduckgo_search import DDGS

        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))

        if not results:
            return f'未找到与 "{query}" 相关的结果。'

        formatted = []
        for i, r in enumerate(results, 1):
            formatted.append(
                f"{i}. **{r.get('title', '无标题')}**\n"
                f"   URL: {r.get('href', 'N/A')}\n"
                f"   摘要: {r.get('body', '无摘要')}\n"
            )

        return "\n".join(formatted)
    except ImportError:
        return "错误: ddgs 包未安装。请运行: pip install ddgs"
    except Exception as e:
        return f"搜索时出错: {str(e)}"
