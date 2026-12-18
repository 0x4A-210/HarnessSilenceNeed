"""Generic Markdown -> PDF using the same styling/Edge pipeline as the report."""
from __future__ import annotations

import argparse
import html
import re
from pathlib import Path

import make_pdf_report as M


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("md")
    ap.add_argument("pdf")
    ap.add_argument("--title", default="")
    args = ap.parse_args()

    md = Path(args.md).resolve()
    pdf = Path(args.pdf).resolve()
    text = md.read_text(encoding="utf-8")
    m = re.search(r"^#\s+(.*)$", text, re.M)
    title = args.title or (m.group(1) if m else md.stem)

    body = M.convert_md(text)
    body = re.sub(r"^\s*<h1>.*?</h1>", "", body, count=1, flags=re.S)
    doc = (
        "<!DOCTYPE html><html lang='zh-CN'><head><meta charset='utf-8'>"
        f"<title>{html.escape(title)}</title><style>{M.CSS}</style></head><body>"
        f"<h1>{html.escape(title)}</h1>{body}</body></html>"
    )
    html_path = pdf.with_suffix(".html")
    html_path.write_text(doc, encoding="utf-8")
    ok, info = M.print_to_pdf(html_path, pdf)
    if not ok:
        print(f"FAIL: {info}")
        return
    data = pdf.read_bytes()
    pages = len(re.findall(rb"/Type\s*/Page\b", data))
    print(f"OK {pdf} pages≈{pages} size={len(data)/1024:.1f}KiB engine={info}")


if __name__ == "__main__":
    main()
