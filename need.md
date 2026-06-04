好的，我将根据你的要求（主力语言 Python，滴答清单 MCP 从零学起）重新整理一份事无巨细、循序渐进的《AI 每日总结生成器》需求分析与设计文档。  

这份文档会像一本“动手教程”，每一期都告诉你：  
• 需要安装什么  

• 代码放在哪个文件  

• 关键函数怎么写  

• 遇到问题怎么排查  

尤其针对 滴答清单 MCP，我会从“什么是 MCP”讲起，到你亲手跑通第一个“查任务”的 Python 调用。

📅 AI 每日总结生成器 —— 从零到生产，手把手构建文档

适用人群：会一点 Python 基础，想系统学习 LLM 应用 + 第三方工具集成的开发者  

核心理念：每一期都能独立运行、看到成果，代码结构为下一期预留扩展空间，绝不推倒重来

0. 前置知识（如果你完全没接触过，先看这里）

• LLM API：你需要一个 OpenAI 兼容的 API Key（可以是 OpenAI 官方，也可以是 DeepSeek、智谱等国内厂商，只要接口兼容 /v1/chat/completions）。

• 滴答清单 MCP：MCP（Model Context Protocol）是一种让 AI 应用安全调用外部工具的协议。滴答清单官方提供了 MCP Server，你只需要启动它，然后通过标准化的 JSON-RPC 调用它的工具（如 ticktick_get_tasks）。我们会用 Python 的 subprocess 或 httpx 与它通信。

• 虚拟环境：建议全程使用 venv 或 conda 隔离依赖。

1. 总体路线图（五期）

期数 名称 核心产出 涉及新技术

Phase 1 🟢 脚本级 MVP 命令行输入事件 → AI 输出 JSON 总结 LLM API 调用、Prompt 设计、JSON 解析

Phase 2 🟡 Web MVP（手动输入） 网页表单输入事件 → SSE 流式展示总结 + 历史记录 FastAPI、SSE、MySQL、Vue/React 前端

Phase 3 🔵 滴答清单集成 自动拉取今日任务 → 生成总结 → 可写回备注/创建明日任务 MCP 概念、OAuth 授权、滴答清单 MCP Server

Phase 4 🟠 体验升级 自定义模板、定时自动生成、多渠道推送 Celery 定时任务、Jinja2 模板、邮件/Webhook

Phase 5 🔴 生产就绪 多用户、限流、Docker 部署、监控 JWT 认证、Redis 缓存、Docker Compose、Sentry

══════════════════════════════════════

Phase 1 🟢 脚本级 MVP —— 先让 AI 学会“总结一天”

1.1 你要达到的目标

打开终端，运行 python cli.py，然后手动输入几条今天做的事情（比如“上午开会”、“下午写代码”），AI 就会输出一个结构化的日总结（JSON 格式）。

1.2 技术栈

• Python 3.9+

• openai 库（pip install openai）

• python-dotenv（管理 API Key）

• 一个可用的 LLM API Key（OpenAI / DeepSeek / 其他兼容接口）

1.3 详细功能需求

编号 需求描述 验收标准

1.1 读取 .env 文件中的 OPENAI_API_KEY（或 DEEPSEEK_API_KEY） 若文件不存在或 key 为空，打印友好提示并退出

1.2 定义一个函数 call_llm(messages, model="gpt-4o-mini")，返回 LLM 回复文本 能正确处理流式和非流式（本阶段只用非流式）

1.3 定义一个函数 build_prompt(events: list[dict]) -> list[dict]，构造 system + user messages system prompt 要求输出严格 JSON，user message 包含事件列表

1.4 定义一个函数 parse_summary(llm_response: str) -> dict，尝试解析 JSON，若失败则抛出异常 解析成功返回字典，失败时打印原始响应并重试（最多重试 2 次）

1.5 CLI 交互：先让用户选择输入方式（手动逐条 / 粘贴 JSON 数组），然后收集事件，调用 LLM，打印格式化总结 总结打印为带缩进的 JSON，并显示 token 消耗（可选）

1.6 错误处理：网络超时、API 返回空、JSON 解析失败，分别给出可读的错误信息 不会因为异常直接崩溃

1.4 项目文件结构


daily-summary-phase1/
├── .env.example
├── requirements.txt
├── cli.py                  # 入口
├── llm_client.py           # LLM 调用封装
├── prompts.py              # 所有 prompt 模板
├── summarizer.py           # 总结编排逻辑
└── utils.py                # 辅助函数（如 JSON 解析重试）


1.5 关键代码片段（让你快速上手）

prompts.py

SYSTEM_PROMPT = """你是一个专业的每日总结助手。根据用户提供的事件列表，生成结构化的日总结。
输出必须是一个 JSON 对象，包含以下字段：
- summary: 一句话概括今天（不超过50字）
- achievements: 数组，列出2-4个主要成就
- improvements: 数组，列出1-2个可改进之处
- tomorrow_focus: 数组，列出1-3件明天最重要的事
- tomorrow_focus: 数组，列出1-3件明天最重要的事

注意：仅输出JSON，不要附加任何解释。"""

def build_user_message(events: list[dict]) -> str:
    lines = []
    for e in events:
        line = f"- 时间：{e.get('time','')}  标题：{e.get('title','')}  状态：{e.get('status','')}  备注：{e.get('note','')}"
        lines.append(line)
    return "\n".join(lines)

def build_messages(events: list[dict]) -> list[dict]:
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": build_user_message(events)}
    ]


llm_client.py

import os
from openai import OpenAI

def get_client():
    api_key = os.getenv("OPENAI_API_KEY")
    base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    return OpenAI(api_key=api_key, base_url=base_url)

def call_llm(messages, model="gpt-4o-mini", temperature=0.3):
    client = get_client()
    response = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=temperature,
        stream=False
    )
    return response.choices[0].message.content


cli.py（简化版）

from dotenv import load_dotenv
load_dotenv()

from summarizer import generate_summary
from utils import input_events

if __name__ == "__main__":
    print("=== 每日总结生成器（命令行版）===")
    events = input_events()  # 让用户输入事件
    if not events:
        print("没有输入事件，退出。")
        exit(0)
    try:
        result = generate_summary(events)
        print("\n===== 你的日总结 =====")
        import json
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except Exception as e:
        print(f"生成失败：{e}")


1.6 本阶段刻意不做的

• ❌ 不搭建 Web 服务器

• ❌ 不连接任何外部工具

• ❌ 不保存历史记录

• ❌ 不做流式输出

Phase 1 完成后，你应该理解：所谓“AI 总结”，就是把事件列表拼成一段文字，加上一个严格的 system prompt，让 LLM 输出 JSON。难点不在于调 API，而在于 prompt 设计（如何让 LLM 稳定输出可用 JSON）。

══════════════════════════════════════

Phase 2 🟡 Web MVP —— 从终端走向浏览器

2.1 你要达到的目标

打开浏览器，看到一个漂亮的页面：左边可以添加/删除事件，右边实时显示 AI 生成的总结（逐字出现）。还可以查看之前的历史总结。

2.2 新增技术栈

• 后端：FastAPI + Uvicorn + MySQL（SQLAlchemy）

• 前端：React 18（或 React，随你喜好） + Vite + Tailwind CSS

• 通信：SSE（Server-Sent Events）

2.3 详细功能需求

编号 需求描述 验收标准

2.1 后端提供 POST /api/summarize 端点，接收 {events: [...]}，返回 SSE 流 前端能逐 chunk 接收到文本，并实时渲染

2.2 后端提供 GET /api/history?page=1&size=10，返回历史总结列表 返回 JSON，包含 id、摘要（前100字）、创建时间

2.3 后端提供 GET /api/history/{id}，返回某条总结的完整内容 包含原始事件列表和生成的 JSON

2.4 前端实现事件输入组件：每行包含时间（input）、标题（input）、状态下拉（已完成/进行中/未完成）、备注（textarea），可动态添加/删除行 至少支持 10 行

2.5 前端实现总结展示组件：接收 SSE 流，逐字显示（打字机效果），并提供“重新生成”按钮 点击重新生成时中止旧请求，发起新请求

2.6 前端实现历史面板：左侧或底部抽屉，展示最近 10 条历史，点击可查看详情并回填事件 回填后用户可编辑再生成

2.7 前端提供语言选择（中文/English），切换后重新生成时使用对应语言 prompt 后端根据 lang 参数调整 system prompt

2.8 前端提供“导出 Markdown”按钮，将当前总结下载为 .md 文件 文件内容格式美观

2.4 项目文件结构


daily-summary-phase2/
├── backend/
│   ├── main.py                 # FastAPI 应用
│   ├── database.py             # SQLAlchemy 引擎 & SessionLocal
│   ├── models.py               # ORM 模型（SummaryHistory）
│   ├── schemas.py              # Pydantic 模型
│   ├── routers/
│   │   ├── summarize.py        # /api/summarize (SSE)
│   │   └── history.py          # /api/history
│   ├── services/
│   │   └── summarizer.py       # 总结编排（调用 llm_client，支持 stream）
│   ├── llm_client.py           # 升级支持 stream=True
│   └── prompts.py              # 多语言 prompt
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── EventInput.vue
│   │   │   ├── SummaryDisplay.vue
│   │   │   └── HistoryPanel.vue
│   │   ├── composables/
│   │   │   └── useSummarize.ts
│   │   └── App.vue
│   ├── package.json
│   └── vite.config.ts
├── .env.example
└── README.md


2.5 关键实现细节：SSE 流式输出

后端（FastAPI）：
from fastapi.responses import StreamingResponse
import json

@app.post("/api/summarize")
async def summarize(body: SummarizeRequest):
    events = body.events
    lang = body.lang or "zh"

    async def event_generator():
        async for chunk in summarizer.stream_summary(events, lang):
            yield f"data: {json.dumps({'text': chunk}, ensure_ascii=False)}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


前端（React 18 composable）：
// useSummarize.ts
export function useSummarize() {
  const text = ref('')
  let controller: AbortController | null = null

  async function start(events: Event[], lang: string) {
    // 中止上一个请求
    controller?.abort()
    controller = new AbortController()
    text.value = ''

    const resp = await fetch('/api/summarize', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ events, lang }),
      signal: controller.signal
    })

    const reader = resp.body!.getReader()
    const decoder = new TextDecoder()
    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      const chunk = decoder.decode(value)
      // 解析 SSE data: ... 行
      for (const line of chunk.split('\n')) {
        if (line.startsWith('data: ')) {
          const data = line.slice(6)
          if (data === '[DONE]') return
          const parsed = JSON.parse(data)
          text.value += parsed.text
        }
      }
    }
  }

  function cancel() {
    controller?.abort()
  }

  return { text, start, cancel }
}


2.6 数据库模型（MySQL）

# models.py
from sqlalchemy import Column, Integer, String, DateTime, Text, JSON
from datetime import datetime

class SummaryHistory(Base):
    __tablename__ = "summaries"
    id = Column(Integer, primary_key=True, index=True)
    events_json = Column(Text)          # 原始事件列表（JSON 字符串）
    summary_json = Column(Text)         # AI 返回的 JSON 总结
    summary_text = Column(Text)         # 渲染后的文本（可选）
    language = Column(String(10), default="zh")
    created_at = Column(DateTime, default=datetime.utcnow)


2.7 本阶段刻意不做的

• ❌ 不集成任何外部工具

• ❌ 不处理用户登录

• ❌ 不做定时任务

Phase 2 完成后，你应该理解：如何用 SSE 实现“打字机效果”、如何用 MySQL 做简单持久化、如何用 FastAPI 构建 RESTful API。

══════════════════════════════════════

Phase 3 🔵 滴答清单集成 —— 让 AI 看见你的待办

3.1 你要达到的目标

点击“从滴答清单同步”按钮，自动拉取你今天的所有任务（包括已完成和未完成），然后 AI 基于这些任务生成总结。生成后，还可以一键把“明日重点”写回滴答清单作为新任务，或者把总结追加到一个“每日总结”任务的备注里。

3.2 前置知识：滴答清单 MCP 是什么？

MCP（Model Context Protocol）是一种开放协议，让 AI 应用能够安全地调用外部工具。滴答清单官方提供了一个 MCP Server，你可以把它当作一个“中间人”，它暴露了一系列工具（tools），比如：
• ticktick_get_tasks：查询任务列表

• ticktick_create_task：创建任务

• ticktick_update_task：更新任务（包括备注）

你的 Python 后端可以通过 stdio 或 HTTP 与这个 MCP Server 通信。我们采用最简单的方式：在服务器上启动 MCP Server 进程，然后用 subprocess 或 asyncio.subprocess 与之交互。

3.3 第一步：安装并运行滴答清单 MCP Server

1. 安装 Node.js（MCP Server 是用 Node.js 写的，需要 v18+）
2. 安装 MCP Server：
   npx @ticktick-mcp/server@latest
   
   首次运行会提示你登录滴答清单（通过浏览器 OAuth），之后会在本地生成一个 ticktick-auth.json 文件保存 token。
3. 测试 MCP Server：启动后它会监听 stdin/stdout，你可以用 mcp-cli 或直接发送 JSON-RPC 消息测试。但我们更推荐用 Python 封装。

3.4 Python 与 MCP Server 通信（核心代码）

我们将创建一个 TickTickMCPClient 类，负责启动子进程、发送请求、解析响应。
# backend/services/ticktick_mcp.py
import asyncio
import json
import subprocess
from pathlib import Path

class TickTickMCPClient:
    def __init__(self, server_path: str = None):
        """
        server_path: 可以指定 npx 命令或直接指向本地安装的 server 入口
        """
        self.process = None
        self.server_path = server_path or "npx @ticktick-mcp/server@latest"
    
    async def start(self):
        """启动 MCP Server 子进程"""
        self.process = await asyncio.create_subprocess_exec(
            *self.server_path.split(),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        # 等待启动完成（可选：检查 stdout 是否有 ready 信号）
        await asyncio.sleep(2)
    
    async def call_tool(self, tool_name: str, arguments: dict) -> dict:
        """调用 MCP 工具，返回结果"""
        request = {
            "jsonrpc": "2.0",
            "method": "tools/call",
            "params": {
                "name": tool_name,
                "arguments": arguments
            },
            "id": 1
        }
        # 发送请求
        self.process.stdin.write((json.dumps(request) + "\n").encode())
        await self.process.stdin.drain()
        
        # 读取一行响应
        line = await self.process.stdout.readline()
        response = json.loads(line.decode().strip())
        if "error" in response:
            raise Exception(f"MCP error: {response['error']}")
        return response["result"]
    
    async def get_today_tasks(self) -> list[dict]:
        """获取今天的任务"""
        result = await self.call_tool("ticktick_get_tasks", {
            "filter": "today"
        })
        return result.get("tasks", [])
    
    async def create_task(self, title: str, due_date: str = None, priority: int = 0) -> dict:
        """创建任务"""
        args = {"title": title}
        if due_date:
            args["dueDate"] = due_date
        if priority:
            args["priority"] = priority
        return await self.call_tool("ticktick_create_task", args)
    
    async def update_task_note(self, task_id: str, note: str) -> dict:
        """更新任务备注"""
        return await self.call_tool("ticktick_update_task", {
            "taskId": task_id,
            "note": note
        })
    
    async def stop(self):
        """关闭子进程"""
        if self.process:
            self.process.terminate()
            await self.process.wait()


3.5 详细功能需求（Phase 3）

编号 需求描述 验收标准

3.1 后端提供 POST /api/ticktick/auth 端点，引导用户完成 OAuth 授权（如果 MCP Server 尚未登录） 返回授权 URL，用户访问后自动跳转回回调地址

3.2 后端提供 POST /api/ticktick/sync 端点，调用 MCP Server 获取今日任务，并返回格式化为事件列表的数据 返回 [{time, title, status, note, projectName}]

3.3 前端增加“从滴答清单同步”按钮，点击后调用上述接口，将返回的任务填充到事件输入框 用户可手动编辑后再生成总结

3.4 生成总结后，提供“写入滴答清单”按钮：将 tomorrow_focus 列表中的每一项创建为新任务（截止日期设为明天） 滴答清单中出现对应的新任务

3.5 提供“保存总结到滴答清单”按钮：在滴答清单中创建一个名为“每日总结 YYYY-MM-DD”的任务，备注包含完整总结文本 滴答清单中可查看到该任务及其备注

3.6 错误处理：MCP Server 未启动、网络不通、token 过期等，前端显示友好提示 不会导致整个页面崩溃

3.6 数据映射：滴答清单任务 → 内部事件格式

def map_ticktick_task_to_event(task: dict) -> dict:
    return {
        "time": task.get("startDate", ""),          # 可能有开始时间
        "title": task.get("title", ""),
        "status": "已完成" if task.get("completed") else "未完成",
        "note": task.get("content", ""),             # 滴答清单的备注
        "project": task.get("projectName", "")
    }


3.7 本阶段的关键难点与解决方案

难点 解决方案

MCP Server 需要先登录才能使用 在启动后端时自动检测是否已登录，若未登录则提示用户访问授权 URL

子进程管理复杂（可能意外退出） 使用 asyncio.create_subprocess_exec，并添加心跳检测，失败后自动重启

滴答清单 API 限流 在 TickTickMCPClient 中添加重试逻辑（指数退避）

用户隐私（token 存储在服务器） 将 ticktick-auth.json 存放在安全目录，权限设为 600

Phase 3 完成后，你应该理解：MCP 的本质是一个 JSON-RPC 接口，你可以用任何语言调用它；滴答清单的集成关键在于 OAuth 流程 和 子进程管理。

══════════════════════════════════════

Phase 4 🟠 体验升级 —— 模板、定时、推送

4.1 你要达到的目标

用户可以自定义总结的格式（比如用 Markdown 模板），每天 21:00 自动生成总结并推送到邮箱或企业微信。

4.2 新增技术栈

• Celery（分布式任务队列） + Redis（broker）

• Jinja2（模板引擎）

• smtplib / aiohttp（邮件/Webhook 推送）

4.3 详细功能需求

编号 需求描述 验收标准

4.1 后端提供模板管理 CRUD 接口：GET/POST/PUT/DELETE /api/templates 模板内容为 Jinja2 格式，支持变量 {{summary}}、{{achievements}} 等

4.2 生成总结时，用户可选择模板，后端将 AI 输出的 JSON 渲染为最终文本 返回的 SSE 流中包含渲染后的文本

4.3 用户可开启“每日自动总结”，设置时间和推送渠道（滴答清单/邮件/Webhook） 后端使用 Celery Beat 定时触发

4.4 Celery 任务：每天指定时间拉取滴答清单任务 → 生成总结 → 按模板渲染 → 推送到各渠道 推送成功后记录日志

4.5 推送渠道适配器：支持邮件（SMTP）、企业微信机器人、钉钉机器人、Slack Webhook 每种渠道一个类，统一接口

4.4 定时任务架构

# tasks.py (Celery)
from celery import Celery
from celery.schedules import crontab

app = Celery('daily_summary', broker='redis://localhost:6379/0')

@app.on_after_configure.connect
def setup_periodic_tasks(sender, **kwargs):
    # 每天 21:00 执行
    sender.add_periodic_task(crontab(hour=21, minute=0), auto_summarize.s())

@app.task
def auto_summarize(user_id: int):
    # 1. 获取用户的滴答清单 token
    # 2. 调用 TickTickMCPClient 拉取任务
    # 3. 调用 LLM 生成总结
    # 4. 按用户模板渲染
    # 5. 推送到各渠道
    pass


4.5 模板示例（Jinja2）

# {{ date }} 日总结

## 📊 概览
{{ summary }}

## ✅ 今日成就
{% for item in achievements %}
- {{ item }}
{% endfor %}

## 🔧 待改进
{% for item in improvements %}
- {{ item }}
{% endfor %}

## 🎯 明日重点
{% for item in tomorrow_focus %}
- [ ] {{ item }}
{% endfor %}


══════════════════════════════════════

Phase 5 🔴 生产就绪 —— 多用户、安全、部署

5.1 你要达到的目标

你的应用可以注册登录，每个用户拥有独立的滴答清单授权和数据，部署在云服务器上，有日志和监控。

5.2 新增技术栈

• JWT（PyJWT）+ passlib（密码哈希）

• Redis（缓存、session、限流）

• Docker + Docker Compose

• Sentry（错误追踪）

• Prometheus + Grafana（可选，监控指标）

5.3 详细功能需求

编号 需求描述 验收标准

5.1 用户注册/登录（邮箱+密码），JWT token 鉴权 所有 API 除 auth 外都需要 Bearer token

5.2 用户滴答清单授权与用户绑定，token 加密存储（AES-256） 即使数据库泄露也无法解密

5.3 每个用户每日 LLM 调用次数限制（如 50 次），超过返回 429 使用 Redis 计数器，过期时间为当天午夜

5.4 全局限流：每个 IP 每分钟最多 30 次请求 使用 FastAPI 中间件 + Redis

5.5 Docker Compose 编排：backend、frontend、redis、celery worker、nginx 一键 docker compose up -d 即可运行

5.6 接入 Sentry：捕获后端异常并上报 错误发生时能在 Sentry 后台看到 stack trace

5.7 健康检查端点 GET /health，返回各组件状态 用于 Docker 的 healthcheck

5.4 最终架构图


                         ┌─────────────┐
                         │   Browser   │
                         └──────┬──────┘
                                │ HTTPS
                         ┌──────▼──────┐
                         │   Nginx     │ (静态文件 + 反向代理)
                         └──────┬──────┘
                                │
                    ┌───────────┼───────────┐
                    │           │           │
              ┌─────▼────┐ ┌───▼───┐ ┌────▼────┐
              │ FastAPI  │ │Redis  │ │ Celery  │
              │ (backend)│ │(cache)│ │(worker) │
              └─────┬────┘ └───────┘ └────┬────┘
                    │                     │
              ┌─────▼────┐         ┌──────▼──────┐
              │PostgreSQL│         │ MCP Server  │
              │ (主库)   │         │ (滴答清单)   │
              └──────────┘         └─────────────┘


2. 给你的「零基础学习路径」

阶段 学习资源 预计时间

第 1 周 读完本文档 Phase 1，跟着敲一遍代码 2 天

第 2 周 学习 FastAPI 基础（官方文档 Quick Start） + 搭建 Phase 2 后端 3 天

第 3 周 学习 React 18 基础 + 完成 Phase 2 前端 4 天

第 4 周 安装 Node.js + 运行滴答清单 MCP Server + 编写 Phase 3 的 Python 客户端 3 天

第 5 周 完成 Phase 3 前后端联调，测试“同步-生成-写回”全链路 3 天

第 6 周 学习 Celery + Jinja2，完成 Phase 4 定时任务和模板 3 天

第 7 周 学习 Docker + JWT，完成 Phase 5 部署 3 天

建议：不要跳过任何一期，每一期都是下一期的基石。尤其是 Phase 3 的 MCP 集成，值得花时间彻底搞懂子进程通信和 JSON-RPC。

3. 常见问题 FAQ

Q：我没有 OpenAI Key，可以用国产模型吗？  
A：可以。只要接口兼容 /v1/chat/completions，在 .env 中设置 OPENAI_BASE_URL 和 OPENAI_API_KEY 即可。例如 DeepSeek：OPENAI_BASE_URL=https://api.deepseek.com/v1。

Q：滴答清单 MCP Server 一定要用 Node.js 吗？  
A：是的，官方只提供了 Node.js 版本。但你可以在 Python 中通过子进程调用它，无需自己实现 MCP 协议。

Q：我的服务器在国内，无法访问 OpenAI 怎么办？  
A：可以使用国内模型（如 DeepSeek、智谱 GLM、百度文心），它们都兼容 OpenAI 接口格式。只需修改 base_url 和 api_key。

Q：Phase 3 的 OAuth 授权流程太复杂，有没有简化方案？  
A：可以先用“手动输入 token”的方式绕过：让用户自己在滴答清单开发者平台生成一个永久 token（目前滴答清单不支持永久 token，但可以通过 MCP Server 的交互式登录简化）。我们文档中采用的就是 MCP Server 自带的 OAuth 流程，用户只需在第一次运行时在浏览器登录一次。

4. 附录：滴答清单 MCP 常用工具列表

工具名称 参数 返回值 用途

ticktick_get_tasks filter: "today" \ "week" \ "all" {tasks: [...]} 查询任务列表

ticktick_create_task title, dueDate, priority, projectId {task: {...}} 创建新任务

ticktick_update_task taskId, title, note, completed {task: {...}} 更新任务属性

ticktick_delete_task taskId {success: true} 删除任务

ticktick_get_projects 无 {projects: [...]} 获取所有项目列表

这份文档已经尽可能详细，涵盖了从零到生产的每一个环节。如果你在实现过程中遇到任何具体问题（比如 MCP Server 启动失败、SSE 前端不显示、Celery 任务不触发等），欢迎随时提问，我可以针对性地补充排错指南。