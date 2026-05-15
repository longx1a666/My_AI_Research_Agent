"""AI Research Agent — 基于 LangGraph 的多步骤 AI 研究助手。

直接运行即可进入交互模式：
    python main.py

也可以单次研究：
    python main.py "什么是量子计算？"
"""

import argparse
import asyncio
import uuid
import sys
from datetime import datetime
from pathlib import Path
from typing import Any
import markdown

# Windows 终端默认使用 GBK 编码，无法输出 emoji，强制使用 UTF-8
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from config import get_config, Config
from src.graph.builder import build_graph
from src.memory.long_term import create_store, save_research

# ── 会话聊天记录 ──────────────────────────────────
_session_history: list[dict[str, Any]] = []


def parse_args() -> argparse.Namespace:
    """解析命令行参数。"""
    parser = argparse.ArgumentParser(
        description="AI Research Agent — 基于 LangGraph 的多步骤 AI 研究助手",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python main.py                        # 交互模式（默认）
  python main.py "什么是 LangGraph？"   # 单次研究
  python main.py --list                 # 列出历史研究
  python main.py --save report.md       # 交互模式并指定导出路径
        """,
    )
    parser.add_argument(
        "topic",
        nargs="?",
        help="要研究的主题（不提供则进入交互模式）",
    )
    parser.add_argument(
        "--list", "-l",
        action="store_true",
        help="列出所有已保存的研究报告",
    )
    parser.add_argument(
        "--save", "-s",
        type=str,
        default=None,
        metavar="PATH",
        help="研究完成后自动保存聊天记录到指定文件",
    )
    return parser.parse_args()


def _build_report_header(topic: str, content: str, research_id: str) -> str:
    """构建单条研究的报告块。"""
    return f"""## {topic}

> 研究 ID: `{research_id}` | 时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

{content}

---
"""


CHAT_HISTORY_DIR = Path("chat_history")


def _md_to_html(md_content: str, topic: str, research_id: str) -> str:
    """将 Markdown 研究报告转换为独立 HTML5 文档。"""
    from html import escape as html_escape

    body_html = markdown.markdown(md_content, extensions=["extra"])
    safe_topic = html_escape(topic)
    safe_id = html_escape(research_id)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{safe_topic}</title>
<style>
    body {{
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
        line-height: 1.6;
        max-width: 900px;
        margin: 0 auto;
        padding: 2rem;
        color: #333;
        background: #fff;
    }}
    h1 {{ border-bottom: 2px solid #eee; padding-bottom: 0.3em; }}
    h2 {{ border-bottom: 1px solid #eee; padding-bottom: 0.2em; }}
    code {{ background: #f4f4f4; padding: 0.2em 0.4em; border-radius: 3px; font-size: 0.9em; }}
    pre {{ background: #f4f4f4; padding: 1em; border-radius: 5px; overflow-x: auto; }}
    pre code {{ background: none; padding: 0; }}
    blockquote {{ border-left: 4px solid #ddd; margin: 0; padding-left: 1em; color: #666; }}
    table {{ border-collapse: collapse; width: 100%; }}
    th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
    th {{ background: #f4f4f4; }}
    .metadata {{ color: #888; font-size: 0.9em; margin-bottom: 2rem; }}
</style>
</head>
<body>
<div class="metadata">
    <p>研究 ID: <code>{safe_id}</code> | 日期: {now_str}</p>
</div>
{body_html}
</body>
</html>"""


def _save_as_md(topic: str, content: str, research_id: str, filename: str) -> Path:
    """保存 Markdown 文件到 chat_history。返回文件路径。"""
    CHAT_HISTORY_DIR.mkdir(parents=True, exist_ok=True)
    filepath = (CHAT_HISTORY_DIR / filename).with_suffix(".md")
    filepath.write_text(
        _build_report_header(topic, content, research_id),
        encoding="utf-8",
    )
    return filepath


def _save_as_html(topic: str, content: str, research_id: str, filename: str) -> Path:
    """保存 HTML 文件到 chat_history。返回文件路径。"""
    CHAT_HISTORY_DIR.mkdir(parents=True, exist_ok=True)
    html_content = _md_to_html(content, topic, research_id)
    filepath = (CHAT_HISTORY_DIR / filename).with_suffix(".html")
    filepath.write_text(html_content, encoding="utf-8")
    return filepath


def _auto_save_to_chat_history(topic: str, content: str, research_id: str) -> None:
    """自动将单篇研究报告保存到 chat_history 文件夹（默认 Markdown）。"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{timestamp}_{research_id}"
    filepath = _save_as_md(topic, content, research_id, filename)
    print(f"📄 报告已自动保存: {filepath.resolve()}")


def _save_report(
    topic: str, content: str, research_id: str,
    format_choice: str, filename: str = "",
) -> None:
    """按用户选择的格式和文件名保存研究报告。

    Args:
        format_choice: "1"=md, "2"=html, "3"=两者, "4"=跳过
        filename: 不含扩展名的文件名（空则自动生成）
    """
    if not filename:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{timestamp}_{research_id}"

    # 去掉用户可能误输入的扩展名
    if "." in filename:
        filename = filename.rsplit(".", 1)[0]

    if format_choice == "4":
        print("⏭ 跳过保存。")
        return

    if format_choice in ("1", "3"):
        filepath = _save_as_md(topic, content, research_id, filename)
        print(f"📄 Markdown 已保存: {filepath.resolve()}")

    if format_choice in ("2", "3"):
        filepath = _save_as_html(topic, content, research_id, filename)
        print(f"📄 HTML 已保存: {filepath.resolve()}")

    if format_choice not in ("1", "2", "3", "4"):
        print(f"⚠ 无效选项 '{format_choice}'，回退为 Markdown 格式。")
        filepath = _save_as_md(topic, content, research_id, filename)
        print(f"📄 Markdown 已保存: {filepath.resolve()}")


def _prompt_save_format(topic: str, content: str, research_id: str) -> None:
    """研究完成后询问用户保存格式和文件名。"""
    print(f"\n{'─' * 40}")

    try:
        fmt = input(
            "保存格式？ (1) Markdown (2) HTML (3) 两者都保存 (4) 不保存\n> "
        ).strip()
    except (KeyboardInterrupt, EOFError):
        print("\n⏭ 跳过保存。")
        return

    if fmt == "4":
        print("⏭ 跳过保存。")
        return

    try:
        fname = input("文件名？ (不含扩展名，回车使用默认名称)\n> ").strip()
    except (KeyboardInterrupt, EOFError):
        fname = ""

    _save_report(topic, content, research_id, fmt, fname)


def export_history(filepath: str) -> None:
    """将会话聊天记录导出为 Markdown 文件。"""
    global _session_history

    if not _session_history:
        print("⚠ 当前会话没有研究记录可导出。")
        return

    path = Path(filepath)
    lines = [
        f"# AI Research Agent — 会话记录",
        f"",
        f"> 导出时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"> 共 {len(_session_history)} 条研究",
        f"",
        "---",
        "",
    ]

    for entry in _session_history:
        lines.append(_build_report_header(
            entry["topic"],
            entry["content"],
            entry["research_id"],
        ))

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")

    abs_path = path.resolve()
    print(f"💾 聊天记录已导出到: {abs_path}")


async def run_research(topic: str, config: Config) -> tuple[str, str]:
    """运行一次完整的研究流水线。

    Args:
        topic: 研究主题
        config: 全局配置

    Returns:
        (report_markdown: str, research_id: str)
    """
    print(f"\n{'='*60}")
    print(f"🔬 开始研究: {topic}")
    print(f"{'='*60}")

    graph = build_graph()
    research_id = uuid.uuid4().hex[:12]

    initial_state = {
        "research_topic": topic,
        "research_id": research_id,
        "iteration_count": 0,
        "plan": [],
        "search_results": [],
        "summary": "",
        "critique": "",
        "final_output": "",
    }

    thread_config = {"configurable": {"thread_id": research_id}}

    print("📋 规划研究步骤...")
    async for event in graph.astream(initial_state, thread_config):
        node_name = list(event.keys())[0]
        node_data = event[node_name]

        if node_name == "planner":
            plan = node_data.get("plan", [])
            print(f"  ✓ 规划了 {len(plan)} 个步骤:")
            for step in plan:
                print(f"    {step.get('step_number')}. {step.get('description')}")
        elif node_name == "search_agent":
            results = node_data.get("search_results", [])
            print(f"  ✓ 收集了 {len(results)} 条搜索结果")
        elif node_name == "summarizer":
            print("  ✓ 已生成研究报告")
        elif node_name == "critic":
            critique = node_data.get("critique", "")
            if critique.strip().upper() == "APPROVED":
                print("  ✓ 审核通过！")
            else:
                print(f"  ⚠ 审核反馈: {critique[:100]}...")
                print("  ↻ 返回重新规划...")

    full_state = await graph.aget_state(thread_config)
    if full_state and full_state.values:
        final_output = full_state.values.get("final_output", "")
        summary = full_state.values.get("summary", "")
        result = final_output or summary

        if result:
            _print_report(result, research_id)

            # 记录到会话历史
            _session_history.append({
                "topic": topic,
                "content": result,
                "research_id": research_id,
                "timestamp": datetime.now().isoformat(),
            })

            # 保存到长期记忆
            try:
                store = create_store()
                save_research(store, research_id, topic, result)
                print(f"💾 研究报告已保存 (ID: {research_id})")
            except Exception as e:
                print(f"⚠ 保存到长期记忆失败: {e}")

            return result, research_id
        else:
            print("\n⚠ 研究未生成最终报告。")
            return "", research_id
    else:
        print("\n⚠ 研究流水线未完成。")
        return "", research_id


def _print_report(content: str, research_id: str) -> None:
    """打印最终研究报告。"""
    print(f"\n{'='*60}")
    print(f"📄 最终研究报告 (ID: {research_id})")
    print(f"{'='*60}\n")
    print(content)
    print(f"\n{'='*60}")


async def interactive_mode(config: Config, auto_save_path: str | None = None) -> None:
    """交互模式：持续接受用户输入的研究主题。

    支持的命令:
      /save <路径>  — 导出聊天记录到文件
      /list         — 列出本次会话的研究
      /quit, /exit  — 退出
    """
    _print_welcome()

    while True:
        try:
            topic = input("\n📋 你想要研究什么问题？\n> ").strip()

            if not topic:
                continue

            # 处理内置命令
            lowered = topic.lower()
            if lowered in ("quit", "exit", "q", "/quit", "/exit"):
                _prompt_save_before_exit(auto_save_path)
                print("👋 再见！")
                break

            if lowered in ("/list", "/history"):
                _print_session_summary()
                continue

            if lowered.startswith("/save"):
                parts = topic.split(maxsplit=1)
                filepath = parts[1] if len(parts) > 1 else _default_save_path()
                export_history(filepath)
                continue

            if lowered == "/help" or lowered == "help":
                _print_help()
                continue

            # 执行研究
            result, research_id = await run_research(topic, config)
            if result:
                _prompt_save_format(topic, result, research_id)

        except KeyboardInterrupt:
            print("\n")
            _prompt_save_before_exit(auto_save_path)
            print("👋 再见！")
            break
        except Exception as e:
            print(f"❌ 错误: {e}")

    # 退出前自动保存（如果指定了路径）
    if auto_save_path and _session_history:
        export_history(auto_save_path)


def _print_welcome() -> None:
    """打印欢迎信息。"""
    print(r"""
╔══════════════════════════════════════════════════════╗
║        🔬  AI Research Agent                       ║
║        基于 LangGraph 的多步骤 AI 研究助手           ║
║                                                    ║
║  输入研究主题即可开始                                ║
║  输入 /save <路径> 导出聊天记录                      ║
║  输入 /help 查看帮助                                 ║
║  输入 /quit 退出                                    ║
╚══════════════════════════════════════════════════════╝
""")


def _print_help() -> None:
    """打印帮助信息。"""
    print("""
📖 可用命令:
  <任意文本>       开始研究该主题
  /save <文件路径>  将会话记录导出为 Markdown 文件
  /list 或 /history 查看本次会话的研究列表
  /help            显示此帮助
  /quit 或 /exit   退出（退出前会提示保存）
""")


def _print_session_summary() -> None:
    """打印本次会话的研究摘要。"""
    global _session_history
    if not _session_history:
        print("📭 本次会话还没有研究记录。")
        return

    print(f"\n📋 本次会话共 {len(_session_history)} 条研究:")
    print("-" * 40)
    for i, entry in enumerate(_session_history, 1):
        print(f"  {i}. [{entry['research_id']}] {entry['topic']}")


def _prompt_save_before_exit(auto_save_path: str | None = None) -> None:
    """退出前提示用户保存。"""
    global _session_history
    if not _session_history:
        return

    if auto_save_path:
        export_history(auto_save_path)
        return

    try:
        choice = input(f"\n💡 本次会话有 {len(_session_history)} 条研究记录，是否保存？\n   输入文件路径保存 | 直接回车跳过\n> ").strip()
        if choice:
            export_history(choice)
    except (KeyboardInterrupt, EOFError):
        pass


def _default_save_path() -> str:
    """生成默认保存路径。"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"research_history_{timestamp}.md"


def list_researches() -> None:
    """列出已保存的历史研究报告。"""
    try:
        from src.memory.long_term import load_research
        store = create_store()
        items = load_research(store)
        if not items:
            print("没有已保存的研究报告。")
            return
        print(f"\n已保存的研究报告 ({len(items)} 条):")
        print("-" * 40)
        for item in items:
            topic = item.get("value", {}).get("topic", "未知主题")
            rid = item.get("key", "?")
            print(f"  [{rid}] {topic[:60]}")
    except Exception as e:
        print(f"获取研究报告列表失败: {e}")


async def main() -> None:
    """主入口。"""
    args = parse_args()
    config = get_config()

    # --list 列出已保存报告
    if args.list:
        list_researches()
        return

    # 指定了主题 → 单次研究模式
    if args.topic:
        result, research_id = await run_research(args.topic, config)
        if result:
            _auto_save_to_chat_history(args.topic, result, research_id)
            if args.save:
                export_history(args.save)
        return

    # 默认：交互模式
    await interactive_mode(config, auto_save_path=args.save)


if __name__ == "__main__":
    asyncio.run(main())
