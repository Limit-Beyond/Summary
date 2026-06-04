"""
辅助函数：JSON 解析重试、事件输入等
"""
import json
import re
from typing import Any


def safe_parse_json(text: str, max_retries: int = 2) -> dict:
    """
    安全解析 JSON，支持多种容错策略

    Args:
        text: 待解析的文本
        max_retries: 最大重试次数（包含多种解析策略）

    Returns:
        解析后的字典

    Raises:
        ValueError: 所有解析策略均失败
    """
    if not text:
        raise ValueError("输入文本为空")

    strategies = [
        _parse_direct,
        _parse_strip_markdown,
        _parse_extract_json,
    ]

    last_error = None
    for i, strategy in enumerate(strategies):
        if i >= max_retries + 1:
            break
        try:
            result = strategy(text)
            if isinstance(result, dict):
                return result
        except Exception as e:
            last_error = e
            continue

    print(f"\n原始响应内容：\n{text}\n")
    raise ValueError(f"JSON 解析失败：{last_error}")


def _parse_direct(text: str) -> Any:
    """直接解析"""
    return json.loads(text)


def _parse_strip_markdown(text: str) -> Any:
    """去除 markdown 代码块标记后解析"""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        # 去除开头的 ```json 或 ```
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        # 去除结尾的 ```
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return json.loads(cleaned.strip())


def _parse_extract_json(text: str) -> Any:
    """从文本中提取 JSON 对象后解析"""
    # 尝试匹配最外层的花括号
    match = re.search(r"\{[\s\S]*\}", text)
    if not match:
        raise ValueError("未找到 JSON 对象")
    return json.loads(match.group(0))


def input_events() -> list[dict]:
    """
    交互式收集用户输入的事件列表

    Returns:
        事件字典列表，每个字典包含 time, title, status, note 字段
    """
    try:
        print("\n请选择输入方式：")
        print("1. 手动逐条输入")
        print("2. 粘贴 JSON 数组")
        choice = input("请输入选项 (1/2)：").strip()
    except EOFError:
        print("\n检测到非交互式环境，请使用命令行参数传入事件。")
        return []

    if choice == "1":
        return _input_events_manual()
    elif choice == "2":
        return _input_events_json()
    else:
        print("无效选项，默认使用手动输入。")
        return _input_events_manual()


def _input_events_manual() -> list[dict]:
    """手动逐条输入事件"""
    events = []
    print("\n请输入今天的事件（留空标题结束）：")
    print("-" * 40)

    while True:
        print(f"\n[事件 {len(events) + 1}]")
        title = input("  标题：").strip()
        if not title:
            break

        time_str = input("  时间（如 09:00）：").strip()
        status = input("  状态（已完成/进行中/未完成，默认已完成）：").strip() or "已完成"
        note = input("  备注（可选）：").strip()

        events.append({
            "time": time_str,
            "title": title,
            "status": status,
            "note": note
        })

    return events


def _input_events_json() -> list[dict]:
    """粘贴 JSON 数组输入事件"""
    print("\n请粘贴事件 JSON 数组（格式示例）：")
    print('[{"time":"09:00","title":"开会","status":"已完成","note":""}]')
    print("输入结束后按回车：")

    lines = []
    while True:
        try:
            line = input()
            lines.append(line)
        except EOFError:
            break
        # 简单判断：如果输入了闭合的 JSON 就结束
        text = "\n".join(lines).strip()
        if text and text.startswith("[") and text.endswith("]"):
            # 额外检查括号是否匹配
            if text.count("[") == text.count("]") and text.count("{") == text.count("}"):
                break

    text = "\n".join(lines).strip()
    if not text:
        return []

    try:
        events = json.loads(text)
        if not isinstance(events, list):
            print("错误：输入必须是 JSON 数组")
            return []
        # 校验并补充字段
        normalized = []
        for e in events:
            if not isinstance(e, dict):
                continue
            if not e.get("title"):
                continue
            normalized.append({
                "time": e.get("time", ""),
                "title": e.get("title", ""),
                "status": e.get("status", "已完成"),
                "note": e.get("note", "")
            })
        return normalized
    except json.JSONDecodeError as e:
        print(f"JSON 格式错误：{e}")
        return []
