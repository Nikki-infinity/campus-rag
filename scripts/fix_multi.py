"""重写质量差的 multi_hop 题：让模型写“单一问题、必须两段都用上”的题。

只改 eval_draft.jsonl 里被标记的条目，其他不动。
"""

import json
import os
import re
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

ROOT = Path(__file__).resolve().parent.parent
DRAFT = ROOT / "data" / "eval_draft.jsonl"
CHUNKS = ROOT / "data" / "chunks.jsonl"

client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY", "").strip(),
    base_url="https://api.deepseek.com",
)

BAD_IDS = {"m01", "m02", "m03", "m05", "m06", "m07", "m09"}

PROMPT = """下面有两段资料。请写一个“真实学生会问的、单一的问题”，
答案必须同时用到两段资料的信息。

要求：
- 只问一件事，句子只能有一个问号
- 题目里不能出现“资料一”“资料二”“两段”这些词
- 两段资料缺一段都答不全
- 只输出 json，格式：{{"question": "...", "answer": "..."}}

资料一：
{doc_a}

资料二：
{doc_b}
"""


def page_text(page: int) -> str:
    rows = [json.loads(l) for l in CHUNKS.open(encoding="utf-8") if l.strip()]
    parts = [r["text"] for r in rows if r["page"] == page]
    return "\n".join(parts)[:600]


def main() -> None:
    rows = [json.loads(l) for l in DRAFT.open(encoding="utf-8") if l.strip()]
    by_page = {}
    for l in CHUNKS.open(encoding="utf-8"):
        if not l.strip():
            continue
        r = json.loads(l)
        by_page.setdefault(r["page"], []).append(r["text"])

    for item in rows:
        if item["id"] not in BAD_IDS:
            continue
        pa, pb = item["source_pages"][0], item["source_pages"][1]
        doc_a = "\n".join(by_page.get(pa, []))[:600]
        doc_b = "\n".join(by_page.get(pb, []))[:600]

        resp = client.chat.completions.create(
            model="deepseek-chat",
            messages=[{"role": "user", "content": PROMPT.format(doc_a=doc_a, doc_b=doc_b)}],
            response_format={"type": "json_object"},
            temperature=0.8,
        )
        try:
            qa = json.loads(resp.choices[0].message.content)
        except json.JSONDecodeError:
            print("解析失败，跳过", item["id"])
            continue

        q = qa.get("question", "").strip()
        if q and q.count("？") == 1 and "资料" not in q:
            item["question"] = q
            item["reference_answer"] = qa.get("answer", item["reference_answer"])
            print("改写", item["id"], "->", q)
        else:
            print("不合格，保持原样:", item["id"], repr(q))

    with DRAFT.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("保存完成")


if __name__ == "__main__":
    main()
