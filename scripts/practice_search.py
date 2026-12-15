"""练习：我的第一个检索器（第一步）。

把 3 处 ___N___ 换成注释里说的内容，然后运行：
    .\.venv\Scripts\python.exe scripts\practice_search.py
"""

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
    # 练习 1：把引号里的 ___1___ 换成环境变量名 SILICONFLOW_API_KEY
    key = os.getenv("SILICONFLOW_API_KEY")

    # 练习 2：把引号里的 ___2___ 换成默认问题：考试作弊怎么处理
    question = " ".join(sys.argv[1:]).strip() or "考试作弊怎么处理"

    print("key 长度:", len(key))
    print("问题:", question)

    # 练习 3：把引号里的 ___3___ 换成常量 COLLECTION（就是上面那个名字）
    col = chromadb.PersistentClient(path=str(DB_DIR)).get_collection("COLLECTION")
    print("库里有:", col.count(), "条")


if __name__ == "__main__":
    main()
