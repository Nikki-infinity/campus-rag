"""把 chunks.jsonl 向量化，写入 Chroma。

用法：
    .\\.venv\\Scripts\\python.exe scripts\\ingest.py            # 全部入库
    .\\.venv\\Scripts\\python.exe scripts\\ingest.py --limit 8  # 只入 8 块，先试水
"""

import json
import os
import sys
import time
from pathlib import Path

import chromadb
from dotenv import load_dotenv
from openai import OpenAI

ROOT = Path(__file__).resolve().parent.parent
CHUNKS_FILE = ROOT / "data" / "chunks.jsonl"
DB_DIR = ROOT / "data" / "chroma"

COLLECTION = "campus_handbook"   # 名字必须 3~512 字符，只允许 [a-zA-Z0-9._-]
EMBED_MODEL = "BAAI/bge-m3"      # 1024 维；换模型必须重建整个库
BATCH = 16

load_dotenv()
api_key = os.getenv("SILICONFLOW_API_KEY", "").strip()
if not api_key or "你的" in api_key:
    raise SystemExit("缺少 SILICONFLOW_API_KEY：在 .env 里加一行 SILICONFLOW_API_KEY=sk-...")

client = OpenAI(api_key=api_key, base_url="https://api.siliconflow.cn/v1")


def embed(texts: list[str]) -> list[list[float]]:
    resp = client.embeddings.create(model=EMBED_MODEL, input=texts)
    return [d.embedding for d in resp.data]


def main() -> None:
    limit = None
    if "--limit" in sys.argv:
        limit = int(sys.argv[sys.argv.index("--limit") + 1])

    if not CHUNKS_FILE.exists():
        raise SystemExit(f"没有切分结果：先跑 scripts\\chunk_pdf.py\n期望文件：{CHUNKS_FILE}")

    rows = [json.loads(line) for line in CHUNKS_FILE.open(encoding="utf-8")]
    if limit:
        rows = rows[:limit]
    print(f"待入库: {len(rows)} 块")
    print(f"模型: {EMBED_MODEL}")

    db = chromadb.PersistentClient(path=str(DB_DIR))
    col = db.get_or_create_collection(COLLECTION, metadata={"hnsw:space": "cosine"})

    started = time.perf_counter()
    dims = None
    for i in range(0, len(rows), BATCH):
        batch = rows[i:i + BATCH]
        vectors = embed([r["text"] for r in batch])
        if dims is None:
            dims = len(vectors[0])

        col.upsert(
            ids=[r["id"] for r in batch],
            documents=[r["text"] for r in batch],
            embeddings=vectors,
            metadatas=[{"doc": r["doc"], "page": r["page"], "chars": r["chars"]} for r in batch],
        )

        done = min(i + BATCH, len(rows))
        print(f"  已入库 {done}/{len(rows)}  ({done * 100 // len(rows)}%)")

    elapsed = time.perf_counter() - started
    print(f"\n完成：{col.count()} 条向量，维度 {dims}，耗时 {elapsed:.1f}s")
    print(f"向量库位置：{DB_DIR}")


if __name__ == "__main__":
    main()
