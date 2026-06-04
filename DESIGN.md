# AI 每日总结生成器 - Phase 1 功能设计文档

> 文档版本：v1.0
> 对应阶段：Phase 1（脚本级 MVP）
> 编写目的：基于已实现代码，从架构、模块、数据流、错误处理等维度建立完整认知地图

---

## 一、全局视图：项目是干什么的，怎么跑起来的

### 1.1 核心业务与价值

一句话描述：**基于用户输入的今日事件列表，调用 LLM（大语言模型）生成结构化的每日总结。**

核心价值：
- 降低用户手动撰写日报/总结的时间成本
- 利用 AI 结构化能力，将零散事件提炼为 summary、achievements、improvements、tomorrow_focus 四个维度
- 输出严格 JSON，方便后续程序化处理（Phase 2 将存入数据库、渲染为网页）

### 1.2 用户角色

| 角色 | 描述 |
|------|------|
| 终端用户 | 通过命令行输入事件，查看生成的日总结 |

### 1.3 项目边界

```
用户输入（CLI）
    |
    v
Prompt 构建（prompts.py）
    |
    v
LLM API 调用（llm_client.py）
    |
    v
JSON 解析与校验（utils.py + summarizer.py）
    |
    v
结构化输出（CLI 打印 / 文件保存）
```

**外部依赖：**
- DeepSeek API（OpenAI 兼容接口）
- 无需数据库、无需 Web 服务器、无需缓存

### 1.4 本地运行步骤

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 配置环境变量（已内置 .env）
# OPENAI_API_KEY=sk-xxx
# OPENAI_BASE_URL=https://api.deepseek.com/v1
# DEFAULT_MODEL=deepseek-chat

# 3. 交互模式运行
python cli.py

# 4. 命令行模式运行
python cli.py --json '[{"title":"写代码"}]' --output result.json
```

### 1.5 环境管理

| 环境 | 管理方式 | 说明 |
|------|---------|------|
| 本地开发 | `.env` 文件 + python-dotenv | 开发时自动加载 |
| 测试 | 环境变量覆盖 | 测试时通过 `patch` mock API 调用 |
| 生产 | 容器环境变量 | Phase 5 将通过 Docker 注入 |

---

## 二、项目骨架：技术栈与目录结构

### 2.1 技术栈

| 层级 | 技术选择 | 说明 |
|------|---------|------|
| 语言 | Python 3.9+ | 使用 `list[dict]` 类型注解，需 3.9+ |
| LLM SDK | `openai>=1.0.0` | OpenAI 官方 SDK，兼容所有 OpenAI 格式接口 |
| 环境管理 | `python-dotenv` | 自动加载 `.env` 文件到环境变量 |
| API 提供商 | DeepSeek | 性价比高，接口兼容 /v1/chat/completions |

### 2.2 目录结构

```
Summary/
├── .env                  # 环境变量（API Key，不提交 git）
├── .env.example          # 环境变量模板（提交 git）
├── .gitignore            # 排除 .env、__pycache__ 等
├── requirements.txt      # 依赖清单
├── cli.py                # CLI 入口：参数解析、交互、结果展示
├── llm_client.py         # LLM 调用封装：客户端初始化、重试逻辑
├── prompts.py            # Prompt 模板：system prompt + user message 构建
├── summarizer.py         # 总结编排：整合 prompt -> LLM -> JSON 解析 -> 校验
├── utils.py              # 辅助函数：JSON 容错解析、事件输入交互
├── test_phase1.py        # 单元测试：各模块独立测试
└── test_e2e.py           # 端到端测试：mock LLM，验证完整链路
```

### 2.3 模块职责划分

| 文件 | 职责 | 设计原则 |
|------|------|---------|
| `cli.py` | 用户界面层 | 只负责输入输出，不触碰业务逻辑 |
| `llm_client.py` | 外部服务网关 | 封装 API 调用细节，处理超时/重试 |
| `prompts.py` | 提示词工程 | 集中管理 prompt，便于迭代调优 |
| `summarizer.py` | 业务编排层 | 串联各模块，定义数据契约 |
| `utils.py` | 工具函数库 | 纯函数，无副作用，可独立测试 |

---

## 三、通信管道：用户与 LLM 如何连接

### 3.1 数据流全景

```
用户输入
  |
  |--(交互模式)--> cli.py input_events() --> utils.py _input_events_manual()/_input_events_json()
  |
  |--(命令行模式)--> cli.py --json/--file --> cli.py _normalize_events()
  |
  v
事件列表 list[dict]
  |
  v
prompts.py build_messages(events)
  |
  +-- system prompt（角色定义 + JSON Schema 约束）
  +-- user message（事件格式化）
  |
  v
llm_client.py call_llm(messages)
  |
  +-- 读取 .env 获取 API Key 和 Base URL
  +-- OpenAI client.chat.completions.create()
  +-- 重试机制（网络超时、5xx/429）
  |
  v
原始响应字符串（JSON 或夹杂额外文本）
  |
  v
utils.py safe_parse_json(raw_response)
  |
  +-- 策略1: 直接 json.loads()
  +-- 策略2: 去除 ```json 代码块标记
  +-- 策略3: 从文本中提取 { ... } 对象
  |
  v
解析后的 dict
  |
  v
summarizer.py generate_summary()
  |
  +-- 字段存在性校验
  +-- 字段类型标准化（_ensure_list）
  +-- 附加 _raw 调试信息
  |
  v
结果输出（CLI 打印 / JSON 文件保存）
```

### 3.2 Prompt 设计详解

**System Prompt（prompts.py:5-16）：**

```python
SYSTEM_PROMPT = """你是一个专业的每日总结助手..."""
```

设计要点：
- **角色锚定**：明确"每日总结助手"身份，让模型进入特定思维模式
- **输出契约**：明确定义 JSON 的四个字段及类型约束
- **防污染指令**：
  - "仅输出 JSON，不要附加任何解释" → 防止模型在 JSON 前后加废话
  - "不要输出 markdown 代码块标记" → 防止模型输出 ```json
  - "确保输出是合法的 JSON 格式" → 强化格式意识

**User Message（prompts.py:19-25）：**

```python
def build_user_message(events: list[dict]) -> str:
    lines = ["以下是我今天的事件列表，请帮我生成日总结：", ""]
    for e in events:
        line = f"- 时间：{e.get('time','')}  标题：{e.get('title','')}  状态：{e.get('status','')}  备注：{e.get('note','')}"
        lines.append(line)
    return "\n".join(lines)
```

设计要点：
- **任务重申**：开头明确指令"请帮我生成日总结"
- **结构化输入**：每条事件统一为 `时间 | 标题 | 状态 | 备注` 格式，便于模型理解
- **容错读取**：使用 `.get()` 提供空字符串默认值，即使字段缺失也能正常渲染

---

## 四、模块详细设计

### 4.1 cli.py - CLI 入口层

**职责边界：** 唯一与用户直接交互的模块，不负责任何业务逻辑。

**运行模式：**

| 模式 | 触发方式 | 适用场景 |
|------|---------|---------|
| 交互模式 | `python cli.py`（无参数） | 用户手动逐条输入事件 |
| JSON 参数模式 | `--json '[{...}]'` | 脚本调用、自动化测试 |
| 文件模式 | `--file events.json` | 批量处理、持续集成 |

**参数设计：**

```python
parser.add_argument("--json", "-j", type=str)      # 直接传入 JSON 字符串
parser.add_argument("--file", "-f", type=str)      # 从文件读取
parser.add_argument("--model", "-m", type=str)     # 覆盖默认模型
parser.add_argument("--output", "-o", type=str)    # 保存结果到文件
```

**异常处理策略：**

```python
try:
    result = generate_summary(events, model=args.model)
except ValueError as e:        # 输入/解析层错误（可预期）
    print(f"输入或解析错误：{e}")
    sys.exit(1)
except Exception as e:         # 网络/API/未知错误（不可预期）
    print(f"生成失败：{e}")
    if os.getenv("DEBUG"):     # 调试模式才打印堆栈
        traceback.print_exc()
    sys.exit(1)
```

设计意图：
- 区分可预期错误（友好提示）与不可预期错误（简洁输出）
- `DEBUG` 环境变量控制堆栈输出，避免普通用户看到技术细节

---

### 4.2 llm_client.py - LLM 网关层

**职责边界：** 封装所有与 LLM API 的交互细节，对外暴露单一函数 `call_llm()`。

**客户端初始化（llm_client.py:11-24）：**

```python
def get_client() -> OpenAI:
    api_key = os.getenv("OPENAI_API_KEY")
    base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")

    if not api_key:
        print("错误：未找到 OPENAI_API_KEY...")  # 友好提示
        sys.exit(1)

    return OpenAI(api_key=api_key, base_url=base_url)
```

设计要点：
- **统一 Key 管理**：不硬编码 API Key，强制从环境变量读取
- **Base URL 可配置**：通过环境变量切换不同提供商（OpenAI / DeepSeek / 智谱）
- **缺失即退出**：Key 缺失时打印操作指引，而非抛出晦涩异常

**重试机制（llm_client.py:46-71）：**

```python
for attempt in range(max_retries + 1):
    try:
        response = client.chat.completions.create(...)
        content = response.choices[0].message.content
        if not content or not content.strip():
            raise ValueError("API 返回了空内容")
        return content.strip()

    except (APITimeoutError, APIConnectionError) as e:
        # 网络问题：始终重试
        if attempt < max_retries:
            print(f"网络超时，正在重试...")
            continue
        raise

    except APIError as e:
        # API 层问题：只对可恢复错误重试
        if attempt < max_retries and e.status_code in (429, 500, 502, 503, 504):
            print(f"API 错误 ({e.status_code})，正在重试...")
            continue
        raise
```

重试策略矩阵：

| 异常类型 | HTTP 状态码 | 是否重试 | 原因 |
|---------|------------|---------|------|
| `APITimeoutError` | - | 是 | 网络临时波动 |
| `APIConnectionError` | - | 是 | DNS/网络问题 |
| `APIError` | 429 | 是 | 限流，稍后重试 |
| `APIError` | 500/502/503/504 | 是 | 服务端临时故障 |
| `APIError` | 400/401/403/404 | 否 | 请求参数/权限错误，重试无用 |
| `ValueError`（空内容） | - | 否 | API 返回异常，不重试避免浪费 token |

---

### 4.3 prompts.py - 提示词工程层

**职责边界：** 集中管理所有 prompt 模板，便于后续迭代调优（如 Phase 2 增加多语言支持）。

**System Prompt 演进思路：**

当前 Phase 1 采用"强约束"策略：
- 明确字段定义
- 明确输出格式（纯 JSON）
- 明确禁止行为（不加解释、不用 markdown）

后续 Phase 可扩展方向：
- 多语言：`SYSTEM_PROMPT_ZH`、`SYSTEM_PROMPT_EN`
- 自定义模板：将 prompt 改为 Jinja2 模板，支持用户自定义（Phase 4）
- Few-shot 示例：在 system prompt 中加入 1-2 个示例，提升输出稳定性

---

### 4.4 summarizer.py - 业务编排层

**职责边界：** 定义 Phase 1 的核心业务逻辑——从事件到总结的转换。

**数据契约：**

```python
# 输入：事件列表
events: list[dict]  # 每个 dict 含 time, title, status, note

# 输出：结构化总结
result: dict {
    "summary": str,           # 一句话概括
    "achievements": list[str], # 主要成就
    "improvements": list[str], # 可改进之处
    "tomorrow_focus": list[str], # 明日重点
    "_raw": str,              # 原始 LLM 响应（调试用）
}
```

**防御性编程：**

```python
# 1. 空输入防御
if not events:
    raise ValueError("事件列表不能为空")

# 2. 字段存在性校验
required_fields = ["summary", "achievements", "improvements", "tomorrow_focus"]
for field in required_fields:
    if field not in result:
        raise ValueError(f"LLM 返回的 JSON 缺少必要字段：{field}")

# 3. 字段类型标准化（防止 LLM 返回单字符串而非数组）
def _ensure_list(value) -> list:
    if isinstance(value, list):
        return value
    if value is None:
        return []
    return [value]
```

设计意图：
- **尽早失败**：空输入在业务层拦截，避免浪费 API 调用
- **契约校验**：即使 LLM 输出格式正确，也要验证字段完整性
- **类型容错**：LLM 有时会返回 `"achievements": "完成了一项任务"`（字符串），需要自动包裹为列表

---

### 4.5 utils.py - 工具函数层

**职责边界：** 纯工具函数，无副作用，可独立测试。

#### 4.5.1 JSON 安全解析（三层容错）

```python
def safe_parse_json(text: str, max_retries: int = 2) -> dict:
    strategies = [
        _parse_direct,          # 策略1: 直接解析
        _parse_strip_markdown,  # 策略2: 去除 markdown 代码块
        _parse_extract_json,    # 策略3: 从文本中提取 JSON 对象
    ]
```

三种策略的适用场景：

| 策略 | LLM 输出示例 | 触发条件 |
|------|------------|---------|
| `_parse_direct` | `{"summary":"..."}` | 理想情况 |
| `_parse_strip_markdown` | ````json\n{"summary":"..."}\n```` | 模型加 markdown 标记 |
| `_parse_extract_json` | `好的，这是总结：\n{"summary":"..."}\n希望有用！` | 模型在 JSON 前后加了解释 |

**正则提取策略的关键实现：**

```python
def _parse_extract_json(text: str) -> Any:
    match = re.search(r"\{[\s\S]*\}", text)
    # \{ 匹配左花括号
    # [\s\S]* 匹配任意字符（包括换行）
    # \} 匹配右花括号
```

注意：这里用的是贪婪匹配，但由于 JSON 对象内部不会再有最外层级别的花括号，所以能正确匹配。

#### 4.5.2 事件输入交互

```python
def input_events() -> list[dict]:
    try:
        choice = input("请输入选项 (1/2)：").strip()
    except EOFError:
        print("\n检测到非交互式环境，请使用命令行参数传入事件。")
        return []
```

`EOFError` 防护：当程序通过管道（pipe）运行而非终端交互时，`input()` 会抛出 `EOFError`。此处理确保程序优雅降级。

---

## 五、错误处理与健壮性设计

### 5.1 错误分类与处理矩阵

| 错误场景 | 发生位置 | 处理方式 | 用户可见信息 |
|---------|---------|---------|------------|
| `.env` 缺失 / API Key 为空 | `llm_client.get_client()` | `sys.exit(1)` + 操作指引 | "错误：未找到 OPENAI_API_KEY..." |
| 网络超时 | `llm_client.call_llm()` | 自动重试 2 次，最终抛出 | "网络超时，正在重试 (1/2)..." |
| API 返回空内容 | `llm_client.call_llm()` | 抛出 ValueError | 外层捕获为"生成失败" |
| LLM 返回非 JSON | `utils.safe_parse_json()` | 3 种策略逐一尝试 | 打印原始响应后报错 |
| JSON 缺少字段 | `summarizer.generate_summary()` | 抛出 ValueError | "LLM 返回的 JSON 缺少必要字段" |
| 空事件列表 | `summarizer.generate_summary()` | 抛出 ValueError | "事件列表不能为空" |
| JSON 参数格式错误 | `cli.load_events_from_args()` | `sys.exit(1)` | "JSON 解析错误：..." |
| 文件未找到 | `cli.load_events_from_args()` | `sys.exit(1)` | "文件未找到：..." |
| 非交互环境输入 | `utils.input_events()` | 返回空列表 | "检测到非交互式环境..." |

### 5.2 设计原则

1. **分层处理**：底层（llm_client）处理网络/API 异常，中层（summarizer）处理数据契约异常，顶层（cli）处理用户交互异常
2. **可恢复则重试**：网络类错误自动重试；逻辑类错误直接报错
3. **不泄露敏感信息**：API Key 错误只提示"未找到"，不暴露具体值；非 DEBUG 模式不打印堆栈
4. **友好指引**：配置类错误附带操作步骤（复制 .env.example → 填写 → 重运行）

---

## 六、测试策略

### 6.1 测试分层

```
test_phase1.py          # 单元测试（模块级）
  ├── test_build_messages          # Prompt 构建
  ├── test_safe_parse_json_direct  # 直接解析
  ├── test_safe_parse_json_with_markdown  # markdown 容错
  ├── test_safe_parse_json_extract      # 提取容错
  ├── test_safe_parse_json_empty        # 空输入异常
  ├── test_normalize_events             # 数据标准化
  └── test_summarizer_validation        # 字段类型保证

test_e2e.py             # 端到端测试（链路级）
  ├── test_e2e_full_pipeline      # 完整链路
  ├── test_e2e_with_markdown_response  # markdown 场景
  ├── test_e2e_with_extra_text         # 额外文本场景
  └── test_e2e_empty_events            # 空输入场景
```

### 6.2 Mock 策略

端到端测试使用 `unittest.mock.patch` 替换 `summarizer.call_llm`：

```python
from unittest.mock import patch

def mock_llm_response(*args, **kwargs):
    return json.dumps({...})

with patch("summarizer.call_llm", side_effect=mock_llm_response):
    result = generate_summary(events)
```

优势：
- **零成本**：不消耗任何 API token
- **可控**：可精确构造边界场景（markdown、额外文本）
- **快速**：无需等待网络往返

---

## 七、配置管理

### 7.1 环境变量清单

| 变量名 | 默认值 | 必填 | 说明 |
|-------|--------|------|------|
| `OPENAI_API_KEY` | - | 是 | API 密钥 |
| `OPENAI_BASE_URL` | `https://api.openai.com/v1` | 否 | API 基础 URL |
| `DEFAULT_MODEL` | `gpt-4o-mini` | 否 | 默认模型名称 |
| `DEBUG` | - | 否 | 调试模式（打印堆栈） |

### 7.2 安全策略

- `.env` 文件已加入 `.gitignore`，不会提交到版本控制
- `.env.example` 作为模板提交，不包含真实密钥
- 密钥仅通过环境变量传递，代码中不硬编码

---

## 八、扩展预留（为后续 Phase 奠基）

### 8.1 Phase 2（Web MVP）扩展点

| 当前实现 | Phase 2 扩展 |
|---------|-------------|
| `cli.py` 命令行交互 | 拆分为 FastAPI `main.py` + 前端表单 |
| `summarizer.generate_summary()` | 支持 `stream=True`，返回 SSE 流 |
| `prompts.py` | 增加 `build_messages(events, lang)` 多语言支持 |
| 结果打印到控制台 | 存入 MySQL（SQLAlchemy ORM） |

### 8.2 Phase 3（滴答清单集成）扩展点

| 当前实现 | Phase 3 扩展 |
|---------|-------------|
| `utils.input_events()` | 增加 `fetch_from_ticktick()` 数据源 |
| `cli.py` | 增加 `--ticktick-sync` 参数 |
| 新增模块 | `ticktick_mcp.py` - MCP 客户端封装 |

### 8.3 Phase 4（体验升级）扩展点

| 当前实现 | Phase 4 扩展 |
|---------|-------------|
| `prompts.py` 固定模板 | 替换为 Jinja2 模板引擎 |
| CLI 手动触发 | Celery 定时任务 `auto_summarize.s()` |
| 结果打印 | 邮件/Webhook 推送渠道适配器 |

### 8.4 Phase 5（生产就绪）扩展点

| 当前实现 | Phase 5 扩展 |
|---------|-------------|
| 无认证 | JWT + passlib 用户系统 |
| 无限制 | Redis 限流计数器 |
| 直接运行 | Docker Compose 编排 |
| 无监控 | Sentry 错误追踪 + `/health` 健康检查 |

---

## 九、关键代码索引

| 功能 | 文件 | 行号范围 |
|------|------|---------|
| 入口与参数解析 | `cli.py` | 140-185 |
| 交互式事件输入 | `utils.py` | 73-95 |
| Prompt 构建 | `prompts.py` | 19-33 |
| LLM 调用与重试 | `llm_client.py` | 27-73 |
| JSON 三层容错解析 | `utils.py` | 9-70 |
| 总结编排与校验 | `summarizer.py` | 12-52 |
| 数据标准化 | `cli.py` | 123-137 |
| 单元测试 | `test_phase1.py` | 全文 |
| 端到端测试 | `test_e2e.py` | 全文 |

---

## 附录：核心时序图

```
用户          cli.py       summarizer    prompts    llm_client    DeepSeek API
 |              |              |            |            |              |
 |--输入事件-->|              |            |            |              |
 |              |--events---->|            |            |              |
 |              |              |--events-->|            |              |
 |              |              |            |--构建msg-->|              |
 |              |              |            |--返回msg-->|              |
 |              |              |--调用LLM---------------->|              |
 |              |              |            |            |--HTTP请求--->|
 |              |              |            |            |<--JSON响应---|
 |              |              |<--原始文本---------------|              |
 |              |              |--调用解析-------------->|              |
 |              |              |            |            |              |
 |              |              |--解析JSON-------------->|              |
 |              |              |            |            |              |
 |              |<--结果dict--|            |            |              |
 |<--打印结果---|              |            |            |              |
```
