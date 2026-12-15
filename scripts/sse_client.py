"""SSE 客户端：连 /api/chat/stream，逐条打印事件。

前端（小程序 / H5）以后就是这么收流的：一行一行读，收到 delta 就往页面追加。

用法：
    .\\.venv\\Scripts\\python.exe scripts\\sse_client.py
    .\\.venv\\Scripts\\python.exe scripts\\sse_client.py "食堂几点开门"
"""

import json
import sys
import time

import httpx

URL = "http://127.0.0.1:8000/api/chat/stream"


def main() -> None:
    question = " ".join(sys.argv[1:]).strip() or "考试作弊怎么处理"
    started = time.perf_counter()
    first_token_at = None
    chars = 0

    print(f"问题：{question}")

    with httpx.stream("POST", URL, json={"question": question, "top_k": 3}, timeout=60) as resp:
        resp.raise_for_status()
        for raw in resp.iter_lines():
            if not raw.startswith("data: "):
                continue
            event = json.loads(raw[len("data: "):])

            if event["type"] == "sources":
                pages = [s["page"] for s in event["sources"]]
                print(f"检索到: 第 {pages} 页  最高分 {event['top_score']}")
            elif event["type"] == "delta":
                if first_token_at is None:
                    first_token_at = time.perf_counter() - started
                chars += len(event["text"])
                print(event["text"], end="", flush=True)
            elif event["type"] == "done":
                total = time.perf_counter() - started
                print(f"\n[首字 {first_token_at:.2f}s / 总 {total:.2f}s / {chars} 字]")
            elif event["type"] == "error":
                print("\n错误:", event["message"])


if __name__ == "__main__":
    main()
