"""把 PDF 切成块：去页眉页脚 -> 按页切分 -> 带重叠 -> 输出 JSONL。

用法：
    .\\.venv\\Scripts\\python.exe scripts\\chunk_pdf.py
    .\\.venv\\Scripts\\python.exe scripts\\chunk_pdf.py 清华大学学生手册.pdf

输出：data\\chunks.jsonl（每行一个 JSON 块，带页码）
"""

import json
import re
import sys
from collections import Counter
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent.parent
PDF_DIR = ROOT / "data" / "pdfs"
OUT_FILE = ROOT / "data" / "chunks.jsonl"

CHUNK_SIZE = 500      # 每块目标字符数
OVERLAP = 80          # 相邻块重叠字符数，防止答案被切断
MIN_CHARS = 60        # 小于这个字的块直接丢掉（封面、目录残片）
HEADER_RATIO = 0.3    # 出现在 30% 以上页面的短行，视为页眉页脚

# 页首粘连的印刷页码，如 "85第八条" -> "第八条"
PAGE_NO_PREFIX = re.compile(r"^\s*\d{1,3}\s*(?=[\u4e00-\u9fa5（(《【])")


def read_pages(path: Path) -> list[list[str]]:
    reader = PdfReader(str(path))
    pages = []
    for page in reader.pages:
        text = page.extract_text() or ""
        lines = [ln.strip() for ln in text.splitlines()]
        pages.append([ln for ln in lines if ln])
    return pages


def find_boilerplate(pages: list[list[str]]) -> dict[str, int]:
    """统计在大量页面重复出现的短行（页眉、页脚、表格表头）。"""
    counter: Counter[str] = Counter()
    for lines in pages:
        for line in set(lines):
            if len(line) <= 40:
                counter[line] += 1
    total = max(len(pages), 1)
    return {line: c for line, c in counter.items() if c / total >= HEADER_RATIO and c >= 3}


def split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[。！？；\n])", text)
    return [p.strip() for p in parts if p.strip()]


def chunk_text(text: str) -> list[str]:
    chunks: list[str] = []
    buf = ""
    for sentence in split_sentences(text):
        if len(buf) + len(sentence) > CHUNK_SIZE and buf:
            chunks.append(buf)
            buf = buf[-OVERLAP:] + sentence
        else:
            buf += sentence
    if buf.strip():
        chunks.append(buf)
    return chunks


def main() -> None:
    if len(sys.argv) > 1:
        pdf = Path(sys.argv[1]) if Path(sys.argv[1]).exists() else PDF_DIR / sys.argv[1]
    else:
        found = sorted(PDF_DIR.glob("*.pdf"))
        if not found:
            raise SystemExit(f"data\\pdfs 里没有 PDF：{PDF_DIR}")
        pdf = found[0]

    pages = read_pages(pdf)
    boiler = find_boilerplate(pages)

    print(f"文件: {pdf.name}")
    print(f"页数: {len(pages)}")
    print(f"识别到页眉页脚 {len(boiler)} 条，前 5 条：")
    for line, count in sorted(boiler.items(), key=lambda x: -x[1])[:5]:
        print(f"  [{count:>3} 次] {line[:50]}")

    records = []
    dropped = 0
    for page_no, lines in enumerate(pages, start=1):
        text = "\n".join(ln for ln in lines if ln not in boiler)
        text = PAGE_NO_PREFIX.sub("", text)
        for idx, piece in enumerate(chunk_text(text), start=1):
            if len(piece) < MIN_CHARS:
                dropped += 1
                continue
            records.append({
                "id": f"{pdf.stem}_p{page_no}_{idx}",
                "doc": pdf.name,
                "page": page_no,
                "chars": len(piece),
                "text": piece,
            })

    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with OUT_FILE.open("w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    sizes = [r["chars"] for r in records]
    print(f"\n切出 {len(records)} 块（丢弃 {dropped} 个过短块）")
    print(f"字数: 平均 {sum(sizes)//len(sizes)}，最短 {min(sizes)}，最长 {max(sizes)}")
    print(f"输出: {OUT_FILE}")

    print("\n--- 样例（第 1 块）---")
    print(records[0]["text"][:300])
    print("\n--- 样例（中间某块）---")
    mid = records[len(records) // 2]
    print(f"[{mid['id']}] 第 {mid['page']} 页")
    print(mid["text"][:300])


if __name__ == "__main__":
    main()
