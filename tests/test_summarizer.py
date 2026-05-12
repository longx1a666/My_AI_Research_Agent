"""Summarizer 节点单元测试。"""

from src.nodes.summarizer import _format_search_results, _format_plan


def test_format_search_results():
    """测试搜索结果格式化。"""
    results = [
        {"step_number": 1, "content": "搜索结果 A"},
        {"step_number": 1, "content": "搜索结果 B"},
        {"step_number": 2, "content": "搜索结果 C"},
    ]
    plan = [
        {"step_number": 1, "description": "步骤1", "status": "done"},
        {"step_number": 2, "description": "步骤2", "status": "done"},
    ]
    formatted = _format_search_results(results, plan)
    assert "Step 1" in formatted
    assert "Step 2" in formatted
    assert "搜索结果 A" in formatted
    assert "搜索结果 C" in formatted


def test_format_search_results_empty():
    """测试空结果。"""
    formatted = _format_search_results([], [])
    assert "无搜索结果" in formatted
