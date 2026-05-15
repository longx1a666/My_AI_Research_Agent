"""测试 DeepSeek reasoning_content 的多轮传递是否正常。"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import create_model
from langchain_core.messages import HumanMessage

def main():
    print("=== 测试 1: 单次调用 ===")
    m = create_model()
    r1 = m.invoke([HumanMessage(content="简单回答：1+1=?")])
    print(f"回复: {r1.content}")
    print(f"有 reasoning_content: {'reasoning_content' in r1.additional_kwargs}")
    assert r1.content, "单次调用应返回内容"
    print("测试 1 通过 ✅\n")

    print("=== 测试 2: 多轮调用 ===")
    r2 = m.invoke([
        HumanMessage(content="简单回答：1+1=?"),
        r1,
        HumanMessage(content="那 2+2 呢？")
    ])
    print(f"回复: {r2.content}")
    print(f"有 reasoning_content: {'reasoning_content' in r2.additional_kwargs}")
    assert r2.content, "多轮调用应返回内容"
    print("测试 2 通过 ✅\n")

    print("=== 测试 3: 三轮调用 ===")
    r3 = m.invoke([
        HumanMessage(content="简单回答：1+1=?"),
        r1,
        HumanMessage(content="那 2+2 呢？"),
        r2,
        HumanMessage(content="3+3 呢？")
    ])
    print(f"回复: {r3.content}")
    print(f"有 reasoning_content: {'reasoning_content' in r3.additional_kwargs}")
    assert r3.content, "三轮调用应返回内容"
    print("测试 3 通过 ✅\n")

    print("🎉 所有 reasoning_content 测试通过！")


if __name__ == "__main__":
    main()
