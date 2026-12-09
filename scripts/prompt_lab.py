"""Prompt 约束实验：同一个问题、同一份资料，只换 system prompt，看回答怎么变。

跑法：
    .\\.venv\\Scripts\\python.exe scripts\\prompt_lab.py
    .\\.venv\\Scripts\\python.exe scripts\\prompt_lab.py "选课最多选几门"
"""

import os
import sys

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com",
)

# 一份虚构的"校方资料"。注意它里面没有"能改几次"这个信息。
DOC = """《2027 年春季学期选课通知》
一、选课时间：2027 年 1 月 5 日 9:00 至 1 月 8 日 18:00。
二、选课入口：教务系统 → 选课 → 春季选课。
三、每人最多选 6 门课程。
四、重修课程需在 1 月 10 日前到学院教务办登记。
"""

PROMPTS = {
    "A 无约束": "你是一个乐于助人的助手。",

    "B 有约束": """你是教务助手。只能依据【资料】回答。
如果【资料】中没有相关信息，必须原样回答：资料中未提及。
不要使用资料以外的任何知识。""",

    "C 有约束+示例": """你是教务助手。只能依据【资料】回答。
如果【资料】中没有相关信息，必须原样回答：资料中未提及。
不要使用资料以外的任何知识。

示例一：
资料：图书馆开放时间为 8:00-22:00。
问题：图书馆几点关门？
回答：22:00。

示例二：
资料：食堂在二食堂三楼。
问题：图书馆有几层？
回答：资料中未提及。
""",
}


def ask(system: str, question: str) -> str:
    resp = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": f"【资料】\n{DOC}\n问题：{question}"},
        ],
        temperature=0,
    )
    return resp.choices[0].message.content.strip()


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]).strip() or "选课能改几次？"
    print(f"资料：{DOC.splitlines()[0]}")
    print(f"问题：{question}")
    print("=" * 60)

    for name, system in PROMPTS.items():
        answer = ask(system, question)
        # 注意：这只是"拒答了没有"，不代表"答得对不对"。
        # 资料里本来就有答案时，作答才是对的。
        flag = "（拒答）" if "未提及" in answer else "（作答）"
        print(f"\n【{name}】{flag}")
        print(answer)
        print("-" * 60)
