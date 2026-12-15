"""RAG 核心逻辑：检索 + 约束回答。

接口层（main.py）只调用这里，不重复写业务逻辑。
这样命令行脚本和 HTTP 接口共用同一份实现，改一处两边都生效。
"""

import os
from pathlib import Path

import chromadb
from dotenv import load_dotenv
from openai import OpenAI

ROOT = Path(__file__).resolve().parent.parent
DB_DIR = ROOT / "data" / "chroma"
COLLECTION = "campus_handbook"
EMBED_MODEL = "BAAI/bge-m3"

SYSTEM_PROMPT = """你是校园资料助手，只能依据用户提供的【资料】回答问题。

规则：
1. 只能使用【资料】里的内容，严禁使用资料以外的知识。
2. 回答末尾另起一行，写：来源：资料N（第X页）。只写你真正用到的编号。
3. 如果【资料】里找不到答案，只回答这一句：资料中未提及。
4. 不要复述规则，不要解释你在做什么。
"""

load_dotenv()

# 服务是长期运行的，客户端只建一次；每个请求都重建会很慢
_embedder = OpenAI(
    api_key=os.getenv("SILICONFLOW_API_KEY", "").strip(),
    base_url="https://api.siliconflow.cn/v1",
)
_llm = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY", "").strip(),
    base_url="https://api.deepseek.com",
)
_collection = chromadb.PersistentClient(path=str(DB_DIR)).get_collection(COLLECTION)


def retrieve(question: str, top_k: int = 3) -> list[dict]:
    """把问题变向量，从库里取最相关的 top_k 块。"""
    vector = _embedder.embeddings.create(model=EMBED_MODEL, input=[question]).data[0].embedding
    result = _collection.query(query_embeddings=[vector], n_results=top_k)
    return [
        {"text": doc, "page": meta["page"], "doc": meta["doc"], "score": 1 - dist}
        for doc, meta, dist in zip(
            result["documents"][0], result["metadatas"][0], result["distances"][0]
        )
    ]


def build_context(hits: list[dict]) -> str:
    """把检索结果拼成 prompt 里的【资料】段落，带页码。"""
    return "\n\n".join(
        f"【资料{i}】（第 {h['page']} 页）\n{h['text']}"
        for i, h in enumerate(hits, start=1)
    )


def answer(question: str, top_k: int = 3, min_score: float = 0.0) -> dict:
    """完整流程：检索 -> 低分则拒答 -> 拼资料 -> 调模型 -> 返回答案与来源。"""
    hits = retrieve(question, top_k)

    # 检索分数太低，说明资料里大概率没有答案：直接拒答，省一次模型调用
    if not hits or hits[0]["score"] < min_score:
        return {
            "answer": "资料中未提及",
            "sources": [],
            "refused": True,
            "top_score": round(hits[0]["score"], 3) if hits else None,
        }

    resp = _llm.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"【资料】\n{build_context(hits)}\n\n问题：{question}"},
        ],
        temperature=0,
    )
    text = resp.choices[0].message.content.strip()
    refused = "未提及" in text

    return {
        "answer": text,
        # 拒答时不给引用：有来源标签会让人以为答案出自资料
        "sources": [] if refused else [
            {"page": h["page"], "doc": h["doc"], "score": round(h["score"], 3)} for h in hits
        ],
        "refused": refused,
        "top_score": round(hits[0]["score"], 3),
    }


def answer_stream(question: str, top_k: int = 3, min_score: float = 0.0):
    """流式版本：先吐来源，再一个字一个字吐答案。

    产出的事件（生成器，逐个 yield）：
        {"type": "sources", "sources": [...], "top_score": 0.737}
        {"type": "delta",   "text": "学生"}
        {"type": "done"}
    """
    hits = retrieve(question, top_k)

    if not hits or hits[0]["score"] < min_score:
        yield {"type": "sources", "sources": [], "top_score": round(hits[0]["score"], 3) if hits else None}
        yield {"type": "delta", "text": "资料中未提及"}
        yield {"type": "done", "refused": True}
        return

    yield {
        "type": "sources",
        "sources": [
            {"page": h["page"], "doc": h["doc"], "score": round(h["score"], 3)} for h in hits
        ],
        "top_score": round(hits[0]["score"], 3),
    }

    stream = _llm.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"【资料】\n{build_context(hits)}\n\n问题：{question}"},
        ],
        temperature=0,
        stream=True,
    )

    pieces: list[str] = []
    for chunk in stream:
        if not chunk.choices:
            continue
        piece = chunk.choices[0].delta.content
        if piece:
            pieces.append(piece)
            yield {"type": "delta", "text": piece}

    full = "".join(pieces)
    yield {"type": "done", "refused": "未提及" in full}
