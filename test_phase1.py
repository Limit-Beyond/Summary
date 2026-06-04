"""
Phase 1 单元测试
验证不依赖 LLM API 的核心逻辑
"""
import json
import sys

from prompts import build_messages, build_user_message, SYSTEM_PROMPT
from utils import safe_parse_json
from cli import _normalize_events


def test_build_messages():
    events = [
        {"time": "09:00", "title": "开会", "status": "已完成", "note": "讨论项目进度"},
        {"time": "14:00", "title": "写代码", "status": "进行中", "note": ""},
    ]
    messages = build_messages(events)
    assert len(messages) == 2
    assert messages[0]["role"] == "system"
    assert messages[1]["role"] == "user"
    assert "开会" in messages[1]["content"]
    assert "写代码" in messages[1]["content"]
    print("[PASS] test_build_messages")


def test_safe_parse_json_direct():
    text = '{"summary": "今天很好", "achievements": ["完成了任务"]}'
    result = safe_parse_json(text)
    assert result["summary"] == "今天很好"
    print("[PASS] test_safe_parse_json_direct")


def test_safe_parse_json_with_markdown():
    text = '```json\n{"summary": "测试", "achievements": []}\n```'
    result = safe_parse_json(text)
    assert result["summary"] == "测试"
    print("[PASS] test_safe_parse_json_with_markdown")


def test_safe_parse_json_extract():
    text = 'AI 说：\n\n{"summary": "提取测试", "achievements": ["a"], "improvements": [], "tomorrow_focus": []}\n\n希望对你有帮助！'
    result = safe_parse_json(text)
    assert result["summary"] == "提取测试"
    print("[PASS] test_safe_parse_json_extract")


def test_safe_parse_json_empty():
    try:
        safe_parse_json("")
        assert False, "应该抛出异常"
    except ValueError:
        pass
    print("[PASS] test_safe_parse_json_empty")


def test_normalize_events():
    raw = [
        {"title": "有效事件", "time": "10:00"},
        {"note": "缺少标题"},
        "无效类型",
        {"title": "", "time": "11:00"},
    ]
    result = _normalize_events(raw)
    assert len(result) == 1
    assert result[0]["title"] == "有效事件"
    assert result[0]["status"] == "已完成"  # 默认值
    print("[PASS] test_normalize_events")


def test_summarizer_validation():
    from summarizer import _ensure_list
    assert _ensure_list(["a", "b"]) == ["a", "b"]
    assert _ensure_list(None) == []
    assert _ensure_list("single") == ["single"]
    print("[PASS] test_summarizer_validation")


def run_all_tests():
    tests = [
        test_build_messages,
        test_safe_parse_json_direct,
        test_safe_parse_json_with_markdown,
        test_safe_parse_json_extract,
        test_safe_parse_json_empty,
        test_normalize_events,
        test_summarizer_validation,
    ]

    passed = 0
    failed = 0

    for test in tests:
        try:
            test()
            passed += 1
        except Exception as e:
            print(f"[FAIL] {test.__name__}: {e}")
            failed += 1

    print(f"\n{'=' * 40}")
    print(f"测试完成：{passed} 通过，{failed} 失败")
    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
