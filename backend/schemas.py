"""
Pydantic 数据模型（请求/响应校验 + 序列化）
"""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


# ========== 事件相关 ==========

class EventItem(BaseModel):
    time: str = ""
    title: str = Field(..., min_length=1, description="事件标题")
    status: str = "已完成"
    note: str = ""


# ========== 总结请求 ==========

class SummarizeRequest(BaseModel):
    events: List[EventItem] = Field(..., min_length=1, description="事件列表")
    lang: Optional[str] = Field(default="zh", description="语言：zh 或 en")


# ========== 流式响应 chunk ==========

class SummarizeChunk(BaseModel):
    text: str


# ========== 历史记录 ==========

class SummaryHistoryBase(BaseModel):
    id: int
    summary_text: Optional[str] = None
    language: str
    created_at: datetime

    class Config:
        from_attributes = True


class SummaryHistoryList(BaseModel):
    items: List[SummaryHistoryBase]
    total: int
    page: int
    size: int


class SummaryHistoryDetail(BaseModel):
    id: int
    events_json: str
    summary_json: str
    summary_text: Optional[str] = None
    language: str
    created_at: datetime

    class Config:
        from_attributes = True
