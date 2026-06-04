"""
SQLAlchemy ORM 模型
"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Text, JSON
from database import Base


class SummaryHistory(Base):
    __tablename__ = "summaries"

    id = Column(Integer, primary_key=True, index=True)
    events_json = Column(Text, nullable=False)       # 原始事件列表（JSON 字符串）
    summary_json = Column(Text, nullable=False)      # AI 返回的 JSON 总结
    summary_text = Column(Text, nullable=True)       # 渲染后的文本（可选）
    language = Column(String(10), default="zh")      # 生成语言
    created_at = Column(DateTime, default=datetime.utcnow)
