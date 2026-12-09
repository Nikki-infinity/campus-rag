"""命令行流式聊天：问题从命令行参数进来，回答逐字打印。

用法：
    .\\.venv\\Scripts\\python.exe scripts\\chat.py "什么是RAG"
    .\\.venv\\Scripts\\python.exe scripts\\chat.py          （然后按提示输入）
"""

import sys
import time

from dotenv import load_dotenv
from openai import OpenAI
import os

load_dotenv()

client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com",
)

SYSTEM_PROMPT = "你是一个简洁的中文助手。回答控制在三句话以内。"


def ask(question: str) -> None:
    started = time.perf_counter()
    first_token_at = None

    stream = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": question},
        ],
        stream=True,
    )

    for chunk in stream:
        if not chunk.choices:
            continue
        piece = chunk.choices[0].delta.content
        if not piece:
            continue
        if first_token_at is None:
            first_token_at = time.perf_counter() - started
        print(piece, end="", flush=True)

    total = time.perf_counter() - started
    print()
    print(f"[首字 {first_token_at:.2f}s / 总耗时 {total:.2f}s]")


if __name__ == "__main__":
    q = " ".join(sys.argv[1:]).strip()
    if not q:
        q = input("你问：").strip()
    if not q:
        raise SystemExit("问题是空的")
    ask(q)
