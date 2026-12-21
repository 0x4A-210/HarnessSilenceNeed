"""Compare the old diff->function mapping run with the new-mapping run.

  old: dataset_results/v9/v9_shortlist.csv
  new: dataset_results/v9_newmap/v9_shortlist.csv

Writes dataset_results/v9_newmap/newmap_vs_old.md / .csv.
"""
from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OLD = ROOT / "dataset_results" / "v9" / "v9_shortlist.csv"
NEW = ROOT / "dataset_results" / "v9_newmap" / "v9_shortlist.csv"
OUT_MD = ROOT / "dataset_results" / "v9_newmap" / "newmap_vs_old.md"
OUT_CSV = ROOT / "dataset_results" / "v9_newmap" / "newmap_vs_old.csv"


def load(path: Path) -> list:
    return list(csv.DictReader(open(path, encoding="utf-8-sig")))


def truthy(v) -> bool:
    return str(v).strip().lower() == "true"


def nonempty(v) -> bool:
    return bool(str(v).strip())


def metrics(preds, labels) -> dict:
    tp = fp = fn = tn = 0
    for p, y in zip(preds, labels):
        if y == 1 and p == 1:
            tp += 1
        elif y == 0 and p == 1:
            fp += 1
        elif y == 1 and p == 0:
            fn += 1
        else:
            tn += 1
    total = max(1, tp + fp + fn + tn)
    prec = tp / max(1, tp + fp)
    rec = tp / max(1, tp + fn)
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "acc": (tp + tn) / total, "prec": prec, "rec": rec,
            "f1": 2 * prec * rec / max(1e-9, prec + rec),
            "f2": 5 * prec * rec / max(1e-9, 4 * prec + rec)}


def stage_metrics(rows: list) -> dict:
    labels = [1 if r["label"] == "positive" else 0 for r in rows]
    return {
        "maintenance": metrics([1 if truthy(r["needs_update"]) else 0 for r in rows], labels),
        "fusion": metrics([1 if nonempty(r["fusion"]) else 0 for r in rows], labels),
        "postcheck": metrics([1 if nonempty(r["shortlist"]) else 0 for r in rows], labels),
    }


def pct(x: float) -> str:
    return f"{x * 100:.1f}%"


def msg(name: str, m: dict) -> str:
    return (f"TP={m['tp']} FP={m['fp']} FN={m['fn']} TN={m['tn']} "
            f"Acc={pct(m['acc'])} P={pct(m['prec'])} R={pct(m['rec'])} "
            f"F1={pct(m['f1'])} F2={pct(m['f2'])}")


def main() -> None:
    old, new = load(OLD), load(NEW)
    om, nm = stage_metrics(old), stage_metrics(new)
    old_map = {r["case_id"]: r for r in old}
    new_map = {r["case_id"]: r for r in new}

    lines = [
        "# Dataset-v9：旧映射 vs 新映射（全量 48 条）",
        "",
        "- 旧映射：函数/方法为主，头文件/struct/class/宏 hunk 会退化成 `uint32_t`/`namespace`，"
        "纯配置 diff 会 `rows=0`。",
        "- 新映射：AST 增加 struct/union/enum/class/typedef/`#define`；优先最内层符号；"
        "过滤类型/关键字；配置/构建 diff 用 CONFIG pseudo-symbol 兜底。",
        "- 同一 LLM（qwen3-coder-flash, temperature=0）、同一 caps（max-tests 8, max-rows 6）；"
        "差异主要来自映射，少量可能来自 LLM 的正常方差。",
        "",
        "## 三阶段指标",
        "",
        "| 阶段 | 映射 | TP | FP | FN | TN | Accuracy | Precision | Recall | F1 | F2 |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for stage in ("maintenance", "fusion", "postcheck"):
        for label, mm in (("旧", om), ("新", nm)):
            m = mm[stage]
            lines.append(
                f"| {stage} | {label} | {m['tp']} | {m['fp']} | {m['fn']} | {m['tn']} | "
                f"{pct(m['acc'])} | {pct(m['prec'])} | {pct(m['rec'])} | "
                f"{pct(m['f1'])} | {pct(m['f2'])} |"
            )

    lines += [
        "",
        "## 逐样本变化（gate 或 post-check 发生变化的样本）",
        "",
        "| 样本 | 项目 | 标签 | gate 旧→新 | postcheck 旧→新 | 变化说明 |",
        "|---|---|---|---|---|---|",
    ]
    changed = 0
    for cid in sorted(old_map):
        o, n = old_map[cid], new_map[cid]
        og, ng = truthy(o["needs_update"]), truthy(n["needs_update"])
        op, np_ = nonempty(o["shortlist"]), nonempty(n["shortlist"])
        if og == ng and op == np_:
            continue
        changed += 1
        note = []
        if not og and ng:
            note.append("gate 打开")
        if og and not ng:
            note.append("gate 关闭")
        if not op and np_:
            note.append("postcheck 新增命中")
        if op and not np_:
            note.append("postcheck 丢失")
        lines.append(
            f"| {cid} | {o['project']} | {'正' if o['label'] == 'positive' else '负'} | "
            f"{og}→{ng} | {op}→{np_} | {'；'.join(note)} |"
        )
    if not changed:
        lines.append("| — | — | — | — | — | 无变化 |")

    lines += [
        "",
        "## 结论",
        "",
        f"- 维护门：{msg('old', om['maintenance'])} → {msg('new', nm['maintenance'])}",
        f"- 融合：{msg('old', om['fusion'])} → {msg('new', nm['fusion'])}",
        f"- Post-check：{msg('old', om['postcheck'])} → {msg('new', nm['postcheck'])}",
        f"- 逐样本发生变化：{changed} 条（见上表）。",
        "",
        "## 复现",
        "",
        "```bash",
        "cd _official_clone",
        "PY=../01_MAST复现/code/repro/.venv/Scripts/python.exe",
        "mkdir -p dataset_results/v9_newmap",
        "cp dataset_results/v9/summary_cache.json dataset_results/v9_newmap/",
        "PYTHONUTF8=1 \"$PY\" run_dataset_v9.py --out dataset_results/v9_newmap \\",
        "    --max-tests 8 --max-rows 6",
        "PYTHONUTF8=1 \"$PY\" eval_newmap_vs_old.py",
        "PYTHONUTF8=1 \"$PY\" eval_three_stages.py --out dataset_results/v9_newmap \\",
        "    --note '新映射：struct/class/typedef/宏 + CONFIG fallback'",
        "```",
    ]

    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")

    with open(OUT_CSV, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["setting", "stage", "tp", "fp", "fn", "tn", "accuracy",
                    "precision", "recall", "f1", "f2"])
        for label, mm in (("old", om), ("new", nm)):
            for stage, m in mm.items():
                w.writerow([label, stage, m["tp"], m["fp"], m["fn"], m["tn"],
                            f"{m['acc']:.4f}", f"{m['prec']:.4f}", f"{m['rec']:.4f}",
                            f"{m['f1']:.4f}", f"{m['f2']:.4f}"])

    print(f"Wrote {OUT_MD}")
    print(f"Wrote {OUT_CSV}")
    for stage in ("maintenance", "fusion", "postcheck"):
        print(f"OLD {stage:12} {msg('old', om[stage])}")
        print(f"NEW {stage:12} {msg('new', nm[stage])}")
    print(f"changed cases: {changed}")


if __name__ == "__main__":
    main()
