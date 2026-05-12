"""Graph 路由逻辑单元测试。"""

import pytest
from langgraph.graph import END

from src.graph.router import should_continue


def test_should_continue_approved():
    """测试 critic 批准后路由到 END。"""
    state = {
        "critique": "APPROVED",
        "iteration_count": 1,
    }
    assert should_continue(state) == END


def test_should_continue_lowercase():
    """测试不区分大小写。"""
    state = {
        "critique": "approved",
        "iteration_count": 1,
    }
    assert should_continue(state) == END


def test_should_continue_with_gaps():
    """测试有缺口时路由到 planner。"""
    state = {
        "critique": "需要改进：1. 缺少深度分析",
        "iteration_count": 1,
    }
    assert should_continue(state) == "planner"


def test_should_continue_max_iterations():
    """测试达到最大迭代次数时强制结束。"""
    state = {
        "critique": "需要改进：...",
        "iteration_count": 3,  # max_iterations = 3
    }
    assert should_continue(state) == END
