"""
LLM 调用封装（异步 + 流式支持）
支持 OpenAI 兼容接口（OpenAI / DeepSeek / 智谱等）
"""
import os
import sys

from openai import AsyncOpenAI, APIError, APITimeoutError, APIConnectionError


def get_client() -> AsyncOpenAI:
    """获取异步 OpenAI 客户端实例"""
    api_key = os.getenv("OPENAI_API_KEY")
    base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")

    if not api_key:
        raise RuntimeError(
            "未找到 OPENAI_API_KEY 环境变量。"
            "请复制 .env.example 为 .env 并填写 API Key。"
        )

    return AsyncOpenAI(api_key=api_key, base_url=base_url)


async def call_llm_stream(messages, model=None, temperature=0.3):
    """
    流式调用 LLM，yield 文本 chunk

    Args:
        messages: OpenAI 格式的消息列表
        model: 模型名称，默认从环境变量读取
        temperature: 采样温度

    Yields:
        str: 每个文本 chunk
    """
    client = get_client()
    model = model or os.getenv("DEFAULT_MODEL", "deepseek-chat")

    try:
        response = await client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            stream=True,
        )
        async for chunk in response:
            delta = chunk.choices[0].delta
            content = getattr(delta, "content", None)
            if content:
                yield content
    except (APITimeoutError, APIConnectionError) as e:
        raise RuntimeError(f"网络错误：{e}") from e
    except APIError as e:
        raise RuntimeError(f"API 错误 ({e.status_code})：{e}") from e
    except Exception as e:
        raise RuntimeError(f"LLM 调用失败：{e}") from e


async def call_llm(messages, model=None, temperature=0.3) -> str:
    """
    非流式调用 LLM（兼容需要同步获取结果的场景）

    Returns:
        str: 完整回复文本
    """
    client = get_client()
    model = model or os.getenv("DEFAULT_MODEL", "deepseek-chat")

    try:
        response = await client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            stream=False,
        )
        content = response.choices[0].message.content
        if not content:
            raise ValueError("API 返回了空内容")
        return content.strip()
    except (APITimeoutError, APIConnectionError) as e:
        raise RuntimeError(f"网络错误：{e}") from e
    except APIError as e:
        raise RuntimeError(f"API 错误 ({e.status_code})：{e}") from e
