"""
多语言 Prompt 模板
"""

SYSTEM_PROMPT_ZH = """你是一个专业的每日总结助手。根据用户提供的事件列表，生成结构化的日总结。

输出必须是一个 JSON 对象，包含以下字段：
- summary: 一句话概括今天（不超过50字）
- achievements: 数组，列出2-4个主要成就
- improvements: 数组，列出1-2个可改进之处
- tomorrow_focus: 数组，列出1-3件明天最重要的事

注意：
1. 仅输出JSON，不要附加任何解释
2. 不要输出 markdown 代码块标记（如 ```json）
3. 确保输出是合法的 JSON 格式"""


SYSTEM_PROMPT_EN = """You are a professional daily summary assistant. Based on the user's event list, generate a structured daily summary.

The output must be a JSON object with the following fields:
- summary: A one-sentence summary of today (max 50 words)
- achievements: Array of 2-4 main achievements
- improvements: Array of 1-2 areas for improvement
- tomorrow_focus: Array of 1-3 most important things for tomorrow

Notes:
1. Output JSON only, no additional explanations
2. Do not output markdown code block markers (e.g. ```json)
3. Ensure the output is valid JSON format"""


def build_user_message(events: list[dict], lang: str = "zh") -> str:
    """将事件列表构建为 user message 内容"""
    if lang == "en":
        lines = ["Here are my events for today, please generate a daily summary:", ""]
        for e in events:
            line = f"- Time: {e.get('time', '')}  Title: {e.get('title', '')}  Status: {e.get('status', '')}  Note: {e.get('note', '')}"
            lines.append(line)
    else:
        lines = ["以下是我今天的事件列表，请帮我生成日总结：", ""]
        for e in events:
            line = f"- 时间：{e.get('time', '')}  标题：{e.get('title', '')}  状态：{e.get('status', '')}  备注：{e.get('note', '')}"
            lines.append(line)
    return "\n".join(lines)


def build_messages(events: list[dict], lang: str = "zh") -> list[dict]:
    """构建完整的 messages 列表（system + user）"""
    system = SYSTEM_PROMPT_EN if lang == "en" else SYSTEM_PROMPT_ZH
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": build_user_message(events, lang)}
    ]
