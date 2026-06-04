# AI 每日总结生成器 - Phase 2 功能设计文档

> 文档版本：v1.0
> 对应阶段：Phase 2（Web MVP）
> 编写目的：基于已实现代码，从架构、模块、数据流、前后端通信等维度建立完整认知地图

---

## 一、全局视图：项目是干什么的，怎么跑起来的

### 1.1 核心业务与价值

一句话描述：**在浏览器中输入今日事件，通过 SSE 流式输出观看 AI 逐字生成结构化日总结，同时可查看历史记录、回填编辑、导出 Markdown。**

相比 Phase 1 的升级：
- 从命令行迁移到浏览器，交互体验大幅提升
- 流式输出（打字机效果）让用户感知生成进度
- 历史记录持久化（SQLite），支持回顾和再编辑
- 多语言支持（中文/English）
- Markdown 导出功能

### 1.2 用户角色

| 角色 | 描述 |
|------|------|
| 终端用户 | 通过浏览器输入事件、生成总结、查看历史 |

### 1.3 项目边界

```
浏览器（React 18 + Tailwind CSS）
    |
    |--HTTP/SSE--
    v
FastAPI 后端（Uvicorn）
    |
    |--async--
    v
SQLite 数据库（aiosqlite）
    |
    |--HTTP--
    v
DeepSeek API（OpenAI 兼容接口）
```

**外部依赖：**
- DeepSeek API（LLM 推理服务）
- SQLite（本地文件数据库，零配置）

### 1.4 本地运行步骤

```bash
# 1. 后端
cd backend
pip install -r requirements.txt
python -m uvicorn main:app --reload
# http://localhost:8000
# http://localhost:8000/docs (Swagger UI)

# 2. 前端（新开终端）
cd frontend
npm install
npm run dev
# http://localhost:5173

# 3. 环境变量（根目录 .env）
OPENAI_API_KEY=sk-xxx
OPENAI_BASE_URL=https://api.deepseek.com/v1
DEFAULT_MODEL=deepseek-chat
```

### 1.5 环境管理

| 环境 | 管理方式 | 说明 |
|------|---------|------|
| 开发 | `.env` 文件 | python-dotenv 自动加载 |
| 后端数据库 | SQLite 文件 | `daily_summary.db`（本地文件，无需服务） |
| 前后端通信 | Vite proxy | 开发时 `/api` 代理到 localhost:8000 |

---

## 二、项目骨架：技术栈与目录结构

### 2.1 后端技术栈

| 层级 | 技术选择 | 说明 |
|------|---------|------|
| Web 框架 | FastAPI 0.104+ | 原生支持异步、自动生成 OpenAPI 文档 |
| ASGI 服务器 | Uvicorn | 高性能异步服务器，支持 HTTP/1.1 |
| ORM | SQLAlchemy 2.0+ | 支持 async 会话（async session） |
| 数据库 | SQLite + aiosqlite | 零配置，Phase 5 可平滑迁移到 MySQL/PostgreSQL |
| 数据校验 | Pydantic v2 | 请求/响应模型、自动校验、序列化 |
| LLM SDK | openai>=1.0.0 | AsyncOpenAI 支持异步流式调用 |
| 环境管理 | python-dotenv | 自动加载 `.env` |

### 2.2 前端技术栈

| 层级 | 技术选择 | 说明 |
|------|---------|------|
| UI 框架 | React 18 | Hooks + 函数组件 |
| 构建工具 | Vite 5 | 极速冷启动，原生 ESM |
| CSS 框架 | Tailwind CSS 3 | 原子化 CSS，无需写样式文件 |
| 状态管理 | React useState/useContext | 当前阶段数据流简单，无需 Redux/Zustand |

### 2.3 目录结构

```
Summary/
├── .env                          # 环境变量（API Key）
├── backend/                      # FastAPI 后端
│   ├── requirements.txt
│   ├── main.py                   # FastAPI 入口 + CORS + lifespan
│   ├── database.py               # SQLAlchemy async 引擎 + get_db
│   ├── models.py                 # ORM 模型（SummaryHistory）
│   ├── schemas.py                # Pydantic 请求/响应模型
│   ├── prompts.py                # 多语言 Prompt 模板
│   ├── llm_client.py             # 异步 LLM 客户端
│   ├── services/
│   │   └── summarizer.py         # 总结编排（流式 + JSON 解析）
│   ├── routers/
│   │   ├── summarize.py          # POST /api/summarize（SSE）
│   │   └── history.py            # GET /api/history + /{id}
│   └── test_api.py               # 后端 API 集成测试
└── frontend/                     # React 前端
    ├── package.json
    ├── vite.config.js            # Vite 配置 + API 代理
    ├── tailwind.config.js
    ├── postcss.config.js
    ├── index.html
    └── src/
        ├── main.jsx              # React DOM 挂载
        ├── App.jsx               # 根组件（三栏布局 + Toast）
        ├── index.css             # Tailwind 指令 + 自定义样式
        ├── hooks/
        │   └── useSummarize.js   # SSE 连接 + 历史记录查询
        └── components/
            ├── EventInput.jsx    # 事件输入（表单/JSON/导出MD）
            ├── SummaryDisplay.jsx # 打字机效果 + 结构化展示
            ├── HistoryPanel.jsx  # 历史列表 + 详情弹窗 + 回填
            └── Toast.jsx         # Toast 通知系统
```

### 2.4 模块职责划分

| 后端模块 | 职责 | 对应 principle.md |
|---------|------|------------------|
| `main.py` | 应用工厂：生命周期管理、CORS、路由挂载 | 入口与启动脚本 |
| `database.py` | 连接管理：引擎创建、会话工厂、事务边界 | 数据库与缓存 |
| `models.py` | 数据模型：ORM 映射、表结构定义 | 数据模型 |
| `schemas.py` | 数据契约：请求校验、响应序列化 | 序列化/校验 |
| `routers/*.py` | 接口层：URL 路由、参数解析、响应封装 | views/routers |
| `services/*.py` | 业务层：LLM 编排、JSON 解析、数据标准化 | services |
| `llm_client.py` | 网关层：外部 API 调用、错误转换 | 第三方服务集成 |

| 前端模块 | 职责 | 对应 principle.md |
|---------|------|------------------|
| `App.jsx` | 布局层：三栏布局、状态提升、事件编排 | 页面/布局 |
| `EventInput.jsx` | 输入层：表单交互、JSON 导入、导出 MD | components |
| `SummaryDisplay.jsx` | 展示层：打字机效果、JSON 解析、结构化渲染 | components |
| `HistoryPanel.jsx` | 历史层：列表分页、详情弹窗、事件回填 | components |
| `Toast.jsx` | 反馈层：全局通知、Context 分发 | 状态管理 |
| `useSummarize.js` | 连接层：SSE 读取、状态管理 | API 请求封装 |

---

## 三、通信管道：前后端如何连接

### 3.1 API 风格与规范

**RESTful + SSE 混合风格：**

| 端点 | 方法 | 类型 | 说明 |
|------|------|------|------|
| `/health` | GET | REST | 健康检查 |
| `/api/summarize` | POST | SSE | 流式生成总结 |
| `/api/history` | GET | REST | 分页查询历史记录 |
| `/api/history/{id}` | GET | REST | 单条历史详情 |

**统一响应格式：**

- REST 端点：`{ items, total, page, size }`（列表）或 `Pydantic Model`（详情）
- SSE 端点：`data: {"text":"..."}\n\n` 逐 chunk 返回，结束标记 `data: [DONE]\n\n`

### 3.2 SSE 协议详解

**后端（routers/summarize.py:29-81）：**

```python
async def event_generator():
    full_text_chunks = []

    async for chunk in stream_summary(events, lang=lang):
        full_text_chunks.append(chunk)
        yield f"data: {json.dumps({'text': chunk}, ensure_ascii=False)}\n\n"

    # 流结束后保存数据库
    full_text = "".join(full_text_chunks)
    parsed = parse_summary(full_text)
    record = SummaryHistory(...)
    db.add(record)
    await db.commit()

    yield "data: [DONE]\n\n"

return StreamingResponse(
    event_generator(),
    media_type="text/event-stream",
    headers={
        "Cache-Control": "no-cache",
        "Connection": "keep-alive",
        "X-Accel-Buffering": "no",
    },
)
```

**设计要点：**
- `X-Accel-Buffering: no`：禁用 Nginx 缓冲，确保 chunk 实时到达客户端
- `stream=True`：OpenAI SDK 异步流式读取，chunk 直接透传
- 数据库写入放在流结束后：不阻塞 SSE 输出，失败仅打印日志不影响用户体验

**前端（hooks/useSummarize.js:24-84）：**

```javascript
const resp = await fetch('/api/summarize', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ events, lang }),
  signal: controller.signal,
})

const reader = resp.body.getReader()
const decoder = new TextDecoder()
let buffer = ''

while (true) {
  const { done, value } = await reader.read()
  if (done) break

  buffer += decoder.decode(value, { stream: true })
  const lines = buffer.split('\n')
  buffer = lines.pop() // 保留未完整行

  for (const line of lines) {
    if (line.startsWith('data: ')) {
      const data = line.slice(6)
      if (data === '[DONE]') return
      const parsed = JSON.parse(data)
      setText(prev => prev + parsed.text)
    }
  }
}
```

**设计要点：**
- `AbortController`：支持取消正在进行的请求（点击"重新生成"时中止旧流）
- `buffer` 机制：处理 SSE chunk 可能跨多个 read 边界的情况
- `{ stream: true }`：TextDecoder 流式模式，正确处理 UTF-8 多字节字符

### 3.3 跨域处理

后端（main.py:34-40）：
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

前端开发时代理（vite.config.js:8-13）：
```javascript
proxy: {
  '/api': {
    target: 'http://localhost:8000',
    changeOrigin: true,
  }
}
```

**设计决策：**
- 开发阶段使用 Vite proxy，前端请求 `/api/summarize` 实际转发到后端
- 生产阶段使用 Nginx 统一代理，前端静态文件和后端 API 同源部署

---

## 四、数据生命线：数据库与持久化

### 4.1 数据库选型

使用 **SQLite + aiosqlite**，原因：
- Phase 2 目标是"快速可运行"，SQLite 零配置、单文件
- SQLAlchemy 2.0 的 async 支持良好，`sqlite+aiosqlite://` 可直接替换为 `mysql+aiomysql://`
- Phase 5 生产就绪时只需改 `DATABASE_URL` 环境变量

### 4.2 表结构

```python
class SummaryHistory(Base):
    __tablename__ = "summaries"

    id = Column(Integer, primary_key=True, index=True)
    events_json = Column(Text, nullable=False)       # 原始事件 JSON
    summary_json = Column(Text, nullable=False)      # AI 返回的 JSON 总结
    summary_text = Column(Text, nullable=True)       # 纯文本预览（列表展示用）
    language = Column(String(10), default="zh")      # zh/en
    created_at = Column(DateTime, default=datetime.utcnow)
```

**字段设计意图：**
- `events_json` + `summary_json`：完整保存原始输入和 AI 输出，支持回填和再编辑
- `summary_text`：预渲染的纯文本摘要，列表查询时无需再解析 JSON
- `language`：记录生成语言，回填时自动切换前端语言

### 4.3 异步会话管理

```python
async def get_db():
    """FastAPI Dependency：获取数据库会话"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()  # 无异常则提交
        except Exception:
            await session.rollback()  # 异常回滚
            raise
        finally:
            await session.close()
```

**设计要点：**
- `yield` + `finally` 确保会话始终关闭
- 事务边界在 Dependency 层管理，路由函数无需关心 commit/rollback
- 但 SSE 路由中需要手动 `await db.commit()`，因为 `StreamingResponse` 不会等待 Dependency 的 `finally`

---

## 五、安全与认证

### 5.1 当前阶段的安全措施

Phase 2 **刻意不做**认证（需求 2.7 明确标注），但仍有多层防护：

| 层面 | 措施 |
|------|------|
| API Key | 环境变量存储，不硬编码，不提交 git |
| 输入校验 | Pydantic 自动校验（`title` 必填、`events` 至少一条） |
| CORS | 仅允许 localhost:5173，防止第三方网站调用 |
| SQL 注入 | SQLAlchemy ORM 参数化查询，无字符串拼接 |
| 数据库 | SQLite 文件权限受 OS 保护 |

### 5.2 API Key 管理

```python
def get_client():
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("未找到 OPENAI_API_KEY...")
    return AsyncOpenAI(api_key=api_key, base_url=base_url)
```

- Key 仅保存在 `.env`，已加入 `.gitignore`
- 后端启动时检查，缺失则报错而非静默失败
- 不返回给前端，前端对 API Key 无感知

---

## 六、关键业务流程：从请求到响应的完整链路

### 6.1 流程一：流式生成总结（核心链路）

**参与者：** 用户 → EventInput → App → useSummarize → FastAPI → LLM → SQLite → SummaryDisplay

```
用户在前端输入事件列表
    |
    v
EventInput 校验（至少一条有标题的事件）
    |
    v
App.handleGenerate() 调用 useSummarize.start(events, lang)
    |
    v
fetch('/api/summarize', { events, lang })
    |--POST /api/summarize-->
    v
FastAPI 路由 summarize.py
    |
    v
Pydantic 校验（SummarizeRequest）
    |
    v
stream_summary() → call_llm_stream()
    |--stream=True-->
    v
DeepSeek API 返回 SSE chunk
    |
    v
逐 chunk yield 给前端
    |--data: {"text":"今"}-->
    |--data: {"text":"天"}-->
    ...
    v
前端 useSummarize：逐 chunk 追加到 text 状态
    |
    v
SummaryDisplay：text 更新 → 打字机效果展示
    |
    v
流结束 → parse_summary() 解析 JSON
    |
    v
保存 SummaryHistory 到 SQLite
    |
    v
data: [DONE] → 前端停止 streaming 状态
    |
    v
SummaryDisplay：JSON 解析成功 → 结构化卡片展示
    |（同时触发 onSuccess → App 刷新历史记录）
    v
HistoryPanel：refreshTrigger 变化 → 重新拉取历史列表
```

**关键时序图：**

```
用户    EventInput    App    useSummarize    FastAPI    summarizer    llm_client    DeepSeek    SummaryDisplay    HistoryPanel
 |         |           |          |              |           |             |            |              |                |
 |--输入-->|           |          |              |           |             |            |              |                |
 |         |--onGenerate->|       |              |           |             |            |              |                |
 |         |           |--start->|              |           |             |            |              |                |
 |         |           |         |--POST-------->|          |             |            |              |                |
 |         |           |         |              |--stream_summary()       |            |              |                |
 |         |           |         |              |           |--call_llm_stream()        |              |                |
 |         |           |         |              |           |             |--HTTP----->|              |                |
 |         |           |         |              |           |             |            |              |                |
 |         |           |         |<-SSE chunk-----------------------------|            |              |                |
 |         |           |         |--yield text chunk------------------------------------>|              |                |
 |         |           |         |              |           |             |            |--setText->|   |                |
 |         |           |         |              |           |             |            |            |--打字机效果-->|   |
 |         |           |         |              |           |             |            |              |                |
 |         |           |         |              |           |             |            |--[DONE]-->|   |                |
 |         |           |         |              |           |--parse + save DB                        |                |
 |         |           |         |              |           |             |            |              |                |
 |         |           |         |--onSuccess->|           |             |            |              |                |
 |         |           |--triggerRefresh-------------------|------------>|            |              |                |
 |         |           |          |              |           |             |            |              |--结构化展示    |
 |         |           |          |              |           |             |            |              |                |--刷新列表
```

### 6.2 流程二：查看历史详情并回填

```
用户点击 HistoryPanel 中的历史记录项
    |
    v
HistoryPanel.fetchDetail(id)
    |--GET /api/history/{id}-->
    v
FastAPI 返回完整记录（events_json + summary_json）
    |
    v
HistoryPanel 弹出 DetailModal
    - 展示原始事件列表（带状态标签）
    - 展示结构化总结（概览/成就/改进/明日重点）
    - 展示元信息（ID、语言、时间）
    |
    v
用户点击"回填事件到编辑器"
    |
    v
HistoryPanel.handleBackfill() → App.handleBackfill()
    |
    v
App 解析 events_json → setEvents(parsed)
    - 同时 setLang(item.language)
    |
    v
EventInput 重新渲染，显示回填的事件
    - Toast 提示"事件回填成功"
```

---

## 七、模块详细设计

### 7.1 后端：routers/summarize.py

**SSE 生成器的设计挑战：** FastAPI 的 `StreamingResponse` 要求生成器函数 yield 字符串，`get_db()` 的 Dependency 在流式响应中不会自动 commit。

**解决方案：** 在生成器内部手动管理数据库事务：

```python
async def event_generator():
    full_text_chunks = []
    try:
        async for chunk in stream_summary(events, lang=lang):
            full_text_chunks.append(chunk)
            yield f"data: {json.dumps({'text': chunk})}\n\n"

        # 流结束后保存
        full_text = "".join(full_text_chunks)
        parsed = parse_summary(full_text)
        record = SummaryHistory(...)
        db.add(record)
        await db.commit()  # 手动 commit
    except Exception as e:
        print(f"保存总结失败：{e}")

    yield "data: [DONE]\n\n"
```

**错误处理策略：**
- 输入校验错误（ValueError）：通过 SSE 发送 `{"error":"..."}`，前端收到后显示
- 网络/API 错误（RuntimeError）：同上，通过 SSE 通道返回
- JSON 解析错误：仅打印日志，不中断用户已看到的流式输出
- 数据库保存失败：仅打印日志，不影响 SSE 流的正常结束

### 7.2 后端：services/summarizer.py

**三层 JSON 解析容错（与 Phase 1 相同策略，复用逻辑）：**

```python
strategies = [
    _parse_direct,          # 直接 json.loads()
    _parse_strip_markdown,  # 去除 ```json 标记
    _parse_extract_json,    # 正则提取 { ... }
]
```

**新增：字段类型标准化：**

```python
def _normalize_result(result: dict) -> dict:
    required = ["summary", "achievements", "improvements", "tomorrow_focus"]
    for field in required:
        if field not in result:
            result[field] = [] if field != "summary" else ""
    # 防止 LLM 返回字符串而非数组
    result["achievements"] = _ensure_list(result.get("achievements"))
    ...
```

### 7.3 后端：llm_client.py

**AsyncOpenAI + stream=True：**

```python
async def call_llm_stream(messages, model=None, temperature=0.3):
    client = get_client()
    response = await client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=temperature,
        stream=True,
    )
    async for chunk in response:
        delta = chunk.choices[0].delta
        content = getattr(delta, "content", None)
        if content:
            yield content
```

**设计要点：**
- 使用 `AsyncOpenAI` 而非 `OpenAI`，所有操作都是 async/await
- `stream=True` 开启流式模式，返回异步生成器
- `getattr(delta, "content", None)` 安全读取，某些 chunk 可能没有 content（如 function call）
- 异常统一转换为 `RuntimeError`，携带可读错误信息

### 7.4 前端：hooks/useSummarize.js

**SSE 读取的健壮性处理：**

```javascript
// 1. AbortController 支持取消
const controller = new AbortController()
abortControllerRef.current = controller

// 2. 流式解码
const reader = resp.body.getReader()
const decoder = new TextDecoder()
let buffer = ''

// 3. 逐行解析 SSE
data: {"text":"Hello"}
// buffer 可能收到："data: {\"text\":\"Hel" → 不完整，保留到下次
// buffer 可能收到："lo\"}\n\ndata: {\"text\":\"Wor" → 完整行解析，不完整行保留
```

**状态管理：**

| 状态 | 类型 | 说明 |
|------|------|------|
| `text` | string | 当前累积的 LLM 输出文本 |
| `isStreaming` | boolean | 是否正在接收 SSE |
| `error` | string/null | 错误信息 |

### 7.5 前端：SummaryDisplay.jsx

**双模式展示：**

1. **流式模式**（text 存在但 JSON 尚未解析成功）：
   - 显示 `<pre>` 标签包裹的原始文本（带打字机光标 `▌`）
   - 使用 `whitespace-pre-wrap` 保留换行

2. **结构化模式**（JSON 解析成功）：
   - 概览：蓝色卡片
   - 成就：绿色卡片
   - 改进：黄色卡片
   - 明日重点：紫色卡片

**onSuccess 回调：** 解析成功后触发 `onSuccess()` → App 刷新历史记录，实现"生成完自动出现在历史列表"

### 7.6 前端：HistoryPanel.jsx

**详情弹窗（Modal）设计：**

```jsx
// 遮罩层点击关闭
<div className="fixed inset-0 bg-black/50" onClick={() => setDetail(null)}>
  // 弹窗内容阻止事件冒泡
  <div onClick={e => e.stopPropagation()}>
```

**回填机制：**
- 弹窗中显示原始事件列表，带状态颜色标签
- 用户确认后点击"回填事件到编辑器"
- 解析 `events_json` → `setEvents(parsed)` → 同时 `setLang(item.language)`
- 关闭弹窗 + Toast 提示成功

---

## 八、测试与质量保障

### 8.1 测试策略

| 测试类型 | 文件 | 方法 | 覆盖范围 |
|---------|------|------|---------|
| 单元测试 | `backend/test_api.py` | TestClient + mock.patch | SSE 流、历史 CRUD |
| 集成测试 | `curl` | 手动 | 端到端流式输出 |
| 语法检查 | `py_compile` | 自动 | 所有 .py 文件 |

### 8.2 Mock 策略

```python
from unittest.mock import patch
from fastapi.testclient import TestClient

def mock_stream(*args, **kwargs):
    async def _gen():
        yield '{"summary": "test", ...}'
    return _gen()

with patch("services.summarizer.call_llm_stream", side_effect=mock_stream):
    client = TestClient(app)
    resp = client.post("/api/summarize", json={...})
```

**测试覆盖点：**
- SSE 响应格式正确（data: ... + [DONE]）
- 历史记录创建后列表数量 +1
- 详情查询返回完整字段
- 数据库隔离：每次测试前清理表

---

## 九、部署与运维

### 9.1 开发环境启动

```bash
# 终端 1：后端
cd backend
python -m uvicorn main:app --reload

# 终端 2：前端
cd frontend
npm install
npm run dev
```

### 9.2 生产部署思路（Phase 5 将完善）

```
Nginx (80/443)
    |
    +-- /api/*  --> 反向代理到 Uvicorn (localhost:8000)
    +-- /*      --> 静态文件 (frontend/dist)
```

- 前端 `npm run build` 生成 `dist/` 目录
- Nginx 配置 `try_files $uri $uri/ /index.html` 解决 SPA 路由 404
- 后端使用 `gunicorn` + `uvicorn.workers.UvicornWorker` 多进程部署

---

## 十、扩展预留（为后续 Phase 奠基）

### 10.1 Phase 3（滴答清单 MCP）扩展点

| 当前实现 | Phase 3 扩展 |
|---------|-------------|
| `EventInput.jsx` | 增加"从滴答清单同步"按钮 |
| `App.jsx` | 增加 MCP 连接状态指示器 |
| 新增模块 | `backend/services/ticktick_mcp.py` |
| 新增路由 | `POST /api/ticktick/sync` |

### 10.2 Phase 4（体验升级）扩展点

| 当前实现 | Phase 4 扩展 |
|---------|-------------|
| `prompts.py` 固定模板 | 替换为 Jinja2 模板引擎 |
| 手动触发 | Celery Beat 定时任务 |
| Markdown 导出 | 邮件/Webhook 推送 |

### 10.3 Phase 5（生产就绪）扩展点

| 当前实现 | Phase 5 扩展 |
|---------|-------------|
| SQLite | 迁移到 PostgreSQL/MySQL |
| 无认证 | JWT + OAuth2 |
| 单用户 | 多用户 + 权限隔离 |
| 直接运行 | Docker Compose 编排 |

---

## 十一、关键代码索引

### 后端

| 功能 | 文件 | 行号 |
|------|------|------|
| FastAPI 应用入口 + lifespan | `main.py` | 18-55 |
| 数据库引擎 + 会话工厂 | `database.py` | 12-48 |
| ORM 模型定义 | `models.py` | 9-17 |
| Pydantic 请求/响应模型 | `schemas.py` | 11-59 |
| SSE 流式生成路由 | `routers/summarize.py` | 17-81 |
| 历史记录分页 + 详情 | `routers/history.py` | 16-57 |
| 异步 LLM 流式调用 | `llm_client.py` | 25-57 |
| JSON 三层解析容错 | `services/summarizer.py` | 35-103 |
| 多语言 Prompt 构建 | `prompts.py` | 33-54 |

### 前端

| 功能 | 文件 | 行号 |
|------|------|------|
| React 根组件 + 三栏布局 | `App.jsx` | 10-139 |
| SSE 连接 Hook | `hooks/useSummarize.js` | 5-96 |
| 事件输入表单 + JSON 导入 | `components/EventInput.jsx` | 11-223 |
| 打字机效果 + 结构化展示 | `components/SummaryDisplay.jsx` | 3-170 |
| 历史列表 + 详情弹窗 + 回填 | `components/HistoryPanel.jsx` | 4-242 |
| Toast 通知系统 | `components/Toast.jsx` | 5-56 |
| Vite 代理配置 | `vite.config.js` | 6-14 |

---

## 附录：核心数据流图

```
                    +------------------+
                    |   Browser (React) |
                    +--------+---------+
                             |
              +--------------+--------------+
              |                             |
    +---------v---------+       +-----------v----------+
    |  EventInput.jsx    |       | HistoryPanel.jsx     |
    |  (输入事件)         |       | (查看/回填历史)       |
    +---------+---------+       +-----------+----------+
              |                             |
              +--------------+--------------+
                             |
                             | POST /api/summarize
                             | { events, lang }
                             v
                    +--------+---------+
                    |   FastAPI         |
                    |  (summarize.py)   |
                    +--------+---------+
                             |
                    +--------v---------+
                    | stream_summary()  |
                    | call_llm_stream() |
                    +--------+---------+
                             |
                             | HTTP SSE
                             v
                    +--------+---------+
                    |  DeepSeek API     |
                    +--------+---------+
                             |
                    +--------v---------+
                    | parse_summary()   |
                    | SummaryHistory    |
                    | SQLite (async)    |
                    +--------+---------+
                             |
                             | data: {text}
                             | data: [DONE]
                             v
                    +--------+---------+
                    | SummaryDisplay.jsx|
                    | (打字机/结构化)    |
                    +------------------+
```
