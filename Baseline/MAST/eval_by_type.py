"""Per-degradation-type metrics for Dataset-v9, by model configuration and stage.

Three model configurations share the same code and the same (new) mapping; only
the model assignment differs:

  flash_all          v9_newmap    summary + all agents = qwen3-coder-flash
  flash_summary_max  v9_strong    summary = flash, agents = qwen-max
  max_all            v9_max_all   summary + all agents = qwen-max

Dataset-v9 has 48 samples: 6 degradation types x 8 (4 positive / 4 negative).

Report layout
  Part 1: one table per configuration, 6 types x Post-check metrics
  Part 2: one table per stage (maintenance / fusion / postcheck),
          6 types x 3 configurations

Usage:
  python eval_by_type.py
  python eval_by_type.py --primary flash_all --out dataset_results/by_type
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent

DEFAULT_RUNS = {
    "flash_all": ROOT / "dataset_results" / "v9_newmap",
    "flash_summary_max": ROOT / "dataset_results" / "v9_strong",
    "max_all": ROOT / "dataset_results" / "v9_max_all",
}
DEFAULT_LABELS = {
    "flash_all": "full flash（v9_newmap）",
    "flash_summary_max": "摘要 flash + 后段 max（v9_strong）",
    "max_all": "full max（v9_max_all）",
}
RUN_NOTES = {
    "flash_all": "摘要 + 维护/定位/融合/post-check 全部 `qwen3-coder-flash`",
    "flash_summary_max": "摘要 `qwen3-coder-flash`；维护/定位/融合/post-check `qwen-max`",
    "max_all": "摘要 + 维护/定位/融合/post-check 全部 `qwen-max`",
}

TYPES = ["api", "configuration", "input_format", "state", "lifecycle", "mix"]
STAGES = [
    ("maintenance", "维护判断后（Maintenance Prediction）"),
    ("fusion", "fusion 后（Fusion / Without Post-Check）"),
    ("postcheck", "Post-check 后（Full MAST）"),
]


def truthy(value) -> bool:
    return str(value).strip().lower() == "true"


def nonempty(value) -> bool:
    return bool(str(value).strip())


def stage_predictions(rows: list) -> dict:
    return {
        "maintenance": [1 if truthy(r["needs_update"]) else 0 for r in rows],
        "fusion": [1 if nonempty(r["fusion"]) else 0 for r in rows],
        "postcheck": [1 if nonempty(r["shortlist"]) else 0 for r in rows],
    }


def metrics(preds: list, labels: list) -> dict:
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
    return {
        "tp": tp, "fp": fp, "fn": fn, "tn": tn, "n": tp + fp + fn + tn,
        "acc": (tp + tn) / total, "prec": prec, "rec": rec,
        "f1": 2 * prec * rec / max(1e-9, prec + rec),
        "f2": 5 * prec * rec / max(1e-9, 4 * prec + rec),
    }


def pct(x: float) -> str:
    return f"{x * 100:.1f}%"


def load_run(path: Path) -> list:
    csv_path = path / "v9_shortlist.csv"
    if not csv_path.exists():
        raise SystemExit(f"missing {csv_path}")
    rows = list(csv.DictReader(open(csv_path, encoding="utf-8-sig")))
    for r in rows:
        if r["degradation_type"] not in TYPES:
            raise SystemExit(f"unexpected type {r['degradation_type']!r} in {csv_path}")
    return rows


def evaluate(rows: list) -> dict:
    """Return {stage: {type: metrics, '__all__': metrics}}."""
    labels = [1 if r["label"] == "positive" else 0 for r in rows]
    preds = stage_predictions(rows)
    out = {}
    for stage, _ in STAGES:
        by_type = {}
        for t in TYPES:
            idx = [i for i, r in enumerate(rows) if r["degradation_type"] == t]
            by_type[t] = metrics([preds[stage][i] for i in idx],
                                 [labels[i] for i in idx])
        out[stage] = by_type
        out[stage]["__all__"] = metrics(preds[stage], labels)
    return out


def metric_row(cells: list, m: dict) -> str:
    return ("| " + " | ".join(cells) + f" | {m['tp']} | {m['fp']} | {m['fn']} | "
            f"{m['tn']} | {pct(m['acc'])} | {pct(m['prec'])} | {pct(m['rec'])} | "
            f"{pct(m['f1'])} | {pct(m['f2'])} |")


def overall_table(lines: list, evals: dict, labels: dict, runs: list) -> None:
    lines += [
        "## 1. 总体三阶段指标",
        "",
        "| 配置 | 阶段 | TP | FP | FN | TN | Accuracy | Precision | Recall | F1 | F2 |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for key in runs:
        for stage, stage_label in STAGES:
            m = evals[key][stage]["__all__"]
            lines.append(
                f"| {labels[key]} | {stage_label} | {m['tp']} | {m['fp']} | {m['fn']} | "
                f"{m['tn']} | {pct(m['acc'])} | {pct(m['prec'])} | {pct(m['rec'])} | "
                f"{pct(m['f1'])} | {pct(m['f2'])} |"
            )
    lines.append("")


def config_tables(lines: list, evals: dict, labels: dict, runs: list) -> None:
    lines += ["## 2. 按配置：Post-check 分类型指标", ""]
    for key in runs:
        ev = evals[key]
        lines += [
            f"### {labels[key]}",
            "",
            f"- 模型：{RUN_NOTES[key]}",
            "",
            "| 类型 | 正/负 | TP | FP | FN | TN | Accuracy | Precision | Recall | F1 | F2 |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
        for t in TYPES:
            m = ev["postcheck"][t]
            cells = [t, f"{m['tp'] + m['fn']}/{m['tn'] + m['fp']}"]
            lines.append(metric_row(cells, m))
        m = ev["postcheck"]["__all__"]
        lines.append(metric_row(["**合计**", "24/24"], m))
        lines.append("")


def stage_tables(lines: list, evals: dict, labels: dict, runs: list) -> None:
    lines += ["## 3. 按阶段：分类型 × 三配置", ""]
    for stage, stage_label in STAGES:
        lines += [
            f"### {stage_label}",
            "",
            "| 类型 | 配置 | TP | FP | FN | TN | Accuracy | Precision | Recall | F1 | F2 |",
            "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
        for key in runs:
            for t in TYPES:
                m = evals[key][stage][t]
                lines.append(metric_row([t, labels[key]], m))
            m = evals[key][stage]["__all__"]
            lines.append(metric_row(["**合计**", labels[key]], m))
        lines.append("")


def findings(lines: list, evals: dict, labels: dict, runs: list) -> None:
    lines += ["## 4. 要点", ""]
    for key in runs:
        post = {t: evals[key]["postcheck"][t] for t in TYPES}
        ranked = sorted(TYPES, key=lambda t: (post[t]["f1"], post[t]["acc"]), reverse=True)
        ranking = " > ".join(t + "（" + pct(post[t]["f1"]) + "）" for t in ranked)
        overall = evals[key]["postcheck"]["__all__"]
        lines.append(
            f"- **{labels[key]}**：Post-check Acc {pct(overall['acc'])} / "
            f"P {pct(overall['prec'])} / R {pct(overall['rec'])} / F1 {pct(overall['f1'])}；"
            f"分类型 F1 排序 {ranking}。"
        )
    lines += [
        "- **模型阶梯**：full flash → 摘要 flash + 后段 max → full max，"
        "Post-check F1 依次为 45.5% → 62.1% → 57.1%。"
        "提升主要来自把维护/定位/融合/post-check 换成 max（Recall 41.7% → 75.0% → 66.7%）；"
        "但把摘要也换成 max 反而回退到 57.1%，说明摘要用 flash、决策用 max 的组合最好。",
        "- **分类型共同规律**：`api` 对后段模型最敏感，F1 22.2% → 66.7% → 44.4%；"
        "`mix` 在 full flash 下最好（85.7%），换 max 后反而降到 66.7%；"
        "`state` 在 full flash 下 Precision 100% 但只召回 1/4，"
        "在摘要 flash + 后段 max 下召回升到 2/4、Precision 降到 40%。",
        "- **阶段规律**：三种配置下维护判断与 fusion 的逐类型结果相同（gate 一开 fusion 就非空），"
        "真正的变化发生在 post-check；它主要收 Precision/负例准确率，代价是 Recall。",
        "- **样本量提醒**：每类正 4 / 负 4，一格约 12.5pp；以上只适合做归因，不宜当作稳定结论。",
        "",
    ]


def appendix(lines: list, rows: list, label: str) -> None:
    lines += [
        f"## 附录 A　逐样本预测（{label}）",
        "",
        "| 样本 | 项目 | 类型 | 标签 | 可见性 | gate | fusion | post-check | Post-check 判断 |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in sorted(rows, key=lambda x: x["case_id"]):
        y = 1 if r["label"] == "positive" else 0
        g = truthy(r["needs_update"])
        f = nonempty(r["fusion"])
        p = nonempty(r["shortlist"])
        ok = (p == bool(y))
        lines.append(
            f"| {r['case_id']} | {r['project']} | {r['degradation_type']} | "
            f"{'正' if y else '负'} | {r['visibility']} | {g} | {f} | {p} | "
            f"{'✓' if ok else '✗'} |"
        )
    lines.append("")


def write_csv(path: Path, evals: dict, runs: list) -> None:
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["run", "stage", "type", "n_pos", "n_neg", "tp", "fp", "fn", "tn",
                    "accuracy", "precision", "recall", "f1", "f2"])
        for key in runs:
            for stage, _ in STAGES:
                for t in TYPES + ["__all__"]:
                    m = evals[key][stage][t]
                    w.writerow([
                        key, stage, "ALL" if t == "__all__" else t,
                        m["tp"] + m["fn"], m["tn"] + m["fp"],
                        m["tp"], m["fp"], m["fn"], m["tn"],
                        f"{m['acc']:.4f}", f"{m['prec']:.4f}", f"{m['rec']:.4f}",
                        f"{m['f1']:.4f}", f"{m['f2']:.4f}",
                    ])


def main() -> None:
    ap = argparse.ArgumentParser(description="Per-type metrics for Dataset-v9 runs")
    ap.add_argument("--out", default=str(ROOT / "dataset_results" / "by_type"))
    ap.add_argument("--primary", default="flash_all")
    ap.add_argument("--run", action="append", default=[],
                    metavar="KEY=PATH", help="override/add a run")
    ap.add_argument("--label", action="append", default=[],
                    metavar="KEY=LABEL", help="override/add a run label")
    args = ap.parse_args()

    runs_map = dict(DEFAULT_RUNS)
    labels = dict(DEFAULT_LABELS)
    for spec in args.run:
        key, _, path = spec.partition("=")
        runs_map[key] = Path(path).resolve() if path else ROOT / path
    for spec in args.label:
        key, _, label = spec.partition("=")
        labels[key] = label
    runs = [k for k in runs_map if k != "max_all"] + (["max_all"] if "max_all" in runs_map else [])
    if args.primary not in runs:
        raise SystemExit(f"primary {args.primary!r} not in {runs}")

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    rows_by_run = {k: load_run(runs_map[k]) for k in runs}
    evals = {k: evaluate(rows_by_run[k]) for k in runs}

    lines = [
        "# Dataset-v9 × C/C++ MAST：分模型配置、分退化类型的指标",
        "",
        "- 数据集：Harness Degradation Dataset v9，48 条 = 6 类 × 8 条（每类正 4 / 负 4）。",
        "- 系统：本仓库（`_official_clone`）中适配 C/C++ fuzz harness 的 MAST；"
        "三路 = 语义 RAG / 词法 BM25 / 静态调用图，LLM 融合 + post-check。",
        "- 三个配置同代码、同映射（新映射），只差模型：",
    ]
    for key in runs:
        lines.append(f"  - `{key}`：{labels[key]} —— {RUN_NOTES[key]}。")
    lines += [
        "- 公共设置：embedding `text-embedding-v3`，temperature=0，"
        "caps 为 max-tests 8、max-rows 6。",
        "- 预测单元：每条样本的 harness；非空 shortlist = 判为需要维护。",
        "",
        "> 口径同论文 §4.4：Accuracy=(TP+TN)/N，Precision=TP/(TP+FP)，"
        "Recall=TP/(TP+FN)，F1=2PR/(P+R)，F2=5PR/(4P+R)。"
        "每类 N=8，正例召回分母为 4，负例准确率分母为 4，数值波动大。",
        "",
    ]

    overall_table(lines, evals, labels, runs)
    config_tables(lines, evals, labels, runs)
    stage_tables(lines, evals, labels, runs)
    findings(lines, evals, labels, runs)
    appendix(lines, rows_by_run[args.primary], labels[args.primary])

    lines += [
        "## 复现",
        "",
        "```bash",
        "python eval_by_type.py --primary flash_all --out dataset_results/by_type",
        "python md_to_pdf.py dataset_results/by_type/MAST_Dataset-v9_分类型指标.md \\",
        "    dataset_results/by_type/MAST_Dataset-v9_分类型指标.pdf",
        "```",
        "",
        "数据来源：各运行的 `dataset_results/<run>/v9_shortlist.csv`。"
        "`v9` 与 `v9_newmap` 的 `summary_cache.json` 逐字节相同（都是 flash 摘要），"
        "`v9_strong` 复用该 flash 摘要、后续用 max；`v9_max_all` 的摘要与它们完全不同（max 摘要）。",
        "",
    ]

    md_path = out_dir / "MAST_Dataset-v9_分类型指标.md"
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    csv_path = out_dir / "by_type_metrics.csv"
    write_csv(csv_path, evals, runs)

    print(f"Wrote {md_path}")
    print(f"Wrote {csv_path}")
    for key in runs:
        m = evals[key]["postcheck"]["__all__"]
        print(f"[{key}] postcheck: TP={m['tp']} FP={m['fp']} FN={m['fn']} "
              f"TN={m['tn']} Acc={pct(m['acc'])} P={pct(m['prec'])} "
              f"R={pct(m['rec'])} F1={pct(m['f1'])} F2={pct(m['f2'])}")


if __name__ == "__main__":
    main()
