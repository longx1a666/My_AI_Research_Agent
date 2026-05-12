"""Critic 节点单元测试。"""

from src.nodes.critic import _format_plan


def test_format_plan():
    """测试计划格式化。"""
    plan = [
        {"step_number": 1, "description": "搜索基本概念", "status": "done"},
        {"step_number": 2, "description": "查找最新进展", "status": "pending"},
    ]
    result = _format_plan(plan)
    assert "Step 1" in result
    assert "done" in result
    assert "Step 2" in result
    assert "pending" in result


def test_format_plan_empty():
    """测试空计划。"""
    result = _format_plan([])
    assert "无计划" in result
