"""Compare two Dataset-v9 runs (same 48 samples, different settings/models).

Usage:
  python compare_runs.py --old <run_dir> --new <run_dir> --out <out_dir> \
      --old-label "qwen3-coder-flash" --new-label "qwen-max"
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent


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


def msg(m: dict) -> str:
    return (f"TP={m['tp']} FP={m['fp']} FN={m['fn']} TN={m['tn']} "
            f"Acc={pct(m['acc'])} P={pct(m['prec'])} R={pct(m['rec'])} "
            f"F1={pct(m['f1'])} F2={pct(m['f2'])}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--old", required=True, help="run dir with v9_shortlist.csv")
    ap.add_argument("--new", required=True, help="run dir with v9_shortlist.csv")
    ap.add_argument("--out", required=True)
    ap.add_argument("--old-label", default="old")
    ap.add_argument("--new-label", default="new")
    args = ap.parse_args()

    old_dir, new_dir, out_dir = Path(args.old), Path(args.new), Path(args.out)
    old = load(old_dir / "v9_shortlist.csv")
    new = load(new_dir / "v9_shortlist.csv")
    om, nm = stage_metrics(old), stage_metrics(new)
    old_map = {r["case_id"]: r for r in old}
    new_map = {r["case_id"]: r for r in new}

    lines = [
        f"# Dataset-v9：{args.old_label} vs {args.new_label}",
        "",
        f"- 旧：`{args.old_label}`（{old_dir}）",
        f"- 新：`{args.new_label}`（{new_dir}）",
        "- 同一 48 条样本、同一 caps（max-tests 8, max-rows 6）；指标口径同论文 §4.4。",
        "",
        "## 三阶段指标",
        "",
        "| 阶段 | 设置 | TP | FP | FN | TN | Accuracy | Precision | Recall | F1 | F2 |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for stage in ("maintenance", "fusion", "postcheck"):
        for label, mm in ((args.old_label, om), (args.new_label, nm)):
            m = mm[stage]
            lines.append(
                f"| {stage} | {label} | {m['tp']} | {m['fp']} | {m['fn']} | {m['tn']} | "
                f"{pct(m['acc'])} | {pct(m['prec'])} | {pct(m['rec'])} | "
                f"{pct(m['f1'])} | {pct(m['f2'])} |"
            )

    lines += [
        "",
        "## 逐样本变化（gate 或 post-check 变化）",
        "",
        "| 样本 | 项目 | 标签 | gate 旧→新 | postcheck 旧→新 | 说明 |",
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
        f"- 维护门：{msg(om['maintenance'])} → {msg(nm['maintenance'])}",
        f"- 融合：{msg(om['fusion'])} → {msg(nm['fusion'])}",
        f"- Post-check：{msg(om['postcheck'])} → {msg(nm['postcheck'])}",
        f"- 逐样本变化：{changed} 条。",
        "",
    ]

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "compare.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    with open(out_dir / "compare.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["setting", "stage", "tp", "fp", "fn", "tn", "accuracy",
                    "precision", "recall", "f1", "f2"])
        for label, mm in ((args.old_label, om), (args.new_label, nm)):
            for stage, m in mm.items():
                w.writerow([label, stage, m["tp"], m["fp"], m["fn"], m["tn"],
                            f"{m['acc']:.4f}", f"{m['prec']:.4f}", f"{m['rec']:.4f}",
                            f"{m['f1']:.4f}", f"{m['f2']:.4f}"])
    print(f"Wrote {out_dir / 'compare.md'}")
    print(f"Wrote {out_dir / 'compare.csv'}")
    for stage in ("maintenance", "fusion", "postcheck"):
        print(f"{args.old_label:20} {stage:12} {msg(om[stage])}")
        print(f"{args.new_label:20} {stage:12} {msg(nm[stage])}")
    print(f"changed cases: {changed}")


if __name__ == "__main__":
    main()
