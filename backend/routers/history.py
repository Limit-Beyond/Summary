"""
历史记录路由
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models import SummaryHistory
from schemas import SummaryHistoryList, SummaryHistoryDetail

router = APIRouter(prefix="/api/history", tags=["history"])


@router.get("", response_model=SummaryHistoryList)
async def list_history(
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(10, ge=1, le=100, description="每页数量"),
    db: AsyncSession = Depends(get_db),
):
    """获取历史总结列表（分页）"""
    offset = (page - 1) * size

    # 查询总数
    count_result = await db.execute(select(func.count()).select_from(SummaryHistory))
    total = count_result.scalar()

    # 查询分页数据
    result = await db.execute(
        select(SummaryHistory)
        .order_by(SummaryHistory.created_at.desc())
        .offset(offset)
        .limit(size)
    )
    items = result.scalars().all()

    return SummaryHistoryList(
        items=items,
        total=total,
        page=page,
        size=size,
    )


@router.get("/{history_id}", response_model=SummaryHistoryDetail)
async def get_history(history_id: int, db: AsyncSession = Depends(get_db)):
    """获取单条历史总结的完整内容"""
    result = await db.execute(
        select(SummaryHistory).where(SummaryHistory.id == history_id)
    )
    record = result.scalar_one_or_none()

    if not record:
        raise HTTPException(status_code=404, detail="记录不存在")

    return record
