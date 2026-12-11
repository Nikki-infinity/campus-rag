"""检索：给一句话，从向量库里捞出最相关的几块，带页码。"""

import os
import sys
from pathlib import Path

import chromadb
from dotenv import load_dotenv
from openai import OpenAI

ROOT = Path(__file__).resolve().parent.parent
DB_DIR = ROOT / "data" / "chroma"
COLLECTION = "campus_handbook"
EMBED_MODEL = "BAAI/bge-m3"

load_dotenv()


def main() -> None:
    # TODO 1：从环境变量读 SILICONFLOW_API_KEY
    #         读不到（或为空）就打印提示并退出
    #         提示：os.getenv(...)、raise SystemExit(...)
    key = os.getenv("SILICONFLOW_API_KEY")
    if not key:
        raise SystemExit("没读到 SILICONFLOW_API_KEY：检查 .env 和拼写")

    # TODO 2：从命令行参数取问题
    #         规则：有参数就用参数，没参数用默认值 "考试作弊怎么处理"
    #         提示：sys.argv[1:]、" ".join(...)
    question = " ".join(sys.argv[1:]).strip() or "考试作弊怎么处理"

    print("key 长度:",len(key))
    print("问题:",question)

    # TODO 3：创建 Chroma 客户端和集合，并打印库里有多少条
    #         提示：chromadb.PersistentClient(path=...)、get_collection(...)、col.count()
    col = chromadb.PersistentClient(path=str(DB_DIR)).get_collection(COLLECTION)
    print("库里有:",col.count(),"条")

    # TODO 4：把问题变成向量
    #         提示：OpenAI(api_key=..., base_url="https://api.siliconflow.cn/v1")
    #               .embeddings.create(model=EMBED_MODEL, input=[question]).data[0].embedding
    embedder = OpenAI(api_key=key,base_url="https://api.siliconflow.cn/v1")
    vector = embedder.embeddings.create(model=EMBED_MODEL,input=[question]).data[0].embedding
    print("向量维度:",len(vector))


    # TODO 5：用这个向量查最相关的 3 条
    #         提示：col.query(query_embeddings=[...], n_results=3)
    result = col.query(query_embeddings=[vector],n_results=3)
    print("查到:", len(result["ids"][0]), "条")

    # TODO 6：循环打印每条结果：名次、相似度、页码、正文前 200 字
    #         相似度 = 1 - 距离
    #         提示：zip(result["documents"][0], result["metadatas"][0], result["distances"][0])
    pass


if __name__ == "__main__":
    main()