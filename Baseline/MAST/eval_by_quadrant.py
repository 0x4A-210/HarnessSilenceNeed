"""Four-quadrant metrics for Dataset-v9.

Dataset-v9 is balanced on two axes: label (positive / negative) x visibility
(explicit / silent), giving four quadrants of 12 samples each.  This script
re-computes the three MAST checkpoints for each quadrant, for the three model
configurations (same code / same new mapping):

  flash_all          v9_newmap    summary + all agents = qwen3-coder-flash
  flash_summary_max  v9_strong    summary = flash, agents = qwen-max
  max_all            v9_max_all   summary + all agents = qwen-max

Because a quadrant is pure-positive or pure-negative, Precision / F1 are
structurally degenerate.  Report the meaningful rates instead:
  positive quadrant -> positive recall  = TP / n
  negative quadrant -> negative accuracy = TN / n

It also breaks the positive half into four cells: visibility x introduced
(6 samples each): explicit-current, explicit-preexisting, silent-current,
silent-preexisting.

Usage:
  python eval_by_quadrant.py --out dataset_results/by_quadrant
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from eval_by_type import DEFAULT_RUNS, STAGES, load_run, pct, stage_predictions

ROOT = Path(__file__).resolve().parent
DEFAULT_DATASET = ROOT.parent / "Dataset-v9" / "Dataset-v7" / "dataset"

RUNS = [
    ("flash_all", "full flash（v9_newmap）"),
    ("flash_summary_max", "摘要 flash + 后段 max（v9_strong）"),
    ("max_all", "full max（v9_max_all）"),
]

QUADRANTS = [
    ("pos_explicit", "正-显式", "positive", "explicit"),
    ("pos_silent", "正-隐式", "positive", "silent"),
    ("neg_explicit", "负-显式", "negative", "explicit"),
    ("neg_silent", "负-隐式", "negative", "silent"),
]

POS_CELLS = [
    ("pos_explicit_current", "显式-本次", "explicit", True),
    ("pos_explicit_preexisting", "显式-非本次", "explicit", False),
    ("pos_silent_current", "隐式-本次", "silent", True),
    ("pos_silent_preexisting", "隐式-非本次", "silent", False),
]


def load_case_labels(dataset_root: Path) -> dict:
    """id -> {visibility, introduced} from label.json (evaluation metadata).

    Only `dataset/cases/` is read.  `dataset/extension/` reuses ids V3-12,
    V3-13 and V3-33 (old/replaced samples), so including it would overwrite
    the main-set metadata for those ids.
    """
    cases_dir = dataset_root / "cases"
    root = cases_dir if cases_dir.is_dir() else dataset_root
    out = {}
    for lj in root.rglob("label.json"):
        d = json.loads(lj.read_text(encoding="utf-8"))
        out[d["id"]] = {
            "visibility": d.get("need_visibility", ""),
            "introduced": d.get("introduced_by_this_change"),
        }
    return out


def add_full_metrics(m: dict) -> dict:
    """Add Acc / P / R / F1 / F2; None means the denominator was 0."""
    n = m["n"]
    tp, fp, fn, tn = m["tp"], m["fp"], m["fn"], m["tn"]
    acc = (tp + tn) / n if n else None
    prec = tp / (tp + fp) if (tp + fp) else None
    rec = tp / (tp + fn) if (tp + fn) else None
    f1 = (2 * prec * rec / (prec + rec)
          if prec is not None and rec is not None and (prec + rec) else None)
    f2 = (5 * prec * rec / (4 * prec + rec)
          if prec is not None and rec is not None and (4 * prec + rec) else None)
    m.update({"accuracy": acc, "precision": prec, "recall": rec, "f1": f1, "f2": f2})
    return m


def quadrant_metrics(rows: list, preds: list, kind: str, visibility: str) -> dict:
    idx = [i for i, r in enumerate(rows)
           if r["label"] == kind and r["visibility"] == visibility]
    n = len(idx)
    hits = sum(preds[i] for i in idx)
    if kind == "positive":
        tp, fn, fp, tn = hits, n - hits, 0, 0
        pos_rec, neg_acc = (hits / n if n else None), None
    else:
        tp, fn, fp, tn = 0, 0, hits, n - hits
        pos_rec, neg_acc = None, ((n - hits) / n if n else None)
    return add_full_metrics({
        "n": n, "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "pos_rec": pos_rec, "neg_acc": neg_acc, "hits": hits,
    })


def positive_cell_metrics(rows: list, preds: list, case_labels: dict,
                          visibility: str, introduced) -> dict:
    idx = []
    for i, r in enumerate(rows):
        meta = case_labels.get(r["case_id"], {})
        if (r["label"] == "positive" and r["visibility"] == visibility
                and meta.get("introduced") == introduced):
            idx.append(i)
    n = len(idx)
    hits = sum(preds[i] for i in idx)
    return add_full_metrics({
        "n": n, "hits": hits, "tp": hits, "fp": 0, "fn": n - hits, "tn": 0,
        "rec": hits / n if n else None,
    })


def evaluate(rows: list, case_labels: dict) -> dict:
    preds = stage_predictions(rows)
    out = {}
    for stage, _ in STAGES:
        quads = {}
        for key, _, kind, vis in QUADRANTS:
            quads[key] = quadrant_metrics(rows, preds[stage], kind, vis)
        cells = {}
        for key, _, vis, intro in POS_CELLS:
            cells[key] = positive_cell_metrics(rows, preds[stage], case_labels, vis, intro)
        out[stage] = {"quadrants": quads, "cells": cells}
    return out


def cell_text(m: dict, kind: str) -> str:
    if kind == "positive":
        return f"{m['tp']}/{m['n']} = {pct(m['pos_rec'])}"
    return f"{m['tn']}/{m['n']} = {pct(m['neg_acc'])}"


def fmt(x) -> str:
    return "—" if x is None else pct(x)


def csv_val(x) -> str:
    return "" if x is None else f"{x:.4f}"


def write_md(path: Path, evals: dict, case_labels: dict) -> None:
    lines = [
        "# Dataset-v9 × C/C++ MAST：四象限指标",
        "",
        "- 数据集：48 条 = 正/负 × 显式/隐式，四个象限各 12 条。",
        "- 三个配置同代码、同映射（新映射），只差模型分配：",
    ]
    for key, label in RUNS:
        lines.append(f"  - `{key}`：{label}")
    lines += [
        "- 公共设置：embedding `text-embedding-v3`，temperature=0，"
        "caps 为 max-tests 8 / max-rows 6。",
        "",
        "> 象限是纯正例或纯负例，全套指标仍列出，但 Precision / Recall / F1 / F2 "
        "会出现结构性值或未定义（显示 —）：正象限 FP=TN=0（Precision=1，F1/F2 只由 "
        "Recall 决定）；负象限 TP=FN=0（Recall、F1、F2 无定义）。跨象限比较请用正象限 "
        "Recall 和负象限 Accuracy；F1/F2 只在正负混合的子集里比较。",
        "",
        "## 0. 四象限定义",
        "",
        "| 象限 | 标签 | 可见性 | n |",
        "|---|---|---|---:|",
    ]
    for key, label, kind, vis in QUADRANTS:
        n = evals[RUNS[0][0]]["postcheck"]["quadrants"][key]["n"]
        lines.append(f"| {label} | {'正' if kind == 'positive' else '负'} | {vis} | {n} |")
    lines.append("")

    for stage, stage_label in STAGES:
        lines += [
            f"## {stage_label}",
            "",
            "| 象限 | 配置 | n | TP | FP | FN | TN | Accuracy | Precision | Recall | F1 | F2 |",
            "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
        for key, label in RUNS:
            for qkey, qlabel, kind, _ in QUADRANTS:
                m = evals[key][stage]["quadrants"][qkey]
                lines.append(
                    f"| {qlabel} | {label} | {m['n']} | {m['tp']} | {m['fp']} | "
                    f"{m['fn']} | {m['tn']} | {fmt(m['accuracy'])} | "
                    f"{fmt(m['precision'])} | {fmt(m['recall'])} | "
                    f"{fmt(m['f1'])} | {fmt(m['f2'])} |"
                )
        lines.append("")

    lines += [
        "## 正例内部四格：可见性 × 引入方式（Post-check）",
        "",
        "| 格子 | 配置 | n | TP | FP | FN | TN | Accuracy | Precision | Recall | F1 | F2 |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for key, label in RUNS:
        for ckey, clabel, _, _ in POS_CELLS:
            m = evals[key]["postcheck"]["cells"][ckey]
            lines.append(
                f"| {clabel} | {label} | {m['n']} | {m['tp']} | {m['fp']} | "
                f"{m['fn']} | {m['tn']} | {fmt(m['accuracy'])} | "
                f"{fmt(m['precision'])} | {fmt(m['recall'])} | "
                f"{fmt(m['f1'])} | {fmt(m['f2'])} |"
            )
    lines += [
        "",
        "## 要点",
        "",
        "- **Post-check 四象限**：",
    ]
    for key, label in RUNS:
        q = evals[key]["postcheck"]["quadrants"]
        lines.append(
            f"  - {label}：正-显式 {pct(q['pos_explicit']['pos_rec'])}，"
            f"正-隐式 {pct(q['pos_silent']['pos_rec'])}；"
            f"负-显式 {pct(q['neg_explicit']['neg_acc'])}，"
            f"负-隐式 {pct(q['neg_silent']['neg_acc'])}。"
        )
    lines += [
        "- **摘要 flash + 后段 max 的短板在“隐式负例”**：Post-check 负-显式 50.0%，"
        "负-隐式只有 16.7%；维护阶段更极端（16.7% / 8.3%）。",
        "- **正例内部**：“本次引入”普遍好于“非本次”；“隐式-本次”最好，"
        "“隐式-非本次”最难（full flash 0/6，摘要 flash + 后段 max 3/6）。",
        "- **阶段规律**：维护/融合阶段正例召回高、负例准确率低；post-check 主要"
        "收负例准确率，代价是正例召回。",
        "- **指标口径提醒**：正象限 FP=TN=0，Precision 恒为 1，F1/F2 只随 Recall 变；"
        "负象限 TP=FN=0，Recall/F1/F2 未定义。因此跨象限比较看正象限 Recall 和"
        "负象限 Accuracy，F1/F2 只在正负混合的子集（如分类型表）里比较。",
        "- **样本量提醒**：每个象限 12 条、每个正例小格 6 条，一格 8.3–16.7pp，"
        "只适合归因。",
        "",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_csv(path: Path, evals: dict) -> None:
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["run", "stage", "quadrant", "n", "hits", "tp", "fp", "fn", "tn",
                    "accuracy", "precision", "recall", "f1", "f2",
                    "positive_recall", "negative_accuracy"])
        for key, _ in RUNS:
            for stage, _ in STAGES:
                for qkey, _, _, _ in QUADRANTS:
                    m = evals[key][stage]["quadrants"][qkey]
                    w.writerow([
                        key, stage, qkey, m["n"], m["hits"], m["tp"], m["fp"],
                        m["fn"], m["tn"],
                        csv_val(m["accuracy"]), csv_val(m["precision"]),
                        csv_val(m["recall"]), csv_val(m["f1"]), csv_val(m["f2"]),
                        csv_val(m["pos_rec"]), csv_val(m["neg_acc"]),
                    ])


def write_cells_csv(path: Path, evals: dict) -> None:
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["run", "stage", "cell", "n", "hits", "tp", "fp", "fn", "tn",
                    "accuracy", "precision", "recall", "f1", "f2"])
        for key, _ in RUNS:
            for stage, _ in STAGES:
                for ckey, _, _, _ in POS_CELLS:
                    m = evals[key][stage]["cells"][ckey]
                    w.writerow([
                        key, stage, ckey, m["n"], m["hits"], m["tp"], m["fp"],
                        m["fn"], m["tn"],
                        csv_val(m["accuracy"]), csv_val(m["precision"]),
                        csv_val(m["recall"]), csv_val(m["f1"]), csv_val(m["f2"]),
                    ])


def main() -> None:
    ap = argparse.ArgumentParser(description="Four-quadrant metrics for Dataset-v9")
    ap.add_argument("--out", default=str(ROOT / "dataset_results" / "by_quadrant"))
    ap.add_argument("--dataset", default=str(DEFAULT_DATASET))
    args = ap.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    case_labels = load_case_labels(Path(args.dataset))
    evals = {key: evaluate(load_run(DEFAULT_RUNS[key]), case_labels) for key, _ in RUNS}

    md_path = out_dir / "MAST_Dataset-v9_四象限指标.md"
    write_md(md_path, evals, case_labels)
    write_csv(out_dir / "quadrant_metrics.csv", evals)
    write_cells_csv(out_dir / "positive_cells.csv", evals)

    print(f"Wrote {md_path}")
    print(f"Wrote {out_dir / 'quadrant_metrics.csv'}")
    print(f"Wrote {out_dir / 'positive_cells.csv'}")
    for key, label in RUNS:
        q = evals[key]["postcheck"]["quadrants"]
        print(f"[{key}] postcheck: "
              f"正显式 {pct(q['pos_explicit']['pos_rec'])} / 正隐式 {pct(q['pos_silent']['pos_rec'])} / "
              f"负显式 {pct(q['neg_explicit']['neg_acc'])} / 负隐式 {pct(q['neg_silent']['neg_acc'])}")


if __name__ == "__main__":
    main()
