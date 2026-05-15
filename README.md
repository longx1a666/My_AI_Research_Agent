# AI Research Agent

基于 LangGraph + DeepSeek 的多步骤 AI 研究助手。输入一个研究主题，自动完成规划、搜索、总结、审核的闭环研究流水线。

## 架构

```
START → planner → search_agent → summarizer → critic
          ↑                                      |
          └──── (critique feedback) ─────────────┘
                                                   → END
```

| 节点 | 职责 |
|---|---|
| **Planner** | 将主题分解为 3-5 个具体研究步骤（JSON）。循环时融入 critic 反馈重新规划 |
| **Search Agent** | 对每个步骤执行 ReAct 工具调用（最多 3 轮）。多步骤通过 `asyncio.gather` + `Semaphore(3)` 并行执行，连续 2 轮无效结果自动止损 |
| **Summarizer** | 综合所有搜索结果，生成结构化 Markdown 报告 |
| **Critic** | 审核报告完整性/准确性/深度。通过则输出报告，否则返回 planner 继续迭代（最多 3 轮） |

## 快速开始

### 安装

```bash
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
```

### 配置

在项目根目录创建 `.env` 文件：

```
DEEPSEEK_API_KEY=sk-your-key-here
```

可选配置（编辑 `config.py`）：

| 配置项 | 默认值 | 说明 |
|---|---|---|
| `model_name` | `deepseek-v4-flash` | 模型 |
| `model_temperature` | `0.0` | 温度 |
| `max_iterations` | `3` | 研究最大循环轮数 |
| `search_provider` | `duckduckgo` | 搜索引擎（duckduckgo/tavily/brave） |

### 运行

```bash
# 交互模式
python main.py

# 单次研究
python main.py "你的研究主题"

# 交互模式 + 退出时自动保存聊天记录
python main.py --save report.md

# 列出历史研究
python main.py --list
```

### 研究完成后的保存选项

研究完成后会提示选择保存格式：

```
保存格式？ (1) Markdown (2) HTML (3) 两者都保存 (4) 不保存
> 1
文件名？ (不含扩展名，回车使用默认名称)
>
```

研究记录也会自动保存到长期记忆存储。

### 交互命令

| 命令 | 说明 |
|---|---|
| `/save <路径>` | 导出当前会话的研究记录到 Markdown 文件 |
| `/list` / `/history` | 查看本次会话的研究列表 |
| `/help` | 帮助信息 |
| `/quit` / `/exit` | 退出 |

## 项目结构

```
ai_research_agent/
├── src/
│   ├── graph/                      # LangGraph 核心
│   │   ├── state.py                # ResearchState 定义
│   │   ├── builder.py              # 图构建与编译
│   │   └── router.py               # critic → planner/END 条件路由
│   ├── nodes/                      # 四个图节点
│   │   ├── planner.py              # 规划节点
│   │   ├── search_agent.py         # 搜索节点（ReAct + 并行）
│   │   ├── summarizer.py           # 总结节点
│   │   └── critic.py               # 审核节点
│   ├── tools/                      # Agent 工具
│   │   ├── web_search.py           # DuckDuckGo 搜索
│   │   ├── web_scraper.py          # 网页抓取
│   │   └── registry.py             # 工具注册表
│   ├── memory/                     # 记忆
│   │   ├── short_term.py           # MemorySaver
│   │   └── long_term.py            # InMemoryStore
│   └── prompts/                    # 系统提示词
│       ├── planner_prompt.py
│       ├── search_prompt.py
│       ├── summarizer_prompt.py
│       └── critic_prompt.py
├── tests/                          # 测试
├── chat_history/                   # 导出的研究报告（gitignore）
├── main.py                         # 入口
├── config.py                       # 配置 + ChatDeepSeekWithReasoning
├── test_reasoning.py               # reasoning_content 回传测试
├── requirements.txt
├── .env                            # API 密钥（gitignore）
└── CLAUDE.md                       # 项目说明（供 Claude Code 使用）
```

## 关键技术设计

**DeepSeek thinking 模式兼容** — `ChatDeepSeekWithReasoning`（`config.py`）继承 `ChatDeepSeek`，覆写 `_get_request_payload` 将 `reasoning_content` 从 `additional_kwargs` 回传给 API。这是 LangChain 默认集成未做的。

**搜索并行执行** — Search Agent 使用 `asyncio.gather` 并发执行所有待处理步骤，`Semaphore(3)` 控制并发上限，避免 API 限速。

**研究循环** — Critic 发现缺口时返回 Planner 重新规划，每次迭代将历史消息追加到 `messages`。Router 在 `max_iterations` 后强制结束。

**无效轮次止损** — 搜索工具返回空/错误/过短结果连续 2 轮时提前结束该步骤，不浪费 API 调用。

**懒加载节点** — `src/nodes/__init__.py` 通过模块级 `__getattr__` 延迟导入节点函数，打破 `graph/` 与 `nodes/` 之间的循环依赖。

## 测试

```bash
pytest tests/ -v
python test_reasoning.py
```

## 技术栈

| 组件 | 技术 |
|---|---|
| Agent 框架 | LangGraph 1.2+ |
| LLM | DeepSeek v4-flash（langchain-deepseek） |
| 搜索 | DuckDuckGo / Tavily / Brave |
| 抓取 | aiohttp + BeautifulSoup |
| 记忆 | MemorySaver + InMemoryStore |
| 测试 | pytest |

## 许可证

MIT
