"""
后端 API 集成测试（Mock LLM，不消耗 token）
"""
import asyncio
import json
from unittest.mock import patch

import httpx


async def test_summarize_sse():
    """测试 SSE 总结生成接口"""
    print("[TEST] 测试 /api/summarize SSE 接口...")

    def mock_stream(*args, **kwargs):
        chunks = [
            '{"summary": "今天完成了代码重构和文档编写"',
            ', "achievements": ["完成核心模块重构", "编写需求文档"',
            '], "improvements": ["开会时间较长"',
            '], "tomorrow_focus": ["编写单元测试"',
            ']}',
        ]
        async def _gen():
            for c in chunks:
                yield c
        return _gen()

    # 启动服务器（使用 TestClient 替代真实 HTTP）
    from fastapi.testclient import TestClient
    from main import app

    with patch("services.summarizer.call_llm_stream", side_effect=mock_stream):
        client = TestClient(app)
        resp = client.post("/api/summarize", json={
            "events": [
                {"time": "09:00", "title": "晨会", "status": "已完成", "note": ""},
                {"time": "10:30", "title": "写代码", "status": "已完成", "note": ""},
            ],
            "lang": "zh"
        })

    assert resp.status_code == 200, f"状态码错误: {resp.status_code}"

    # 解析 SSE 响应
    text = resp.text
    print(f"SSE 响应:\n{text}")

    assert "data:" in text
    assert "[DONE]" in text

    print("[PASS] SSE 接口测试通过")
    return True


async def test_history_crud():
    """测试历史记录 CRUD"""
    print("\n[TEST] 测试历史记录 CRUD...")

    from fastapi.testclient import TestClient
    from main import app
    from database import engine
    from models import Base

    # 清理数据库，确保测试独立
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    client = TestClient(app)

    # 1. 列表为空
    resp = client.get("/api/history")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 0

    # 2. 先创建一条记录（通过 summarize）
    def mock_stream(*args, **kwargs):
        async def _gen():
            yield '{"summary": "test", "achievements": [], "improvements": [], "tomorrow_focus": []}'
        return _gen()

    with patch("services.summarizer.call_llm_stream", side_effect=mock_stream):
        resp = client.post("/api/summarize", json={
            "events": [{"title": "test"}],
            "lang": "zh"
        })
        assert resp.status_code == 200

    # 3. 再次查询，应该有一条
    resp = client.get("/api/history")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 1
    assert len(data["items"]) == 1

    # 4. 查询详情
    item_id = data["items"][0]["id"]
    resp = client.get(f"/api/history/{item_id}")
    assert resp.status_code == 200
    detail = resp.json()
    assert detail["id"] == item_id
    assert "events_json" in detail
    assert "summary_json" in detail

    print("[PASS] 历史记录 CRUD 测试通过")
    return True


async def main():
    tests = [test_summarize_sse, test_history_crud]
    passed = 0
    failed = 0

    for test in tests:
        try:
            if await test():
                passed += 1
        except Exception as e:
            print(f"[FAIL] {test.__name__}: {e}")
            failed += 1

    print(f"\n{'=' * 40}")
    print(f"API 测试完成：{passed} 通过，{failed} 失败")
    return failed == 0


if __name__ == "__main__":
    import sys
    ok = asyncio.run(main())
    sys.exit(0 if ok else 1)
