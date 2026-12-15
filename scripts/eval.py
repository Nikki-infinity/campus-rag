"""评测：跑 data/eval_set.jsonl，算指标，输出报告。

用法：
    .\\.venv\\Scripts\\python.exe scripts\\eval.py
    .\\.venv\\Scripts\\python.exe scripts\\eval.py --limit 10
    .\\.venv\\Scripts\\python.exe scripts\\eval.py --top-k 5 --tag topk5

--tag 用于保存不同实验的结果，便于对比：
    data/eval_results_<tag>.jsonl / data/eval_report_<tag>.md
"""

import json
import math
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv
from openai import OpenAI

from app import rag

load_dotenv()

EVAL_FILE = ROOT / "eval" / "eval_set.jsonl"
judge_client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY", "").strip(),
    base_url="https://api.deepseek.com",
)

JUDGE_PROMPT = """判断模型回答与参考答案在语义上是否一致（允许换说法，不要求逐字相同）。
只输出 json：{{"match": true 或 false, "reason": "一句话理由"}}

问题：{question}
参考答案：{reference}
模型回答：{answer}
"""


def run_stream(question: str, top_k: int) -> dict:
    started = time.perf_counter()
    first_token_at = None
    answer = ""
    sources = []
    refused = False

    for event in rag.answer_stream(question, top_k):
        if event["type"] == "sources":
            sources = event.get("sources", [])
        elif event["type"] == "delta":
            if first_token_at is None:
                first_token_at = time.perf_counter() - started
            answer += event["text"]
        elif event["type"] == "done":
            refused = bool(event.get("refused"))

    return {
        "answer": answer,
        "sources": sources,
        "refused": refused,
        "first_token_s": round(first_token_at or 0, 3),
        "total_s": round(time.perf_counter() - started, 3),
    }


def judge(question: str, reference: str, answer: str) -> bool:
    resp = judge_client.chat.completions.create(
        model="deepseek-chat",
        messages=[{"role": "user", "content": JUDGE_PROMPT.format(
            question=question, reference=reference, answer=answer)}],
        response_format={"type": "json_object"},
        temperature=0,
    )
    try:
        return bool(json.loads(resp.choices[0].message.content).get("match"))
    except json.JSONDecodeError:
        return False


def p95(values: list[float]) -> float:
    if not values:
        return 0.0
    s = sorted(values)
    return s[max(0, math.ceil(0.95 * len(s)) - 1)]


def arg_value(name: str, default=None, cast=str):
    if name in sys.argv:
        return cast(sys.argv[sys.argv.index(name) + 1])
    return default


def main() -> None:
    rows = [json.loads(l) for l in EVAL_FILE.open(encoding="utf-8") if l.strip()]

    limit = arg_value("--limit", None, int)
    if limit:
        rows = rows[:limit]

    top_k = arg_value("--top-k", 5, int)
    tag = arg_value("--tag", "", str)

    suffix = f"_{tag}" if tag else ""
    result_file = ROOT / "eval" / f"eval_results{suffix}.jsonl"
    report_file = ROOT / "eval" / f"eval_report{suffix}.md"

    results = []
    for i, item in enumerate(rows, 1):
        out = run_stream(item["question"], top_k)
        match = None
        if item["answerable"]:
            match = judge(item["question"], item["reference_answer"], out["answer"]) if not out["refused"] else False
        results.append({**item, **out, "match": match, "top_k": top_k})
        print(f"[{i}/{len(rows)}] {item['id']} {item['type']:<11} "
              f"refused={out['refused']} first={out['first_token_s']}s "
              f"match={match}")

    with result_file.open("w", encoding="utf-8") as f:
        for r in results:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    ans = [r for r in results if r["answerable"]]
    unans = [r for r in results if not r["answerable"]]
    answered = [r for r in ans if not r["refused"]]

    accuracy = sum(1 for r in ans if r["match"]) / len(ans) if ans else 0
    cite_hit = (
        sum(1 for r in answered
            if any(s["page"] in r["source_pages"] for s in r["sources"])) / len(answered)
        if answered else 0
    )
    refusal_acc = sum(1 for r in unans if r["refused"]) / len(unans) if unans else 0
    first_p95 = p95([r["first_token_s"] for r in ans if r["first_token_s"] > 0])

    report = f"""# 评测报告

评测集：{EVAL_FILE.name}（{len(results)} 条） · top_k={top_k}

| 指标 | 本系统 | 任务书目标 |
|---|---|---|
| 回答准确率 | {accuracy:.1%} | ≥ 80% |
| 引用命中率 | {cite_hit:.1%} | ≥ 85% |
| 拒答准确率 | {refusal_acc:.1%} | ≥ 80% |
| 首字延迟 P95 | {first_p95:.2f}s | ≤ 2s |

- 有答案题 {len(ans)} 条，其中被误拒 {sum(1 for r in ans if r['refused'])} 条
- 无答案题 {len(unans)} 条
- 明细见 {result_file.name}
"""
    report_file.write_text(report, encoding="utf-8")
    print("\n" + report)
    print(f"报告已写入：{report_file}")


if __name__ == "__main__":
    main()
