"""
FastAPI 应用入口
"""
import os
import sys
from contextlib import asynccontextmanager

from dotenv import load_dotenv

# 将 backend 目录加入 Python 路径，确保 `from database import ...` 等导入可用
_backend_dir = os.path.dirname(os.path.abspath(__file__))
if _backend_dir not in sys.path:
    sys.path.insert(0, _backend_dir)
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import init_db
from routers import summarize, history

# 加载环境变量
load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理：启动时初始化数据库"""
    await init_db()
    yield
    # 关闭时可清理资源


app = FastAPI(
    title="AI 每日总结生成器",
    description="基于 LLM 的每日总结自动生成服务",
    version="2.0.0",
    lifespan=lifespan,
)

# CORS 配置：允许前端访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],  # Vite 默认端口
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载路由
app.include_router(summarize.router)
app.include_router(history.router)


@app.get("/health")
async def health():
    """健康检查"""
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
