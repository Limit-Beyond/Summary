"""
总结生成路由：SSE 流式输出
"""
import json
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models import SummaryHistory
from schemas import SummarizeRequest
from services.summarizer import stream_summary, parse_summary

router = APIRouter(prefix="/api/summarize", tags=["summarize"])


@router.post("")
async def summarize(body: SummarizeRequest, db: AsyncSession = Depends(get_db)):
    """
    生成每日总结，SSE 流式返回

    前端通过 EventSource 接收：
    - data: {"text": "..."}  ← 逐字 chunk
    - data: [DONE]           ← 流结束
    """
    events = [e.model_dump() for e in body.events]
    lang = body.lang or "zh"

    async def event_generator():
        full_text_chunks = []

        try:
            async for chunk in stream_summary(events, lang=lang):
                full_text_chunks.append(chunk)
                yield f"data: {json.dumps({'text': chunk}, ensure_ascii=False)}\n\n"

            # 流结束后，解析并保存到数据库
            full_text = "".join(full_text_chunks)
            try:
                parsed = parse_summary(full_text)
                summary_json_str = json.dumps(parsed, ensure_ascii=False)

                # 构造 summary_text（纯文本预览）
                preview_lines = [parsed.get("summary", "")]
                preview_lines.append("")
                if parsed.get("achievements"):
                    preview_lines.append("Achievements:" if lang == "en" else "今日成就:")
                    for a in parsed["achievements"]:
                        preview_lines.append(f"- {a}")
                summary_text = "\n".join(preview_lines)

                record = SummaryHistory(
                    events_json=json.dumps(events, ensure_ascii=False),
                    summary_json=summary_json_str,
                    summary_text=summary_text,
                    language=lang,
                )
                db.add(record)
                await db.commit()
            except Exception as e:
                # 解析失败不影响流式输出，记录日志但不抛异常
                print(f"保存总结失败：{e}")

            yield "data: [DONE]\n\n"

        except ValueError as e:
            yield f"data: {json.dumps({'error': str(e)}, ensure_ascii=False)}\n\n"
            yield "data: [DONE]\n\n"
        except RuntimeError as e:
            yield f"data: {json.dumps({'error': str(e)}, ensure_ascii=False)}\n\n"
            yield "data: [DONE]\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # 禁用 Nginx 缓冲
        },
    )
