"""Planner 节点单元测试。"""

from unittest.mock import MagicMock, patch

from src.nodes.planner import _parse_plan


def test_parse_plan_json_block():
    """测试解析 JSON 代码块格式的计划。"""
    content = """```json
{
  "steps": [
    {"step_number": 1, "description": "搜索基本概念"},
    {"step_number": 2, "description": "查找最新进展"}
  ]
}
```"""
    result = _parse_plan(content)
    assert len(result) == 2
    assert result[0]["step_number"] == 1
    assert result[0]["status"] == "pending"
    assert result[1]["description"] == "查找最新进展"


def test_parse_plan_plain_text():
    """测试解析纯文本回退。"""
    content = "这是一段纯文本描述"
    result = _parse_plan(content)
    assert len(result) == 1
    assert result[0]["step_number"] == 1
    assert result[0]["status"] == "pending"


def test_parse_plan_empty():
    """测试空计划返回默认步骤。"""
    content = "{}"
    result = _parse_plan(content)
    assert len(result) == 1
    assert result[0]["status"] == "pending"
