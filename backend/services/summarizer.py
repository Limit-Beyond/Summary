"""
总结编排逻辑：支持流式输出
"""
import json
import re
import os
from typing import AsyncGenerator

from prompts import build_messages
from llm_client import call_llm_stream


async def stream_summary(events: list[dict], lang: str = "zh", model: str = None) -> AsyncGenerator[str, None]:
    """
    流式生成总结，yield 每个文本 chunk

    Args:
        events: 事件字典列表
        lang: 语言，"zh" 或 "en"
        model: 模型名称

    Yields:
        str: LLM 输出的文本 chunk
    """
    if not events:
        raise ValueError("事件列表不能为空")

    messages = build_messages(events, lang)
    model = model or os.getenv("DEFAULT_MODEL", "deepseek-chat")

    async for chunk in call_llm_stream(messages, model=model, temperature=0.3):
        yield chunk


def parse_summary(text: str) -> dict:
    """
    解析 LLM 返回的文本为结构化字典

    支持三种容错策略：
    1. 直接解析 JSON
    2. 去除 markdown 代码块标记后解析
    3. 从文本中提取 JSON 对象后解析
    """
    if not text:
        raise ValueError("LLM 返回内容为空")

    strategies = [
        _parse_direct,
        _parse_strip_markdown,
        _parse_extract_json,
    ]

    last_error = None
    for strategy in strategies:
        try:
            result = strategy(text)
            if isinstance(result, dict):
                return _normalize_result(result)
        except Exception as e:
            last_error = e
            continue

    raise ValueError(f"JSON 解析失败：{last_error}")


def _parse_direct(text: str):
    return json.loads(text)


def _parse_strip_markdown(text: str):
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return json.loads(cleaned.strip())


def _parse_extract_json(text: str):
    match = re.search(r"\{[\s\S]*\}", text)
    if not match:
        raise ValueError("未找到 JSON 对象")
    return json.loads(match.group(0))


def _normalize_result(result: dict) -> dict:
    """标准化返回结果，确保字段类型正确"""
    required = ["summary", "achievements", "improvements", "tomorrow_focus"]
    for field in required:
        if field not in result:
            result[field] = [] if field != "summary" else ""

    result["achievements"] = _ensure_list(result.get("achievements"))
    result["improvements"] = _ensure_list(result.get("improvements"))
    result["tomorrow_focus"] = _ensure_list(result.get("tomorrow_focus"))
    return result


def _ensure_list(value):
    if isinstance(value, list):
        return value
    if value is None:
        return []
    return [value]
