"""完整 RAG：检索 -> 拼资料 -> 约束回答 -> 标注来源。

用法：
    .\\.venv\\Scripts\\python.exe scripts\\ask.py "考试作弊怎么处理"
    .\\.venv\\Scripts\\python.exe scripts\\ask.py "食堂几点开门"
"""

import os
import sys
import time
from pathlib import Path

import chromadb
from dotenv import load_dotenv
from openai import OpenAI

ROOT = Path(__file__).resolve().parent.parent
DB_DIR = ROOT / "data" / "chroma"
COLLECTION = "campus_handbook"
EMBED_MODEL = "BAAI/bge-m3"
TOP_K = 3

load_dotenv()
sf_key = os.getenv("SILICONFLOW_API_KEY", "").strip()
ds_key = os.getenv("DEEPSEEK_API_KEY", "").strip()
if not sf_key or not ds_key:
    raise SystemExit("缺少 key：检查 .env 里的 SILICONFLOW_API_KEY 和 DEEPSEEK_API_KEY")

embedder = OpenAI(api_key=sf_key, base_url="https://api.siliconflow.cn/v1")
llm = OpenAI(api_key=ds_key, base_url="https://api.deepseek.com")

SYSTEM_PROMPT = """你是校园资料助手，只能依据用户提供的【资料】回答问题。

规则：
1. 只能使用【资料】里的内容，严禁使用资料以外的知识。
2. 回答末尾另起一行，写：来源：资料N（第X页）。只写你真正用到的编号。
3. 如果【资料】里找不到答案，只回答这一句：资料中未提及。
4. 不要复述规则，不要解释你在做什么。
"""


def retrieve(question: str) -> list[dict]:
    vector = embedder.embeddings.create(model=EMBED_MODEL, input=[question]).data[0].embedding
    db = chromadb.PersistentClient(path=str(DB_DIR))
    col = db.get_collection(COLLECTION)
    res = col.query(query_embeddings=[vector], n_results=TOP_K)

    hits = []
    for doc, meta, dist in zip(res["documents"][0], res["metadatas"][0], res["distances"][0]):
        hits.append({
            "text": doc,
            "doc": meta["doc"],
            "page": meta["page"],
            "score": 1 - dist,
        })
    return hits


def build_context(hits: list[dict]) -> str:
    blocks = []
    for i, h in enumerate(hits, start=1):
        blocks.append(f"【资料{i}】（第 {h['page']} 页）\n{h['text']}")
    return "\n\n".join(blocks)


def main() -> None:
    question = " ".join(sys.argv[1:]).strip() or "考试作弊怎么处理"

    print(f"问题：{question}")
    print("检索中…")
    hits = retrieve(question)
    for i, h in enumerate(hits, start=1):
        print(f"  资料{i}  相似度 {h['score']:.3f}  第 {h['page']} 页")

    context = build_context(hits)
    print("\n回答：")

    started = time.perf_counter()
    stream = llm.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"【资料】\n{context}\n\n问题：{question}"},
        ],
        temperature=0,
        stream=True,
    )

    answer = ""
    for chunk in stream:
        if not chunk.choices:
            continue
        piece = chunk.choices[0].delta.content
        if not piece:
            continue
        answer += piece
        print(piece, end="", flush=True)

    elapsed = time.perf_counter() - started
    print(f"\n\n[耗时 {elapsed:.2f}s]")

    if "未提及" in answer:
        print("判定：资料里没有答案，模型正确拒答 ✅")
    else:
        print("判定：作答。请人工核对上面标注的页码是否真的包含依据。")


if __name__ == "__main__":
    main()
