"""
每日总结生成器 - 命令行入口

运行方式：
    交互模式：python cli.py
    JSON 模式：python cli.py --json '[{"title":"写代码"}]'
    文件模式：python cli.py --file events.json

环境配置：
    1. 复制 .env.example 为 .env
    2. 在 .env 中填入 OPENAI_API_KEY
    3. 可选：修改 OPENAI_BASE_URL 使用其他兼容接口（如 DeepSeek）
"""
from dotenv import load_dotenv

# 尽早加载环境变量
load_dotenv()

import argparse
import json
import os
import sys
import traceback

from summarizer import generate_summary
from utils import input_events


def print_welcome():
    """打印欢迎信息"""
    print("=" * 40)
    print("  每日总结生成器（命令行版）")
    print("=" * 40)
    print()
    print("本工具将基于你输入的今日事件，调用 AI 生成结构化日总结。")
    print()


def print_result(result: dict):
    """格式化打印总结结果"""
    # 去除调试字段
    display = {k: v for k, v in result.items() if not k.startswith("_")}

    print("\n" + "=" * 40)
    print("  你的日总结")
    print("=" * 40)
    print(json.dumps(display, ensure_ascii=False, indent=2))
    print("=" * 40)

    # 统计信息
    achievements = display.get("achievements", [])
    improvements = display.get("improvements", [])
    tomorrow = display.get("tomorrow_focus", [])

    print(f"\n统计：{len(achievements)} 项成就，{len(improvements)} 项改进，{len(tomorrow)} 项明日重点")


def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description="AI 每日总结生成器",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例：
  python cli.py                          # 交互模式
  python cli.py --json '[{"title":"写代码"}]'  # 直接传入 JSON
  python cli.py --file events.json       # 从文件读取事件
        """
    )
    parser.add_argument(
        "--json", "-j",
        type=str,
        help="直接传入事件 JSON 数组字符串"
    )
    parser.add_argument(
        "--file", "-f",
        type=str,
        help="从 JSON 文件读取事件列表"
    )
    parser.add_argument(
        "--model", "-m",
        type=str,
        default=None,
        help="指定模型名称（如 gpt-4o-mini, deepseek-chat）"
    )
    parser.add_argument(
        "--output", "-o",
        type=str,
        help="将结果保存到指定 JSON 文件"
    )
    return parser.parse_args()


def load_events_from_args(args) -> list[dict]:
    """根据命令行参数加载事件列表"""
    if args.json:
        try:
            events = json.loads(args.json)
            if not isinstance(events, list):
                raise ValueError("--json 参数必须是 JSON 数组")
            return _normalize_events(events)
        except json.JSONDecodeError as e:
            print(f"JSON 解析错误：{e}")
            sys.exit(1)

    if args.file:
        try:
            with open(args.file, "r", encoding="utf-8") as f:
                events = json.load(f)
            if not isinstance(events, list):
                raise ValueError("文件中必须是 JSON 数组")
            return _normalize_events(events)
        except FileNotFoundError:
            print(f"文件未找到：{args.file}")
            sys.exit(1)
        except json.JSONDecodeError as e:
            print(f"文件 JSON 格式错误：{e}")
            sys.exit(1)

    return None  # 表示使用交互模式


def _normalize_events(events: list) -> list[dict]:
    """标准化事件列表，补充缺失字段并过滤无效项"""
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


def main():
    """主入口"""
    args = parse_args()

    # 尝试从参数加载事件
    events = load_events_from_args(args)

    if events is None:
        # 交互模式
        print_welcome()
        events = input_events()

    if not events:
        print("没有输入事件，退出。")
        sys.exit(0)

    print(f"\n共收集到 {len(events)} 条事件，正在调用 AI 生成总结...")
    print("这可能需要几秒钟，请稍候...\n")

    try:
        result = generate_summary(events, model=args.model)
        print_result(result)

        # 保存到文件
        if args.output:
            display = {k: v for k, v in result.items() if not k.startswith("_")}
            with open(args.output, "w", encoding="utf-8") as f:
                json.dump(display, f, ensure_ascii=False, indent=2)
            print(f"\n结果已保存到：{args.output}")

    except ValueError as e:
        print(f"\n输入或解析错误：{e}")
        sys.exit(1)

    except Exception as e:
        print(f"\n生成失败：{e}")
        # 调试模式下打印完整堆栈
        if os.getenv("DEBUG"):
            traceback.print_exc()
        sys.exit(1)

    print("\n总结生成完毕！")


if __name__ == "__main__":
    main()
