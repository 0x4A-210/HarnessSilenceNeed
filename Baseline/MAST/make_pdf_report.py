"""Render the Dataset-v9 results into a print-friendly PDF.

Reads ``dataset_results/v9/MAST_Dataset-v9_三阶段指标.md`` plus the per-sample
shortlist CSV, builds a styled HTML report (Chinese fonts, A4, repeating table
headers) and prints it to PDF with headless Microsoft Edge (Chrome fallback).

Usage: python make_pdf_report.py
"""
from __future__ import annotations

import csv
import html
import re
import subprocess
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "dataset_results" / "v9"
MD_PATH = OUT / "MAST_Dataset-v9_三阶段指标.md"
CSV_PATH = OUT / "v9_shortlist.csv"
HTML_PATH = OUT / "MAST_Dataset-v9_三阶段指标.html"
PDF_PATH = OUT / "MAST_Dataset-v9_三阶段指标.pdf"

EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
CHROME = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")


def inline(text: str) -> str:
    text = html.escape(text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    return text


def render_table(block: list) -> str:
    rows = []
    for line in block:
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        rows.append(cells)
    if not rows:
        return ""
    header = rows[0]
    body = [r for r in rows[1:]
            if not all(re.fullmatch(r":?-+:?", c or "") for c in r)]
    parts = ["<table><thead><tr>"]
    parts += [f"<th>{inline(c)}</th>" for c in header]
    parts.append("</tr></thead><tbody>")
    for row in body:
        parts.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in row) + "</tr>")
    parts.append("</tbody></table>")
    return "".join(parts)


def convert_md(md_text: str) -> str:
    lines = md_text.splitlines()
    out, i, in_code, code = [], 0, False, []
    while i < len(lines):
        line = lines[i]
        if line.strip().startswith("```"):
            if in_code:
                out.append("<pre>" + html.escape("\n".join(code)) + "</pre>")
                code, in_code = [], False
            else:
                in_code = True
            i += 1
            continue
        if in_code:
            code.append(line)
            i += 1
            continue
        s = line.rstrip()
        if not s.strip():
            i += 1
            continue

        stripped = s.strip()
        if stripped.startswith("$$") and stripped.endswith("$$"):
            body = stripped.strip("$").strip()
            if body.startswith("Accuracy="):
                out.append('<div class="formula">Accuracy = (TP+TN)/(TP+FP+TN+FN)　　'
                           'Precision = TP/(TP+FP)　　Recall = TP/(TP+FN)</div>')
            elif body.startswith("F1="):
                out.append('<div class="formula">F1 = 2·P·R/(P+R)　　F2 = 5·P·R/(4P+R)</div>')
            else:
                out.append('<div class="formula">' + inline(body) + "</div>")
            i += 1
            continue

        if s.lstrip().startswith("|"):
            block = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                block.append(lines[i])
                i += 1
            out.append(render_table(block))
            continue

        m = re.match(r"^(#{1,4})\s+(.*)$", s)
        if m:
            lvl = len(m.group(1))
            out.append(f"<h{lvl}>{inline(m.group(2))}</h{lvl}>")
            i += 1
            continue

        if s.lstrip().startswith(">"):
            q = []
            while i < len(lines) and lines[i].lstrip().startswith(">"):
                q.append(lines[i].lstrip()[1:].strip())
                i += 1
            out.append("<blockquote>" + inline(" ".join(q)) + "</blockquote>")
            continue

        if re.match(r"^\s*-\s+", s):
            items = []
            while i < len(lines) and re.match(r"^\s*-\s+", lines[i]):
                items.append(re.sub(r"^\s*-\s+", "", lines[i]))
                i += 1
            out.append("<ul>" + "".join("<li>" + inline(x) + "</li>" for x in items) + "</ul>")
            continue

        out.append("<p>" + inline(s) + "</p>")
        i += 1

    if in_code:
        out.append("<pre>" + html.escape("\n".join(code)) + "</pre>")
    return "\n".join(out)


def per_sample_table(csv_path: Path) -> str:
    rows = list(csv.DictReader(open(csv_path, encoding="utf-8-sig")))
    parts = [
        '<h2 class="pagebreak">附录 A　全部 48 条样本结果</h2>',
        "<p>“维护门”= 维护预测是否判需更新；“最终名单”= post-check 确认的 harness 函数；"
        "“文件”= 该函数所在 harness 文件。— 表示无。</p>",
        '<table class="appendix"><colgroup>'
        '<col style="width:6%"><col style="width:10%"><col style="width:5%">'
        '<col style="width:9%"><col style="width:6%"><col style="width:29%">'
        '<col style="width:20%"><col style="width:15%"></colgroup>',
        "<thead><tr><th>编号</th><th>项目</th><th>标签</th><th>类型</th>"
        "<th>维护门</th><th>最终名单（函数）</th><th>harness 文件</th><th>目标</th></tr></thead><tbody>",
    ]
    for r in rows:
        funcs = "；".join(x for x in r["shortlist"].split(";") if x.strip()) or "—"
        files = "；".join(Path(x.strip()).name for x in r["shortlist_files"].split(";")
                         if x.strip()) or "—"
        parts.append(
            "<tr>"
            f"<td>{html.escape(r['case_id'])}</td>"
            f"<td>{html.escape(r['project'])}</td>"
            f"<td>{'正' if r['label'] == 'positive' else '负'}</td>"
            f"<td>{html.escape(r['degradation_type'])}</td>"
            f"<td>{'是' if r['needs_update'].strip().lower() == 'true' else '否'}</td>"
            f"<td>{html.escape(funcs)}</td>"
            f"<td>{html.escape(files)}</td>"
            f"<td>{html.escape(r['harness_target'])}</td>"
            "</tr>"
        )
    parts.append("</tbody></table>")
    return "".join(parts)


def confirmed_list(csv_path: Path) -> str:
    rows = [r for r in csv.DictReader(open(csv_path, encoding="utf-8-sig"))
            if r["shortlist"].strip()]
    parts = [
        '<h2 class="pagebreak">附录 B　确认退化的 harness 名单（post-check 后）</h2>',
        f"<p>共 <strong>{len(rows)}</strong> 条样本得到后检确认的 harness 函数名单。</p>",
        "<ul class='confirmed'>",
    ]
    for r in rows:
        funcs = "、".join(x for x in r["shortlist"].split(";") if x.strip())
        files = "、".join(Path(x.strip()).name for x in r["shortlist_files"].split(";")
                         if x.strip())
        parts.append(
            f"<li><strong>{html.escape(r['case_id'])} {html.escape(r['project'])}</strong>"
            f"（{'正' if r['label'] == 'positive' else '负'}，{html.escape(r['degradation_type'])}）"
            f" target=<code>{html.escape(r['harness_target'])}</code> → "
            f"{html.escape(funcs)} <span class='muted'>[{html.escape(files)}]</span></li>"
        )
    parts.append("</ul>")
    return "".join(parts)


CSS = """
@page { size: A4; margin: 14mm 12mm 16mm 12mm; }
* { box-sizing: border-box; }
body { font-family: "Microsoft YaHei", "SimSun", "Microsoft JhengHei", sans-serif;
       font-size: 10.2pt; line-height: 1.62; color: #1f2328; margin: 0; }
h1 { font-size: 21pt; margin: 0 0 4px; color: #0b3d6b; }
h2 { font-size: 14pt; margin: 20px 0 8px; color: #0b3d6b;
     border-bottom: 2px solid #d0d7de; padding-bottom: 3px; }
h3 { font-size: 11.5pt; margin: 14px 0 6px; color: #1f4e79; }
p { margin: 5px 0; }
ul { margin: 4px 0 8px 20px; padding: 0; }
li { margin: 2px 0; }
code { background: #f3f5f7; padding: 1px 4px; border-radius: 3px;
       font-family: Consolas, "Courier New", monospace; font-size: 8.8pt; }
pre { background: #f6f8fa; border: 1px solid #e1e4e8; border-radius: 4px;
      padding: 8px 10px; font-size: 8.6pt; white-space: pre-wrap; }
blockquote { border-left: 4px solid #9db4c9; background: #f6f8fa;
             margin: 8px 0; padding: 6px 10px; color: #495057; font-size: 9.4pt; }
.formula { font-family: Cambria, "Times New Roman", serif; font-size: 10.5pt;
           background: #eef4fa; border: 1px solid #c9d9e8; border-radius: 4px;
           padding: 7px 12px; margin: 8px 0; color: #0b3d6b; }
table { width: 100%; border-collapse: collapse; margin: 8px 0 14px;
        font-size: 9.2pt; }
th, td { border: 1px solid #c9d1d9; padding: 4px 6px; vertical-align: top;
         text-align: left; }
th { background: #eaf1f8; color: #0b3d6b; font-weight: 600; }
tbody tr:nth-child(even) { background: #fafbfc; }
thead { display: table-header-group; }
tr { page-break-inside: avoid; }
table.appendix { font-size: 8.2pt; table-layout: fixed; }
table.appendix th, table.appendix td { padding: 3px 4px; word-break: break-word; }
ul.confirmed { margin-left: 18px; font-size: 9.2pt; }
.muted { color: #6a737d; }
.pagebreak { page-break-before: always; }
.meta { color: #57606a; font-size: 9.2pt; margin-bottom: 10px; }
"""


def build_html() -> str:
    md = MD_PATH.read_text(encoding="utf-8")
    body = convert_md(md)
    # The styled header below already carries the title; drop the duplicate H1.
    body = re.sub(r"^\s*<h1>.*?</h1>", "", body, count=1, flags=re.S)
    body += per_sample_table(CSV_PATH)
    body += confirmed_list(CSV_PATH)
    header = (
        "<!DOCTYPE html><html lang='zh-CN'><head><meta charset='utf-8'>"
        "<title>Dataset-v9 × C/C++ MAST 三阶段结果</title>"
        f"<style>{CSS}</style></head><body>"
        f"<h1>Dataset-v9 × C/C++ MAST：三阶段结果指标</h1>"
        f"<p class='meta'>生成日期：{date.today().isoformat()}　|　"
        "48 条样本（正 24 / 负 24）　|　LLM: qwen3-coder-flash　|　"
        "Embedding: text-embedding-v3　|　MAST_LANG=c</p>"
    )
    return header + body + "</body></html>"


def print_to_pdf(html_path: Path, pdf_path: Path) -> tuple[bool, str]:
    if pdf_path.exists():
        pdf_path.unlink()
    uri = html_path.resolve().as_uri()
    last = ""
    for browser, no_header in ((EDGE, "--no-pdf-header-footer"),
                               (CHROME, "--no-pdf-header-footer")):
        if not browser.exists():
            continue
        with tempfile.TemporaryDirectory() as profile:
            args = [
                str(browser), "--headless=new", "--disable-gpu", no_header,
                f"--user-data-dir={profile}", "--virtual-time-budget=15000",
                f"--print-to-pdf={pdf_path}", uri,
            ]
            try:
                proc = subprocess.run(args, capture_output=True, text=True, timeout=180)
                last = (proc.stderr or proc.stdout or "").strip()
            except Exception as exc:  # pragma: no cover
                last = f"{type(exc).__name__}: {exc}"
        if pdf_path.exists() and pdf_path.stat().st_size > 1000:
            return True, browser.name
    return False, last


def main() -> None:
    html_text = build_html()
    HTML_PATH.write_text(html_text, encoding="utf-8")
    ok, info = print_to_pdf(HTML_PATH, PDF_PATH)
    if not ok:
        print(f"❌ PDF render failed: {info}")
        return
    data = PDF_PATH.read_bytes()
    pages = len(re.findall(rb"/Type\s*/Page\b", data))
    print(f"✅ Wrote {PDF_PATH}")
    print(f"   size={len(data)/1024:.1f} KiB, pages≈{pages}, engine={info}")
    print(f"✅ Wrote {HTML_PATH}")


if __name__ == "__main__":
    main()
