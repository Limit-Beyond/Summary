"""
总结编排逻辑：整合 prompt 构建、LLM 调用、JSON 解析
"""
import os
import json

from prompts import build_messages
from llm_client import call_llm
from utils import safe_parse_json


def generate_summary(events: list[dict], model: str = None) -> dict:
    """
    根据事件列表生成结构化的每日总结

    Args:
        events: 事件字典列表
        model: 指定模型名称，默认从环境变量读取或 gpt-4o-mini

    Returns:
        包含 summary, achievements, improvements, tomorrow_focus 的字典
    """
    if not events:
        raise ValueError("事件列表不能为空")

    # 构建 messages
    messages = build_messages(events)

    # 确定模型
    model = model or os.getenv("DEFAULT_MODEL", "gpt-4o-mini")

    # 调用 LLM（llm_client 内部已实现重试）
    raw_response = call_llm(messages, model=model, temperature=0.3)

    # 解析 JSON（带重试和多种容错策略）
    result = safe_parse_json(raw_response, max_retries=2)

    # 校验必要字段
    required_fields = ["summary", "achievements", "improvements", "tomorrow_focus"]
    for field in required_fields:
        if field not in result:
            raise ValueError(f"LLM 返回的 JSON 缺少必要字段：{field}")

    # 标准化字段类型
    result["achievements"] = _ensure_list(result.get("achievements"))
    result["improvements"] = _ensure_list(result.get("improvements"))
    result["tomorrow_focus"] = _ensure_list(result.get("tomorrow_focus"))

    # 保存原始响应供调试
    result["_raw"] = raw_response

    return result


def _ensure_list(value) -> list:
    """确保值为列表"""
    if isinstance(value, list):
        return value
    if value is None:
        return []
    return [value]
