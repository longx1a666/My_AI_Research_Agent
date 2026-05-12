"""网页内容抓取工具。"""

import re

import aiohttp
from bs4 import BeautifulSoup
from langchain.tools import tool
from langchain_text_splitters import RecursiveCharacterTextSplitter


def _clean_text(text: str) -> str:
    """清理抓取的文本：移除多余空白、脚本/样式残留。"""
    # 移除多余空白行
    text = re.sub(r"\n\s*\n", "\n\n", text)
    # 压缩多个空格
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


def _extract_main_content(soup: BeautifulSoup) -> str:
    """尝试从 HTML 中提取主体内容。"""
    # 移除脚本、样式、导航等
    for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
        tag.decompose()

    # 优先从 <article> 或 <main> 获取
    main = soup.find("article") or soup.find("main") or soup.find("body")
    if main:
        return main.get_text(separator="\n")
    return soup.get_text(separator="\n")


@tool
async def fetch_page(url: str, query: str = "") -> str:
    """抓取网页内容并提取与查询相关的文本。

    Args:
        url: 要抓取的网页 URL
        query: 可选，用于聚焦内容的相关性搜索关键词

    Returns:
        网页的主要内容（截断至 ~4000 字符）
    """
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                url,
                timeout=aiohttp.ClientTimeout(total=15),
                headers={
                    "User-Agent": (
                        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) "
                        "Chrome/120.0.0.0 Safari/537.36"
                    )
                },
            ) as resp:
                if resp.status != 200:
                    return f"抓取失败: HTTP {resp.status}"
                html = await resp.text()

        soup = BeautifulSoup(html, "lxml")
        title = soup.title.string if soup.title else "无标题"
        text = _extract_main_content(soup)
        text = _clean_text(text)

        # 如果文本太长，使用 splitter 截断
        if len(text) > 5000:
            splitter = RecursiveCharacterTextSplitter(
                chunk_size=4000,
                chunk_overlap=200,
                separators=["\n\n", "\n", "。", ".", " ", ""],
            )
            chunks = splitter.split_text(text)
            text = chunks[0] if chunks else text[:4000]

        if query and query.strip():
            # 简单相关度提示
            header = f"## {title}\nURL: {url}\n(搜索关键词: {query})\n\n"
        else:
            header = f"## {title}\nURL: {url}\n\n"

        return header + text[:4000]

    except aiohttp.ClientError as e:
        return f"网络请求错误: {str(e)}"
    except Exception as e:
        return f"抓取页面时出错: {str(e)}"
