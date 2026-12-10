"""Run the MAST C/C++ pipeline over the Harness-Degradation Dataset (v9/v7).

Each sample under ``<dataset>/cases/.../<V3-xx_...>/`` has:
  input/source/     post-change library tree (M)
  input/harness/    fuzz harness file(s) + build script
  input/change.diff M^1 -> M library change
  case.json / label.json / meta.json

The pipeline is used exactly as in the paper: the three retrieval routes
(semantic RAG, lexical BM25, static call graph) are fused, intersected /
weighted, and post-checked.  Only the *language layer* differs (C/C++ test
functions and fuzz harnesses instead of Java @Test methods).

Output: a shortlist per sample (which harness function(s) need maintenance and
the harness file(s) they live in), written as CSV / JSON / Markdown.

Usage:
  python run_dataset_v9.py --dataset ../Dataset-v9/Dataset-v7/dataset --out dataset_results/v9
  python run_dataset_v9.py --limit 4          # smoke run
  MAST_LLM_MODE=mock python run_dataset_v9.py # fully offline
"""
from __future__ import annotations

import argparse
import ast
import csv
import hashlib
import json
import os
import re
import shutil
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEFAULT_DATASET = ROOT.parent / "Dataset-v9" / "Dataset-v7" / "dataset"

# Windows redirected stdout defaults to GBK; the pipeline prints UTF-8/emoji.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


# ---------------------------------------------------------------------------
# environment / configuration
# ---------------------------------------------------------------------------
def configure_env(args) -> None:
    os.chdir(ROOT)
    os.environ["MAST_LANG"] = "c"
    os.environ["MAST_RENDER_GRAPH"] = "0"
    os.environ.setdefault("PYTHONUTF8", "1")

    key = (os.getenv("API_KEY") or os.getenv("DASHSCOPE_API_KEY")
           or os.getenv("OPENAI_API_KEY") or "")
    if key:
        os.environ.setdefault("MAST_LLM_MODE", "openai")
        os.environ.setdefault("MAST_EMBEDDING_MODE", "openai")
        if os.getenv("DASHSCOPE_API_KEY") and not os.getenv("API_BASE_URL"):
            os.environ["API_BASE_URL"] = "https://dashscope.aliyuncs.com/compatible-mode/v1"
        os.environ.setdefault("MAST_LLM_MODEL", "qwen3-coder-flash")
        os.environ.setdefault("EMBEDDING_MODEL", "text-embedding-v3")
        os.environ.setdefault("EMBEDDING_BATCH_SIZE", "10")
    else:
        os.environ.setdefault("MAST_LLM_MODE", "mock")
        os.environ.setdefault("MAST_EMBEDDING_MODE", "hashing")

    # C/C++ retrieval knobs (Java defaults are left untouched).
    os.environ.setdefault("MAST_C_MAX_TESTS", str(args.max_tests))
    os.environ.setdefault("MAST_BM25_TOP_K", str(args.bm25_top_k))
    os.environ.setdefault("MAST_BM25_MIN_SCORE", str(args.bm25_min_score))
    os.environ.setdefault("MAST_RAG_TOP_K", str(args.rag_top_k))
    os.environ.setdefault("MAST_RAG_THRESHOLD", str(args.rag_threshold))


# ---------------------------------------------------------------------------
# dataset helpers
# ---------------------------------------------------------------------------
def iter_cases(dataset: Path):
    for case_json in sorted((dataset / "cases").rglob("case.json")):
        yield case_json.parent


def load_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def select_harness_files(harness_dir: Path, harness_files: list) -> list:
    c_exts = {".c", ".cc", ".cpp", ".cxx", ".h", ".hh", ".hpp", ".hxx"}
    all_files = [p for p in harness_dir.rglob("*") if p.suffix.lower() in c_exts]
    selected = []
    for hf in harness_files or []:
        hf_norm = hf.replace("\\", "/")
        cands = [p for p in all_files if p.as_posix().endswith(hf_norm)]
        if not cands:
            base = Path(hf_norm).name
            cands = [p for p in all_files if p.name == base]
        selected.extend(cands)
    if not selected:
        selected = all_files
    seen, out = set(), []
    for p in sorted(selected):
        if p not in seen:
            seen.add(p)
            out.append(p)
    return out


# ---------------------------------------------------------------------------
# unified-diff parsing -> changed production functions
# ---------------------------------------------------------------------------
_HUNK_RE = re.compile(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(.*)")

# Type/keyword tokens that must never be mistaken for changed symbols.
_NON_SYMBOL = {
    "uint8_t", "uint16_t", "uint32_t", "uint64_t", "int8_t", "int16_t",
    "int32_t", "int64_t", "size_t", "ssize_t", "int", "long", "short",
    "char", "float", "double", "void", "bool", "unsigned", "signed",
    "const", "static", "inline", "virtual", "namespace", "class", "struct",
    "union", "enum", "typedef", "template", "using", "public", "private",
    "protected", "return", "if", "for", "while", "switch", "case", "sizeof",
    "defined", "assert", "printf", "malloc", "free", "memcpy", "memset",
    "std", "auto", "decltype", "noexcept", "constexpr", "explicit", "operator",
}


def split_unified_diff(text: str) -> list:
    files, cur, hunk, in_hunk = [], None, None, False
    for line in text.splitlines():
        if line.startswith("diff --git "):
            if cur:
                files.append(cur)
            m = re.match(r"diff --git a/(.*?) b/(.*)$", line)
            cur = {
                "a": m.group(1) if m else "",
                "b": m.group(2) if m else "",
                "meta": [line],
                "hunks": [],
            }
            hunk, in_hunk = None, False
        elif cur is None:
            continue
        elif line.startswith("@@ "):
            hunk = {"header": line, "lines": []}
            cur["hunks"].append(hunk)
            in_hunk = True
        elif in_hunk:
            hunk["lines"].append(line)
        else:
            cur["meta"].append(line)
    if cur:
        files.append(cur)
    return files


def _changed_new_lines(hunk: dict) -> set:
    m = _HUNK_RE.match(hunk["header"])
    new = int(m.group(3)) if m else 0
    out = set()
    for line in hunk["lines"]:
        if line.startswith("+++") or line.startswith("---"):
            continue
        if line.startswith("+"):
            out.add(new)
            new += 1
        elif line.startswith(" ") or line == "":
            new += 1
        # '-' lines do not advance the new-file counter
    return out


def _names_from_header(header: str) -> list:
    m = re.search(r"@@[^@]*@@\s*(.*)", header)
    if not m:
        return []
    body = m.group(1)
    names = []
    mac = re.search(r"#\s*define\s+([A-Za-z_]\w*)", body)
    if mac:
        names.append(mac.group(1))
    calls = [c for c in re.findall(r"([A-Za-z_]\w*)\s*\(", body)
             if c.lower() not in _NON_SYMBOL]
    if calls:
        names.append(calls[-1])
    return names


def _names_from_changed_lines(hunk: dict) -> list:
    names = []
    for line in hunk["lines"]:
        if not line[:1] in ("+", "-") or line.startswith(("+++", "---")):
            continue
        body = line[1:].strip()
        if not body or body.startswith(("//", "/*", "*")):
            continue
        mac = re.search(r"#\s*define\s+([A-Za-z_]\w*)", body)
        if mac:
            names.append(mac.group(1))
        for m in re.finditer(r"\b([A-Za-z_]\w*)\s*\(", body):
            name = m.group(1)
            if name.lower() not in _NON_SYMBOL:
                names.append(name)
    return list(dict.fromkeys(names))


def _enclosing_functions(post_src: str, path: str, new_lines: set) -> list:
    from static_analysis.tree import parse_c_units, _c_parsers, _c_parser_for
    if not post_src or not new_lines:
        return []
    parsers = _c_parsers()
    units = parse_c_units(post_src, path, _c_parser_for(path, parsers), "prod")
    matches = []
    for u in units:
        if any(u["start"] <= ln <= u["end"] for ln in new_lines):
            matches.append((u["end"] - u["start"], u["name"]))
    # Prefer the innermost symbol (a method over its enclosing class/struct).
    matches.sort()
    return list(dict.fromkeys(name for _, name in matches))


def changed_rows(diff_text: str, source_dir: Path, meta: dict, max_rows: int,
                 prefer_names=None) -> list:
    """Map each C/C++ production hunk to (file, function) rows.

    Rows whose function is called by the harness are ranked first so the
    API-degrading hunk is not crowded out by unrelated table/macro hunks.
    """
    from static_analysis.tree import _norm_c_name, is_c_prod_path, is_c_test_path

    prefer = {str(n).lower() for n in (prefer_names or set())}

    rows, by_key = [], {}
    subject = meta.get("M_subject", "")
    for fd in split_unified_diff(diff_text):
        path = fd["b"] or fd["a"]
        if not path or not is_c_prod_path(path.replace("\\", "/")):
            continue
        post_file = source_dir / path
        post_src = ""
        if post_file.is_file():
            try:
                post_src = post_file.read_text(encoding="utf-8", errors="replace")
            except Exception:
                post_src = ""
        for hunk in fd["hunks"]:
            new_lines = _changed_new_lines(hunk)
            names = _enclosing_functions(post_src, path, new_lines)
            if not names:
                names = [_norm_c_name(n) for n in _names_from_header(hunk["header"])]
            if not names:
                names = [_norm_c_name(n) for n in _names_from_changed_lines(hunk)]
            names = [n for n in dict.fromkeys(names)
                     if n and n != "main" and n.lower() not in _NON_SYMBOL][:3]
            hunk_text = hunk["header"] + "\n" + "\n".join(hunk["lines"])
            for name in names:
                key = (path, name)
                if key not in by_key:
                    by_key[key] = {
                        "file": path, "class": Path(path).stem, "method": name,
                        "file_content": post_src, "hunks": [],
                    }
                    rows.append(by_key[key])
                by_key[key]["hunks"].append(hunk_text)

    if not rows:
        # Config/build-only diff (no C/C++ function/struct/macro hunk). Keep the
        # sample in the pipeline as a CONFIG pseudo-symbol so the maintenance
        # gate and post-check can still reason about the change instead of the
        # sample silently having rows=0.
        fallback = None
        for fd in split_unified_diff(diff_text):
            p = fd["b"] or fd["a"]
            if not p or not fd["hunks"]:
                continue
            rel = p.replace("\\", "/")
            if is_c_test_path(rel):
                continue
            text = "\n".join(h["header"] + "\n" + "\n".join(h["lines"]) for h in fd["hunks"])
            names = [m.group(1) for m in re.finditer(r"#\s*define\s+([A-Za-z_]\w*)", text)]
            names += [m.group(1) for m in re.finditer(
                r"(?:option|AC_DEFINE(?:_UNQUOTED)?|add_definitions|"
                r"target_compile_definitions)\s*\(\s*([A-Za-z_][\w-]*)",
                text, re.I,
            )]
            post_file = source_dir / p
            try:
                content = (post_file.read_text(encoding="utf-8", errors="replace")
                           if post_file.is_file() else "")
            except Exception:
                content = ""
            cand = {
                "file": p, "class": Path(p).stem,
                "method": _norm_c_name(names[0]) if names else "CONFIG",
                "file_content": content,
                "hunks": [h["header"] + "\n" + "\n".join(h["lines"]) for h in fd["hunks"]],
            }
            if names:
                fallback = cand
                break
            if fallback is None:
                fallback = cand
        if fallback:
            rows.append(fallback)

    for r in rows:
        header = f"Commit subject: {subject}\nFile: {r['file']}\n" if subject else f"File: {r['file']}\n"
        r["user_input"] = header + "\n\n".join(r["hunks"])

    def rank(r):
        m = r["method"].lower()
        score = 0
        if m in prefer:
            score += 3
        if r["method"].isupper():
            score -= 1  # macro-only name: keep as fallback, not first
        return -score

    rows.sort(key=rank)
    return rows[:max_rows]


# ---------------------------------------------------------------------------
# response helpers
# ---------------------------------------------------------------------------
def as_list(value) -> list:
    if value is None:
        return []
    if isinstance(value, dict):
        return [str(k) for k in value]
    if isinstance(value, (list, tuple, set)):
        return [str(x) for x in value if x]
    if isinstance(value, str):
        try:
            parsed = ast.literal_eval(value)
            if isinstance(parsed, (list, tuple, set, dict)):
                return as_list(parsed)
        except Exception:
            pass
        return [value] if value.strip() else []
    return [str(value)]


def rag_names(rag_result) -> list:
    if not rag_result:
        return []
    m = re.search(r"\{[\s\S]*\}", str(rag_result))
    if not m:
        return []
    try:
        obj = json.loads(m.group(0))
    except Exception:
        return []
    return [t.get("test_name") for t in obj.get("relevant_tests", []) if t.get("test_name")]


def ordered_union(lists) -> list:
    out, seen = [], set()
    for lst in lists:
        for x in as_list(lst):
            if x not in seen:
                seen.add(x)
                out.append(x)
    return out


# ---------------------------------------------------------------------------
# main per-case run
# ---------------------------------------------------------------------------
def run_case(case_dir: Path, out_dir: Path, args, summary_cache: dict):
    case = load_json(case_dir / "case.json")
    label = load_json(case_dir / "label.json")
    meta = load_json(case_dir / "meta.json")
    case_id = case.get("id") or case_dir.name.split("_")[0]
    project = case.get("project", "")
    harness_target = case.get("harness_target", "")

    inp = case_dir / "input"
    source_dir = inp / "source"
    harness_dir = inp / "harness"
    diff_file = inp / "change.diff"

    result = {
        "case_id": case_id, "dir": case_dir.name, "project": project,
        "label": label.get("label", ""), "visibility": label.get("need_visibility", ""),
        "degradation_type": label.get("degradation_type", ""),
        "harness_target": harness_target, "needs_update": False,
        "n_units": 0, "shortlist": [], "shortlist_files": [], "evidence_files": [],
        "static": [], "bm25": [], "rag": [], "fusion": [], "common": [],
        "weighted": [], "postcheck_common": [], "postcheck_weighted": [],
        "rows": [], "error": "",
    }
    if not source_dir.is_dir() or not diff_file.is_file():
        result["error"] = "missing source/ or change.diff"
        return result

    # Work dir: only the selected harness files become the test corpus.
    work = out_dir / "_work" / case_id
    tests_dir = work / "tests"
    if tests_dir.exists():
        shutil.rmtree(tests_dir, ignore_errors=True)
    tests_dir.mkdir(parents=True, exist_ok=True)
    selected = select_harness_files(harness_dir, case.get("harness_files", []))
    for f in selected:
        dst = tests_dir / f.name
        n = 1
        while dst.exists():
            dst = tests_dir / f"{f.stem}_{n}{f.suffix}"
            n += 1
        shutil.copy2(f, dst)

    # Changed production files drive the static prod map.
    diff_text = diff_file.read_text(encoding="utf-8", errors="replace")
    prod_files = []
    for fd in split_unified_diff(diff_text):
        p = fd["b"] or fd["a"]
        from static_analysis.tree import is_c_prod_path, is_c_test_path
        if p and is_c_prod_path(p.replace("\\", "/")):
            fp = source_dir / p
            if fp.is_file():
                prod_files.append(str(fp.resolve()))
    prod_files = list(dict.fromkeys(prod_files))

    os.environ["MAST_WORK_KEY"] = case_id
    os.environ["MAST_C_TEST_DIRS"] = str(tests_dir.resolve())
    os.environ["MAST_C_PROD_FILES"] = "\n".join(prod_files)
    os.environ.pop("MAST_KEEP_NAMES", None)
    os.environ["MAST_FORCE_REBUILD"] = "1"

    # ---- semantic + lexical inputs --------------------------------------
    from test_summarizer import find_test_cases, summarise_test_cases
    from lexical_analysis.build_bm25_index import parse_tests_from_file, build_bm25_index
    from static_analysis.tree import generate_call_graph
    from retriever_builder import RAG_DB

    docs, n_units = find_test_cases(tests_dir, "**/*.c", debug=False)
    result["n_units"] = n_units
    if not docs:
        result["error"] = "no C/C++ test units in harness"
        return result

    corpus = parse_tests_from_file("tests_tmp.txt")
    bm25_dir = ROOT / "lexical_analysis" / f"bm25_index_{case_id}"
    if bm25_dir.is_dir():
        shutil.rmtree(bm25_dir, ignore_errors=True)
    build_bm25_index(test_corpus=corpus, repo_path=str(inp))

    # Summaries with a content-hash cache (same harness across samples is common).
    if args.no_summary:
        for d in docs:
            d.page_content = f"Test name: {d.metadata.get('test_name')}\n" + d.page_content[:1500]
    else:
        todo = []
        for d in docs:
            h = hashlib.sha256(d.page_content.encode("utf-8", errors="replace")).hexdigest()
            if h in summary_cache:
                d.page_content = summary_cache[h]
            else:
                d._cache_hash = h
                todo.append(d)
        if todo:
            summarise_test_cases(todo)
            for d in todo:
                summary_cache[getattr(d, "_cache_hash", "")] = d.page_content
            (out_dir / "summary_cache.json").write_text(
                json.dumps(summary_cache, ensure_ascii=False, indent=1), encoding="utf-8"
            )

    summary_file = ROOT / "Test_Summaries" / f"summaries_of_test_cases_{case_id}.txt"
    summary_file.parent.mkdir(parents=True, exist_ok=True)
    with open(summary_file, "w", encoding="utf-8") as f:
        for d in docs:
            f.write(d.page_content + "\n###\n")

    generate_call_graph(repo_path=str(inp), module_path="", test_dir="")
    retriever = RAG_DB(summary_path=str(summary_file), parent_commit="v9shared").retriever_relevant()

    # ---- run the graph per changed production function ------------------
    from graph import app
    from static_analysis.tree import _C_CALL_RE
    units_by_name = {d.metadata.get("test_name"): d.metadata.get("source") for d in docs}
    harness_calls = set()
    for d in docs:
        harness_calls |= set(_C_CALL_RE.findall(d.page_content))
    rows = changed_rows(diff_text, source_dir, meta, args.max_rows,
                        prefer_names=harness_calls)
    all_static, all_bm25, all_rag, all_fusion, all_common = [], [], [], [], []
    all_weighted, all_pc_common, all_pc_weighted, all_postcheck = [], [], [], []
    any_update = False

    for row in rows:
        inputs = {
            "user_input": row["user_input"],
            "repo_path": str(inp),
            "changed_source_file": row["file"],
            "file_content": row["file_content"],
            "changed_source_class": repr([row["class"]]),
            "changed_source_method": repr([row["method"]]),
            "retriever": retriever,
            "commit_hash": case_id,
        }
        row_out = {"file": row["file"], "function": row["method"]}
        try:
            resp = app.invoke(inputs)
            row_out["needs_update"] = bool(resp.get("needs_update"))
            if not resp.get("needs_update"):
                row_out["maintenance_reason"] = resp.get("maintenance_decision", "")
                result["rows"].append(row_out)
                continue
            any_update = True
            st = as_list(resp.get("static_analysis_tests"))
            bm = as_list(resp.get("lexical_analysis_tests"))
            rg = rag_names(resp.get("rag_result"))
            fu = as_list(resp.get("llm_fusion_changed_methods"))
            co = as_list(resp.get("common_methods"))
            we = as_list(resp.get("weighted_methods"))
            pc = as_list(resp.get("postcheck_methods"))
            pcc = as_list(resp.get("postcheck_methods_common_ones"))
            pcw = as_list(resp.get("postcheck_methods_weighted_ones"))
            for bucket, vals in ((all_static, st), (all_bm25, bm), (all_rag, rg),
                                 (all_fusion, fu), (all_common, co), (all_weighted, we),
                                 (all_pc_common, pcc), (all_pc_weighted, pcw),
                                 (all_postcheck, pc)):
                bucket.extend(vals)
            row_out.update({"static": st, "bm25": bm, "rag": rg, "fusion": fu,
                            "common": co, "weighted": we, "postcheck": pc,
                            "postcheck_common": pcc, "postcheck_weighted": pcw})
        except Exception as exc:
            row_out["error"] = f"{type(exc).__name__}: {exc}"
        result["rows"].append(row_out)

    row_errors = [r.get("error") for r in result["rows"] if r.get("error")]
    if row_errors:
        result["error"] = f"{len(row_errors)} row error(s): {row_errors[0]}"

    result["needs_update"] = any_update
    result["static"] = ordered_union([all_static])
    result["bm25"] = ordered_union([all_bm25])
    result["rag"] = ordered_union([all_rag])
    result["fusion"] = ordered_union([all_fusion])
    result["common"] = ordered_union([all_common])
    result["weighted"] = ordered_union([all_weighted])
    result["postcheck_common"] = ordered_union([all_pc_common])
    result["postcheck_weighted"] = ordered_union([all_pc_weighted])
    result["shortlist"] = ordered_union([all_postcheck])
    result["shortlist_files"] = list(dict.fromkeys(
        units_by_name.get(n, "") for n in result["shortlist"] if units_by_name.get(n)))
    evidence = ordered_union([result["fusion"], result["static"], result["bm25"], result["rag"]])
    result["evidence_files"] = list(dict.fromkeys(
        units_by_name.get(n, "") for n in evidence if units_by_name.get(n)))
    return result


# ---------------------------------------------------------------------------
# output
# ---------------------------------------------------------------------------
CSV_FIELDS = [
    "case_id", "project", "label", "visibility", "degradation_type",
    "harness_target", "needs_update", "n_units", "shortlist", "shortlist_files",
    "evidence_files", "static", "bm25", "rag", "fusion", "common", "weighted",
    "postcheck_common", "postcheck_weighted", "error",
]


def write_outputs(results: list, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / "v9_shortlist.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        w.writeheader()
        for r in results:
            row = {k: r.get(k, "") for k in CSV_FIELDS}
            for k in ("shortlist", "shortlist_files", "evidence_files", "static",
                      "bm25", "rag", "fusion", "common", "weighted",
                      "postcheck_common", "postcheck_weighted"):
                row[k] = "; ".join(as_list(r.get(k)))
            w.writerow(row)

    (out_dir / "v9_shortlist.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8"
    )

    # Two verdicts: the maintenance gate and the confirmed post-checked shortlist.
    def _prf(pred_key):
        tp = fp = fn = tn = 0
        for r in results:
            pos = r.get("label") == "positive"
            pred = bool(as_list(r.get(pred_key)))
            tp += int(pos and pred)
            fp += int((not pos) and pred)
            fn += int(pos and not pred)
            tn += int((not pos) and not pred)
        p = tp / max(1, tp + fp)
        rc = tp / max(1, tp + fn)
        f = 2 * p * rc / max(1e-9, p + rc)
        return tp, fp, fn, tn, p, rc, f

    # needs_update is a bool, not a list; map it for _prf.
    for r in results:
        r["needs_update_flag"] = [1] if r.get("needs_update") else []
    g = _prf("needs_update_flag")
    s = _prf("shortlist")

    lines = [
        "# Dataset-v9 C/C++ shortlist (MAST)",
        "",
        f"- samples: {len(results)}",
        f"- maintenance gate vs label: TP={g[0]} FP={g[1]} FN={g[2]} TN={g[3]} "
        f"precision={g[4]:.3f} recall={g[5]:.3f} F1={g[6]:.3f}",
        f"- confirmed shortlist vs label: TP={s[0]} FP={s[1]} FN={s[2]} TN={s[3]} "
        f"precision={s[4]:.3f} recall={s[5]:.3f} F1={s[6]:.3f}",
        "",
        "> `needs_update` is the maintenance gate; `shortlist` is the post-checked,",
        "> actionable list of harness function(s). A sample is on the shortlist when",
        "> the post-check confirms at least one harness function.",
        "",
        "## Per-sample result",
        "",
        "| case | project | label | gate | shortlist functions | harness files |",
        "|---|---|---|---|---|---|",
    ]
    for r in results:
        lines.append(
            f"| {r['case_id']} | {r['project']} | {r['label']} | "
            f"{'YES' if r['needs_update'] else 'no'} | "
            f"{', '.join(as_list(r['shortlist'])) or '—'} | "
            f"{', '.join(Path(x).name for x in as_list(r['shortlist_files'])) or '—'} |"
        )

    confirmed = [r for r in results if as_list(r["shortlist"])]
    gate_only = [r for r in results if r["needs_update"] and not as_list(r["shortlist"])]
    lines += ["", f"## Confirmed degraded-harness shortlist ({len(confirmed)})", ""]
    for r in confirmed:
        funcs = as_list(r["shortlist"])
        files = [Path(x).name for x in as_list(r["shortlist_files"])]
        lines.append(
            f"- **{r['case_id']} {r['project']}** target=`{r['harness_target']}` "
            f"→ {', '.join(funcs)} [{', '.join(files) or '—'}]"
        )
    if gate_only:
        lines += ["", f"## Gate flagged, no confirmed function ({len(gate_only)})", ""]
        for r in gate_only:
            ev = [Path(x).name for x in as_list(r.get("evidence_files"))]
            lines.append(
                f"- {r['case_id']} {r['project']} target=`{r['harness_target']}` "
                f"(route evidence: {', '.join(ev) or 'none'})"
            )
    (out_dir / "v9_shortlist.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description="Run MAST over the harness-degradation dataset")
    ap.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    ap.add_argument("--out", type=Path, default=ROOT / "dataset_results" / "v9")
    ap.add_argument("--limit", type=int, default=0, help="only the first N cases")
    ap.add_argument("--only", default="", help="substring filter on case dir name (e.g. V3-01)")
    ap.add_argument("--max-tests", type=int, default=30, help="max harness functions per case")
    ap.add_argument("--max-rows", type=int, default=10, help="max changed functions per case")
    ap.add_argument("--bm25-top-k", type=int, default=10)
    ap.add_argument("--bm25-min-score", type=float, default=0.1)
    ap.add_argument("--rag-top-k", type=int, default=50)
    ap.add_argument("--rag-threshold", type=float, default=0.01)
    ap.add_argument("--no-summary", action="store_true",
                    help="skip LLM summaries (fast smoke; uses raw test bodies)")
    ap.add_argument("--resume", action="store_true",
                    help="skip cases already completed in <out>/v9_shortlist.json")
    args = ap.parse_args()

    configure_env(args)
    out_dir = args.out.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    cache_path = out_dir / "summary_cache.json"
    summary_cache = load_json(cache_path) if cache_path.exists() else {}

    cases = list(iter_cases(args.dataset))
    if args.only:
        toks = [t.strip() for t in args.only.split(",") if t.strip()]
        cases = [c for c in cases if any(t in c.name for t in toks)]
    if args.limit:
        cases = cases[: args.limit]
    print(f"MAST C/C++ | mode={os.getenv('MAST_LLM_MODE')} | {len(cases)} case(s)")

    results = []
    done = set()
    if args.resume:
        prev_path = out_dir / "v9_shortlist.json"
        prev = load_json(prev_path) if prev_path.exists() else []
        if isinstance(prev, dict):
            prev = prev.get("results", [])
        allowed = {c.name for c in cases}

        def _failed(r):
            if r.get("error"):
                return True
            return any((row or {}).get("error") for row in (r.get("rows") or []))

        prev = [r for r in prev if isinstance(r, dict)
                and r.get("dir") in allowed and not _failed(r)]
        results.extend(prev)
        done = {r.get("dir") for r in prev}
        print(f"[resume] {len(prev)} completed case(s) loaded", flush=True)

    for idx, case_dir in enumerate(cases, 1):
        if case_dir.name in done:
            print(f"\n=== [{idx}/{len(cases)}] {case_dir.name} === "
                  f"(already done, skipped)", flush=True)
            continue
        print(f"\n=== [{idx}/{len(cases)}] {case_dir.name} ===", flush=True)
        try:
            r = run_case(case_dir, out_dir, args, summary_cache)
        except Exception as exc:
            r = {"case_id": case_dir.name.split("_")[0], "dir": case_dir.name,
                 "project": "", "label": "", "needs_update": False,
                 "shortlist": [], "shortlist_files": [], "rows": [],
                 "error": f"{type(exc).__name__}: {exc}"}
            traceback.print_exc()
        print(f"    -> needs_update={r['needs_update']} shortlist={r['shortlist']} "
              f"{'ERR: ' + r['error'] if r.get('error') else ''}", flush=True)
        results.append(r)
        write_outputs(results, out_dir)  # incremental checkpoint

    write_outputs(results, out_dir)
    print(f"\n✅ Wrote {out_dir / 'v9_shortlist.csv'}")
    print(f"✅ Wrote {out_dir / 'v9_shortlist.md'}")


if __name__ == "__main__":
    main()
