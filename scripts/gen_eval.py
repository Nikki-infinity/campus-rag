"""从 chunks.jsonl 生成评测集草稿（需要人工审核后使用）。

产出三类题：
- fact       30 条：答案能在单个块里找到
- multi_hop  10 条：需要同时看两个块才能答
- unanswerable 10 条：资料里明确没有的

用法：
    .\\.venv\\Scripts\\python.exe scripts\\gen_eval.py
    .\\.venv\\Scripts\\python.exe scripts\\gen_eval.py --fresh   # 忽略已有草稿，重新生成
"""

import json
import os
import random
import sys
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

ROOT = Path(__file__).resolve().parent.parent
CHUNKS_FILE = ROOT / "data" / "chunks.jsonl"
OUT_FILE = ROOT / "data" / "eval_draft.jsonl"

client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY", "").strip(),
    base_url="https://api.deepseek.com",
)

N_FACT = 30
N_MULTI = 10

FACT_PROMPT = """你是出题人。根据下面的资料写一条“学生可能会问、且资料里能回答”的问题。

要求：
- 问题自然、具体，像真实学生会问的
- 答案只能从资料中提取，尽量简短
- 不要问“这段资料讲了什么”这种
- 只输出 json，不要任何解释

输出格式：
{"question": "...", "answer": "..."}

资料：
"""
MULTI_PROMPT = """你是出题人。下面有两段资料，请写一条“需要同时用到两段资料才能回答”的问题。

要求：
- 问题不能只靠其中一段回答
- 答案要综合两段的信息，简短
- 只输出 json，不要任何解释

输出格式：
{"question": "...", "answer": "..."}

资料一：
"""
UNANSWERABLE = [
    "食堂几点开门？",
    "宿舍 WiFi 密码是多少？",
    "快递站在哪？",
    "校园卡怎么充值？",
    "校车多久一班？",
    "体育馆怎么预约？",
    "宿舍几点熄灯？",
    "哪个食堂最好吃？",
    "校园网一个月多少钱？",
    "学校理发店几点关门？",
]


def ask(prompt: str) -> dict:
    for _ in range(2):
        resp = client.chat.completions.create(
            model="deepseek-chat",
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            temperature=0.8,
        )
        try:
            return json.loads(resp.choices[0].message.content)
        except json.JSONDecodeError:
            continue
    return {}


def main() -> None:
    rows = [json.loads(l) for l in CHUNKS_FILE.open(encoding="utf-8")]
    rows = [r for r in rows if r["chars"] >= 200]
    random.seed(20261215)

    out = []

    # 1) fact
    for i, r in enumerate(random.sample(rows, N_FACT), start=1):
        qa = ask(FACT_PROMPT + r["text"])
        if "question" in qa and "answer" in qa:
            out.append({
                "id": f"f{i:02d}",
                "type": "fact",
                "question": qa["question"],
                "answerable": True,
                "reference_answer": qa["answer"],
                "source_pages": [r["page"]],
            })
            print(f"fact {i:02d} ok  第 {r['page']} 页")

    # 2) multi_hop
    pairs = [(rows[a], rows[b]) for a, b in
             (random.sample(range(len(rows)), 2) for _ in range(N_MULTI))]
    for i, (a, b) in enumerate(pairs, start=1):
        qa = ask(MULTI_PROMPT + a["text"] + "\n\n资料二：\n" + b["text"])
        if "question" in qa and "answer" in qa:
            out.append({
                "id": f"m{i:02d}",
                "type": "multi_hop",
                "question": qa["question"],
                "answerable": True,
                "reference_answer": qa["answer"],
                "source_pages": sorted({a["page"], b["page"]}),
            })
            print(f"multi {i:02d} ok  第 {a['page']}/{b['page']} 页")

    # 3) unanswerable
    for i, q in enumerate(UNANSWERABLE, start=1):
        out.append({
            "id": f"u{i:02d}",
            "type": "unanswerable",
            "question": q,
            "answerable": False,
            "reference_answer": "资料中未提及",
            "source_pages": [],
        })

    with OUT_FILE.open("w", encoding="utf-8") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    print(f"\n共生成 {len(out)} 条 → {OUT_FILE}")
    print(f"fact={sum(1 for r in out if r['type']=='fact')} "
          f"multi={sum(1 for r in out if r['type']=='multi_hop')} "
          f"unanswerable={sum(1 for r in out if r['type']=='unanswerable')}")


if __name__ == "__main__":
    main()
