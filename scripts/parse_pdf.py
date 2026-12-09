"""解析 PDF：看页数、每页能提取多少字，导出某一页全文。

用法：
    .\\.venv\\Scripts\\python.exe scripts\\parse_pdf.py                    # 扫描 data\\pdfs 下所有 PDF
    .\\.venv\\Scripts\\python.exe scripts\\parse_pdf.py 培养方案.pdf        # 指定文件
    .\\.venv\\Scripts\\python.exe scripts\\parse_pdf.py 培养方案.pdf --page 3   # 打印第 3 页全文
"""

import sys
from pathlib import Path

from pypdf import PdfReader

PDF_DIR = Path(__file__).resolve().parent.parent / "data" / "pdfs"


def summary(path: Path) -> None:
    reader = PdfReader(str(path))
    pages = reader.pages
    print(f"\n===== {path.name} =====")
    print(f"页数: {len(pages)}")

    total = 0
    empty = []
    for i, page in enumerate(pages, start=1):
        text = (page.extract_text() or "").strip()
        if not text:
            empty.append(i)
        total += len(text)
        head = text[:36].replace("\n", " ")
        print(f"  p{i:>3}  字符 {len(text):>5}  {head}")

    print(f"合计字符: {total}")
    if empty:
        print(f"⚠️ {len(empty)} 页没提取到文字（前 5 个: {empty[:5]}）")
        print("   多半是扫描件/图片版，需要 OCR —— 不是代码问题")


if __name__ == "__main__":
    argv = sys.argv[1:]

    page_no = None
    if "--page" in argv:
        k = argv.index("--page")
        page_no = int(argv[k + 1])
        del argv[k:k + 2]

    if argv:
        target = Path(argv[0])
        paths = [target if target.exists() else PDF_DIR / argv[0]]
    else:
        paths = sorted(PDF_DIR.glob("*.pdf"))

    if not paths:
        raise SystemExit(f"data\\pdfs 里没有 PDF。把文件放进去：{PDF_DIR}")

    for p in paths:
        if not p.exists():
            raise SystemExit(f"文件不存在: {p}")
        if page_no is None:
            summary(p)
        else:
            text = PdfReader(str(p)).pages[page_no - 1].extract_text() or ""
            print(f"===== {p.name} 第 {page_no} 页 =====")
            print(text)
