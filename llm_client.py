"""
LLM 调用封装
支持 OpenAI 兼容接口（OpenAI / DeepSeek / 智谱等）
"""
import os
import sys

from openai import OpenAI, APIError, APITimeoutError, APIConnectionError


def get_client() -> OpenAI:
    """获取 OpenAI 客户端实例"""
    api_key = os.getenv("OPENAI_API_KEY")
    base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")

    if not api_key:
        print("错误：未找到 OPENAI_API_KEY 环境变量。")
        print("请按照以下步骤配置：")
        print("1. 复制 .env.example 为 .env")
        print("2. 在 .env 文件中填写你的 API Key")
        print("3. 重新运行程序")
        sys.exit(1)

    return OpenAI(api_key=api_key, base_url=base_url)


def call_llm(messages, model="gpt-4o-mini", temperature=0.3, max_retries=2) -> str:
    """
    调用 LLM 生成回复

    Args:
        messages: OpenAI 格式的消息列表
        model: 模型名称
        temperature: 采样温度
        max_retries: 最大重试次数

    Returns:
        LLM 回复的文本内容

    Raises:
        各种 API 异常，会在外层被捕获处理
    """
    client = get_client()
    last_error = None

    for attempt in range(max_retries + 1):
        try:
            response = client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                stream=False
            )
            content = response.choices[0].message.content
            if not content or not content.strip():
                raise ValueError("API 返回了空内容")
            return content.strip()

        except (APITimeoutError, APIConnectionError) as e:
            last_error = e
            if attempt < max_retries:
                print(f"网络超时，正在重试 ({attempt + 1}/{max_retries})...")
                continue
            raise

        except APIError as e:
            last_error = e
            if attempt < max_retries and e.status_code in (429, 500, 502, 503, 504):
                print(f"API 错误 ({e.status_code})，正在重试 ({attempt + 1}/{max_retries})...")
                continue
            raise

    raise last_error if last_error else RuntimeError("LLM 调用失败，已达到最大重试次数")
