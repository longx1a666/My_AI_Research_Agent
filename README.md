# 🔬 AI Research Agent

<p align="center">
  <strong>基于 LangGraph + LangChain 的多步骤 AI 研究助手</strong>
</p>

<p align="center">
  <em>自动规划、搜索、总结、审核——像研究员一样深度探索任何主题</em>
</p>

---

## 📖 简介

AI Research Agent 是一个基于 [LangGraph](https://github.com/langchain-ai/langgraph) 构建的智能研究助手。你只需提供一个研究主题，它会自动：

1. **规划** — 将主题分解为 3~5 个具体研究步骤
2. **搜索** — 对每个步骤执行网页搜索和内容抓取
3. **总结** — 将所有信息综合为一份结构化研究报告
4. **审核** — 自我审查报告质量，发现缺口自动返回重新研究

整个过程形成闭环，确保最终输出的报告**完整、有深度、有引用来源**。

---

## 🏗️ 架构

```mermaid
flowchart TD
    START((开始)) --> planner[🧠 Planner<br/>规划研究步骤]
    planner --> search[🔍 Search Agent<br/>搜索 + 抓取网页]
    search --> summarize[📝 Summarizer<br/>综合为研究报告]
    summarize --> critic[✅ Critic<br/>审核报告质量]
    critic -->|通过| END((输出报告))
    critic -->|有缺口| planner
```

### 四个核心节点

| 节点 | 职责 | 核心技术 |
|---|---|---|
| **Planner** | 分析主题，分解为 3~5 个可执行的研究步骤 | 结构化 JSON 输出 |
| **Search Agent** | 对每个步骤执行 ReAct 循环：搜索 → 抓取 → 再搜索 | Tool Calling + ReAct |
| **Summarizer** | 将所有搜索结果综合为 Markdown 研究报告 | 长文本摘要 |
| **Critic** | 审核报告的完整性、准确性、深度 | 自我反思 |

### 关键设计

- **多步推理循环**: Critic 发现缺口 → 返回 Planner 重新规划 → 再搜索 → 再总结，最多 3 轮
- **Tool Calling**: Search Agent 可调用 `web_search`（网页搜索）和 `fetch_page`（内容抓取）两个工具
- **双重记忆**: 短期记忆（`MemorySaver`，线程级对话） + 长期记忆（`InMemoryStore`，跨会话研究存储）

---

## 🚀 快速开始

### 前置要求

- Python 3.10+
- DeepSeek API Key（[获取地址](https://platform.deepseek.com/)）

### 安装

```bash
# 1. 克隆项目
git clone <your-repo-url>
cd ai_research_agent

# 2. 创建虚拟环境
python -m venv venv
venv\Scripts\activate     # Windows
# 或 source venv/bin/activate  # macOS/Linux

# 3. 安装依赖
pip install -r requirements.txt

# 4. 配置 API Key
# 编辑 .env 文件，填入你的 DeepSeek API Key
echo DEEPSEEK_API_KEY=sk-your-key-here > .env
```

### 运行

```bash
# 交互模式（推荐）
python main.py

# 单次研究
python main.py "量子计算的最新进展"

# 交互模式 + 自动保存聊天记录
python main.py --save report.md
```

---

## 📂 项目结构

```
ai_research_agent/
├── .vscode/
│   └── settings.json              # VS Code Python 解释器配置
├── src/
│   ├── graph/                     # LangGraph 核心
│   │   ├── state.py               # ResearchState 状态定义
│   │   ├── builder.py             # 图构建器（组装节点 + 边）
│   │   └── router.py              # 条件路由逻辑
│   │
│   ├── nodes/                     # 四个核心节点
│   │   ├── planner.py             # 规划节点：主题 → 研究步骤
│   │   ├── search_agent.py        # 搜索节点：ReAct 工具调用循环
│   │   ├── summarizer.py          # 总结节点：搜索结果 → 研究报告
│   │   └── critic.py              # 审核节点：质量审查 + 循环决策
│   │
│   ├── tools/                     # Agent 工具集
│   │   ├── web_search.py          # DuckDuckGo 网页搜索
│   │   ├── web_scraper.py         # 网页内容抓取
│   │   └── registry.py            # 工具注册表
│   │
│   ├── memory/                    # 记忆管理
│   │   ├── short_term.py          # 短期记忆（MemorySaver）
│   │   └── long_term.py           # 长期记忆（InMemoryStore）
│   │
│   └── prompts/                   # 提示词模板
│       ├── planner_prompt.py      # 规划师系统提示
│       ├── search_prompt.py       # 搜索 Agent 系统提示
│       ├── summarizer_prompt.py   # 总结员系统提示
│       └── critic_prompt.py       # 审核员系统提示
│
├── tests/                         # 单元测试
│   ├── test_planner.py
│   ├── test_search_agent.py
│   ├── test_summarizer.py
│   └── test_critic.py
│
├── main.py                        # 入口文件
├── config.py                      # 全局配置
├── requirements.txt               # 依赖列表
└── .env                           # API 密钥（不入库）
```

---

## 💡 使用示例

### 交互模式

```
╔══════════════════════════════════════════════════════════╗
║            🔬  AI Research Agent                        ║
║            基于 LangGraph 的多步骤 AI 研究助手           ║
║                                                         ║
║  输入研究主题即可开始                                    ║
║  输入 /save 文件名 导出聊天记录                          ║
║  输入 /help 查看帮助                                     ║
║  输入 /quit 退出                                         ║
╚══════════════════════════════════════════════════════════╝

📋 你想要研究什么问题？
> LangGraph 和 CrewAI 的对比

============================================================
🔬 开始研究: LangGraph 和 CrewAI 的对比
============================================================
📋 规划研究步骤...
  ✓ 规划了 4 个步骤:
    1. 搜索 LangGraph 的核心特性、架构和设计理念
    2. 搜索 CrewAI 的核心特性、架构和设计理念
    3. 搜索两者的对比分析和社区评价
    4. 查找实际使用场景和案例
  ✓ 收集了 12 条搜索结果
  ✓ 已生成研究报告
  ✓ 审核通过！
============================================================
📄 最终研究报告
============================================================
### 1. 执行摘要
LangGraph 和 CrewAI 都是 LLM Agent 框架，但设计理念...
...
```

### 交互命令

| 命令 | 说明 |
|---|---|
| `任意文本` | 输入你想研究的主题，回车即开始 |
| `/save 文件名` | 将会话记录导出为 Markdown 文件 |
| `/list` 或 `/history` | 查看本次会话已经做了哪些研究 |
| `/help` | 显示帮助信息 |
| `/quit` 或 `/exit` | 退出（会提示是否保存记录） |

### 💾 如何保存聊天记录

有三种方式保存你的研究记录：

**方式一：输入 `/save` 命令（随时保存）**

```
📋 你想要研究什么问题？
> /save 我的研究.md
💾 聊天记录已导出到: C:\Users\xlx\projects\ai_research_agent\我的研究.md

📋 你想要研究什么问题？
> /save output/量子计算报告.md
💾 聊天记录已导出到: C:\...\output\量子计算报告.md
```

> 路径可以使用相对路径（如 `report.md`）、子文件夹（如 `output/报告.md`）或绝对路径。如果文件夹不存在会自动创建。

**方式二：退出时自动提示**

当你按 `Ctrl+C` 或输入 `/quit` 退出时，程序会自动检查是否有研究记录：

```
💡 本次会话有 3 条研究记录，是否保存？
   输入文件路径保存 | 直接回车跳过
> session_report.md
💾 聊天记录已导出到: C:\...\session_report.md
👋 再见！
```

> 直接按回车则不保存，直接退出。

**方式三：启动时指定保存路径**

```bash
python main.py --save report.md
```

这样退出时会自动保存到指定文件，不再询问。

**保存的文件格式**

导出的 Markdown 文件结构：

```markdown
# AI Research Agent — 会话记录

> 导出时间: 2026-05-12 20:30:00
> 共 3 条研究

---

## 量子计算的最新进展
> 研究 ID: a1b2c3d4e5f6 | 时间: 2026-05-12 20:15:00
（完整研究报告内容...）

---

## LangGraph 和 CrewAI 的对比
> 研究 ID: a2b3c4d5e6f7 | 时间: 2026-05-12 20:25:00
（完整研究报告内容...）
```

### 命令行模式

```bash
# 快速研究
python main.py "什么是深度学习？"

# 列出所有历史研究
python main.py --list

# 研究完成后自动保存
python main.py "GPU 和 TPU 的区别" --save output/report.md
```

---

## ⚙️ 配置

编辑 `config.py` 或 `.env` 文件：

```python
# .env
DEEPSEEK_API_KEY=sk-your-key-here     # DeepSeek API 密钥

# 可选配置（在 config.py 中修改）
model_name: str = "deepseek-chat"      # 模型名称
model_temperature: float = 0.0         # 温度（0=确定性输出）
max_iterations: int = 3                # 研究最大迭代轮数
search_provider: str = "duckduckgo"   # 搜索引擎
```

---

## 🧪 运行测试

```bash
pytest tests/ -v
```

---

## 🔧 技术栈

| 组件 | 技术 |
|---|---|
| Agent 框架 | LangGraph 1.2+ |
| LLM | DeepSeek (via langchain-deepseek) |
| Agent 工具 | DuckDuckGo 搜索 + aiohttp 网页抓取 |
| 短期记忆 | LangGraph MemorySaver |
| 长期记忆 | LangGraph InMemoryStore |
| 数据模型 | Pydantic 2+ |
| 测试 | pytest |

---

## 🗺️ 路线图

- [x] 四节点研究流水线（Planner → Search → Summarize → Critic）
- [x] ReAct 风格 Tool Calling
- [x] 双重记忆（短期 + 长期）
- [x] 交互式 CLI + 聊天记录导出
- [ ] 支持更多搜索引擎（Tavily、Brave）
- [ ] 并行执行多个搜索步骤
- [ ] 流式输出（Streaming）
- [ ] Web UI
- [ ] Docker 部署
- [ ] LangSmith 可观测性集成

---

## 📄 许可证

MIT License

---

<p align="center">
  Built with ❤️ using <a href="https://github.com/langchain-ai/langgraph">LangGraph</a>
</p>
