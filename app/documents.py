"""文档列表：从切分结果 chunks.jsonl 汇总每个文档的页数 / 块数 / 字数。

为什么不用单独建数据库表？
  目前只有一个知识库、几百个块，读一次 JSONL 只要几毫秒。
  等文档多了（几百个）再考虑建 documents 表，现在不提前优化。
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHUNKS_FILE = ROOT / "data" / "chunks.jsonl"


def list_documents() -> list[dict]:
    if not CHUNKS_FILE.exists():
        return []

    stats: dict[str, dict] = {}
    for line in CHUNKS_FILE.open(encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        row = json.loads(line)
        item = stats.setdefault(
            row["doc"],
            {"doc": row["doc"], "pages": set(), "chunks": 0, "chars": 0},
        )
        item["pages"].add(row["page"])
        item["chunks"] += 1
        item["chars"] += row.get("chars", 0)

    return [
        {"doc": it["doc"], "pages": len(it["pages"]), "chunks": it["chunks"], "chars": it["chars"]}
        for it in stats.values()
    ]
