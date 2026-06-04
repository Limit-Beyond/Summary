"""
端到端模拟测试：mock LLM 调用，验证完整 pipeline

运行方式：
    python test_e2e.py

说明：此测试不调用真实 API，使用 mock 数据模拟 LLM 返回，
      验证从事件输入 → prompt 构建 → LLM 调用 → JSON 解析 → 结果输出的完整链路。
"""
import json
import sys
from unittest.mock import patch


def mock_llm_response(*args, **kwargs):
    """模拟 LLM 返回的 JSON 字符串"""
    return json.dumps({
        "summary": "今天完成了代码重构和文档编写，整体效率较高",
        "achievements": [
            "完成了核心模块的重构",
            "编写了 Phase 1 的需求文档",
            "修复了 3 个历史 bug"
        ],
        "improvements": [
            "上午开会时间较长，可以尝试压缩",
            "代码 review 可以更及时"
        ],
        "tomorrow_focus": [
            "完成单元测试编写",
            "开始 Phase 2 的技术调研",
            "参加下午的架构评审会"
        ]
    }, ensure_ascii=False)


def test_e2e_full_pipeline():
    """测试完整链路：mock LLM，验证输入到输出"""
    print("[TEST] 端到端模拟测试开始...")
    print("-" * 40)

    # 模拟用户输入的事件
    events = [
        {"time": "09:00", "title": "晨会同步项目进度", "status": "已完成", "note": "讨论了 Phase 2 排期"},
        {"time": "10:30", "title": "重构 summarizer 模块", "status": "已完成", "note": "提取了独立函数"},
        {"time": "14:00", "title": "编写需求文档", "status": "已完成", "note": "need.md Phase 1"},
        {"time": "16:00", "title": "修复 JSON 解析 bug", "status": "已完成", "note": "safe_parse_json 边界情况"},
    ]

    # Mock LLM 调用
    with patch("summarizer.call_llm", side_effect=mock_llm_response):
        from summarizer import generate_summary
        result = generate_summary(events)

    # 验证返回结构
    assert "summary" in result, "缺少 summary 字段"
    assert "achievements" in result, "缺少 achievements 字段"
    assert "improvements" in result, "缺少 improvements 字段"
    assert "tomorrow_focus" in result, "缺少 tomorrow_focus 字段"

    # 验证字段类型
    assert isinstance(result["summary"], str), "summary 应为字符串"
    assert isinstance(result["achievements"], list), "achievements 应为列表"
    assert isinstance(result["improvements"], list), "improvements 应为列表"
    assert isinstance(result["tomorrow_focus"], list), "tomorrow_focus 应为列表"

    # 验证内容非空
    assert len(result["summary"]) > 0, "summary 不应为空"
    assert len(result["achievements"]) > 0, "achievements 不应为空"
    assert len(result["improvements"]) > 0, "improvements 不应为空"
    assert len(result["tomorrow_focus"]) > 0, "tomorrow_focus 不应为空"

    # 验证 debug 字段
    assert "_raw" in result, "缺少 _raw 调试字段"

    # 打印结果
    print("\n生成的总结：")
    display = {k: v for k, v in result.items() if not k.startswith("_")}
    print(json.dumps(display, ensure_ascii=False, indent=2))

    print(f"\n统计：")
    print(f"  - summary: {len(result['summary'])} 字")
    print(f"  - achievements: {len(result['achievements'])} 项")
    print(f"  - improvements: {len(result['improvements'])} 项")
    print(f"  - tomorrow_focus: {len(result['tomorrow_focus'])} 项")

    print("\n" + "-" * 40)
    print("[PASS] 端到端模拟测试通过！")
    return True


def test_e2e_with_markdown_response():
    """测试 LLM 返回 markdown 代码块格式的容错处理"""
    print("\n[TEST] markdown 格式容错测试开始...")
    print("-" * 40)

    events = [{"time": "10:00", "title": "测试 markdown", "status": "已完成", "note": ""}]

    def mock_md_response(*args, **kwargs):
        return '```json\n{"summary": "md test", "achievements": ["a"], "improvements": ["b"], "tomorrow_focus": ["c"]}\n```'

    with patch("summarizer.call_llm", side_effect=mock_md_response):
        from summarizer import generate_summary
        result = generate_summary(events)

    assert result["summary"] == "md test"
    print("[PASS] markdown 格式容错测试通过！")
    return True


def test_e2e_with_extra_text():
    """测试 LLM 返回 JSON 夹杂额外文本的容错处理"""
    print("\n[TEST] 额外文本容错测试开始...")
    print("-" * 40)

    events = [{"time": "11:00", "title": "测试 extra text", "status": "已完成", "note": ""}]

    def mock_extra_response(*args, **kwargs):
        return '好的，以下是总结：\n\n{"summary": "extra test", "achievements": ["a"], "improvements": ["b"], "tomorrow_focus": ["c"]}\n\n希望对你有帮助！'

    with patch("summarizer.call_llm", side_effect=mock_extra_response):
        from summarizer import generate_summary
        result = generate_summary(events)

    assert result["summary"] == "extra test"
    print("[PASS] 额外文本容错测试通过！")
    return True


def test_e2e_empty_events():
    """测试空事件列表的异常处理"""
    print("\n[TEST] 空事件列表异常测试开始...")
    print("-" * 40)

    try:
        from summarizer import generate_summary
        generate_summary([])
        print("[FAIL] 应该抛出异常")
        return False
    except ValueError as e:
        assert "不能为空" in str(e)
        print(f"[PASS] 正确捕获异常：{e}")
        return True


if __name__ == "__main__":
    tests = [
        test_e2e_full_pipeline,
        test_e2e_with_markdown_response,
        test_e2e_with_extra_text,
        test_e2e_empty_events,
    ]

    passed = 0
    failed = 0

    for test in tests:
        try:
            if test():
                passed += 1
            else:
                failed += 1
        except Exception as e:
            print(f"[FAIL] {test.__name__}: {e}")
            failed += 1

    print("\n" + "=" * 40)
    print(f"端到端测试完成：{passed} 通过，{failed} 失败")
    sys.exit(0 if failed == 0 else 1)
