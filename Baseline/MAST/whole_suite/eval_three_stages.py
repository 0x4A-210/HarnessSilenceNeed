"""Evaluate the Dataset-v9 run at the three checkpoints used in the MAST paper.

Stages
  1. Maintenance prediction      -> binary gate (needs_update)
  2. Fusion (Without Post-Check) -> non-empty fused harness-function list
  3. Full MAST (after Post-Check)-> non-empty post-checked list

Metrics (paper Section 4.4):
  Accuracy = (TP+TN)/(TP+FP+TN+FN)
  Precision = TP/(TP+FP)
  Recall = TP/(TP+FN)
  F1 = 2PR/(P+R)
  F2 = 5PR/(4P+R)

Unit: one harness per sample.  In the paper the unit is one test method inside
a commit; Dataset-v9 labels the harness (positive = degraded), so each sample
is the harness-level analogue of one test.  A stage predicts a sample positive
iff its output list is non-empty (it claims some harness function must change).

Usage: python eval_three_stages.py
"""
from __future__ import annotations

import argparse
import csv
import os
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CSV_PATH = ROOT / "dataset_results" / "v9" / "v9_shortlist.csv"
OUT_MD = ROOT / "dataset_results" / "v9" / "MAST_Dataset-v9_三阶段指标.md"
OUT_CSV = ROOT / "dataset_results" / "v9" / "three_stage_metrics.csv"


def truthy(value) -> bool:
    return str(value).strip().lower() == "true"


def nonempty(value) -> bool:
    return bool(str(value).strip())


def target_pred(row: dict, target_key: str, list_key: str) -> bool:
    """Harness-level stage verdict.

    New runs carry a ``*_target`` boolean: did the pipeline flag a function in
    the sample's own harness file?  Older CSVs (one-harness corpus) have no such
    column, so we fall back to "the predicted list is non-empty".
    """
    if target_key in row and str(row.get(target_key, "")).strip() != "":
        return truthy(row.get(target_key))
    return nonempty(row.get(list_key, ""))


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
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "acc": (tp + tn) / total,
        "prec": prec, "rec": rec,
        "f1": 2 * prec * rec / max(1e-9, prec + rec),
        "f2": 5 * prec * rec / max(1e-9, 4 * prec + rec),
    }


def pct(x: float) -> str:
    return f"{x * 100:.1f}%"


def main() -> None:
    global CSV_PATH, OUT_MD, OUT_CSV
    ap = argparse.ArgumentParser(description="Three-stage metrics for a Dataset-v9 run")
    ap.add_argument("--out", default=str(ROOT / "dataset_results" / "v9"))
    ap.add_argument("--note", default="")
    args = ap.parse_args()
    out_dir = Path(args.out)
    CSV_PATH = out_dir / "v9_shortlist.csv"
    OUT_MD = out_dir / "MAST_Dataset-v9_三阶段指标.md"
    OUT_CSV = out_dir / "three_stage_metrics.csv"
    rows = list(csv.DictReader(open(CSV_PATH, encoding="utf-8-sig")))
    labels = [1 if r["label"] == "positive" else 0 for r in rows]

    stages = [
        ("维护决策后（Maintenance Prediction）",
         [1 if target_pred(r, "maintenance_target", "needs_update") else 0 for r in rows]),
        ("融合后（Fusion / Without Post-Check）",
         [1 if target_pred(r, "fusion_target", "fusion") else 0 for r in rows]),
        ("Post-check 后（Full MAST）",
         [1 if target_pred(r, "shortlist_target", "shortlist") else 0 for r in rows]),
    ]

    overall = {name: metrics(preds, labels) for name, preds in stages}

    # Per-project breakdown: positive recall and negative accuracy per stage.
    by_project = defaultdict(lambda: {"pos": 0, "neg": 0,
                                      "pos_pred": [0, 0, 0], "neg_pred": [0, 0, 0]})
    for row_idx, (r, y) in enumerate(zip(rows, labels)):
        proj = by_project[r["project"]]
        if y == 1:
            proj["pos"] += 1
        else:
            proj["neg"] += 1
        for idx, (_, preds) in enumerate(stages):
            pred = preds[row_idx]
            if y == 1 and pred:
                proj["pos_pred"][idx] += 1
            if y == 0 and pred:
                proj["neg_pred"][idx] += 1

    # ---- write the document -------------------------------------------------
    lines = [
        "# Dataset-v9 × C/C++ MAST：三阶段结果指标",
        "",
        f"- 数据集：Harness Degradation Dataset v9（{len(rows)} 条：正 24 / 负 24）",
        "- 系统：本仓库修复后的 C/C++ 版 MAST（三路 = 语义 RAG / 词法 BM25 / 静态调用图，"
        "LLM 融合 + post-check）",
        f"- LLM：`{os.getenv('MAST_LLM_MODEL', 'qwen3-coder-flash')}`（temperature=0）；Embedding：`text-embedding-v3`",
        "- 预测单元：每条样本的 harness（fuzz harness 文件/入口）。"
        "论文中的单元是“一个 commit 内的测试方法”；Dataset-v9 的标签是 harness 级"
        "（正 = harness 退化需更新），因此每条样本是“一个 harness ≈ 一个测试”的对应。",
        *([f"- 运行说明：{args.note}"] if args.note else []),
        "",
        "## 指标口径（论文 §4.4）",
        "",
        "- TP：预测需要维护、且实际需要维护",
        "- TN：预测不需要维护、且实际不需要维护",
        "- FP：预测需要维护、但实际不需要维护",
        "- FN：预测不需要维护、但实际需要维护",
        "",
        "$$Accuracy=\\frac{TP+TN}{TP+FP+TN+FN},\\quad "
        "Precision=\\frac{TP}{TP+FP},\\quad Recall=\\frac{TP}{TP+FN}$$",
        "",
        "$$F1=2\\cdot\\frac{P\\cdot R}{P+R},\\qquad "
        "F2=5\\cdot\\frac{P\\cdot R}{4P+R}$$",
        "",
        "阶段判定：维护阶段用 `needs_update`；融合阶段用融合后的 harness 函数列表是否非空；"
        "post-check 阶段用最终列表是否非空（非空 = 该样本被判为 harness 退化/需更新）。",
        "",
        "> 说明：由于 Dataset-v9 每条样本只有一个 harness，正例样本内部的 precision 在样本级"
        "结构性为 1.0（正例子集里没有 FP/TN），因此下表的 Precision/F1/F2 为 48 条样本的"
        "整体口径；另给正例召回率（RQ1 视角）与负例准确率（RQ2 视角）。论文的 3 次重复"
        "实验均值±标准差此处未做（本次为单次运行）。",
        "",
        "## 表 1　维护决策后（Maintenance Prediction）",
        "",
        "| TP | FP | FN | TN | Accuracy | Precision | Recall | F1 | F2 |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]

    def table_row(m):
        return (f"| {m['tp']} | {m['fp']} | {m['fn']} | {m['tn']} | "
                f"{pct(m['acc'])} | {pct(m['prec'])} | {pct(m['rec'])} | "
                f"{pct(m['f1'])} | {pct(m['f2'])} |")

    m0 = overall[stages[0][0]]
    lines.append(table_row(m0))
    lines += [
        "",
        "## 表 2　融合后（Fusion / Without Post-Check）",
        "",
        "| TP | FP | FN | TN | Accuracy | Precision | Recall | F1 | F2 |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        table_row(overall[stages[1][0]]),
        "",
        "## 表 3　Post-check 后（Full MAST，三路 + 融合 + 后检）",
        "",
        "| TP | FP | FN | TN | Accuracy | Precision | Recall | F1 | F2 |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        table_row(overall[stages[2][0]]),
        "",
        "### 正例 / 负例拆分",
        "",
        "| 阶段 | 正例命中（TP/正例数，即 Recall） | 负例正确否定（TN/负例数，即 Accuracy） |",
        "|---|---:|---:|",
    ]
    for name, _ in stages:
        m = overall[name]
        pos_total = max(1, m["tp"] + m["fn"])
        neg_total = max(1, m["fp"] + m["tn"])
        lines.append(
            f"| {name} | {m['tp']}/{m['tp'] + m['fn']} = {pct(m['rec'])} | "
            f"{m['tn']}/{m['tn'] + m['fp']} = {pct(m['tn'] / neg_total)} |"
        )

    lines += [
        "",
        "## 三阶段对比结论",
        "",
        f"- **维护门 → 融合**：FP 从 {m0['fp']} 降到 {overall[stages[1][0]]['fp']}，"
        f"Recall 保持 {pct(overall[stages[1][0]]['rec'])}，F1 由 {pct(m0['f1'])} 变为 "
        f"{pct(overall[stages[1][0]]['f1'])}。融合把“门控认为要改”落到具体 harness 函数，"
        "清单更收敛。",
        f"- **融合 → Post-check**：FP 进一步从 {overall[stages[1][0]]['fp']} 降到 "
        f"{overall[stages[2][0]]['fp']}，负例准确率从 "
        f"{pct(overall[stages[1][0]]['tn'] / max(1, overall[stages[1][0]]['tn'] + overall[stages[1][0]]['fp']))} "
        f"升到 {pct(overall[stages[2][0]]['tn'] / max(1, overall[stages[2][0]]['tn'] + overall[stages[2][0]]['fp']))}，"
        f"Precision 由 {pct(overall[stages[1][0]]['prec'])} 升到 {pct(overall[stages[2][0]]['prec'])}；"
        f"代价是 Recall 由 {pct(overall[stages[1][0]]['rec'])} 降到 {pct(overall[stages[2][0]]['rec'])}"
        "（后检误杀了一部分正例）。",
        "- 该趋势与论文结论一致：**融合更“全”（高召回、较多 FP），post-check 负责“收”"
        "（提精度/准确率、降召回）**。论文 Java 结果（Table 4，LLM Fusion）："
        "Without Post-Check P=0.355/R=0.778/Acc=0.854/F1=0.487/F2=0.628；"
        "Full MAST P=0.621/R=0.613/Acc=0.932/F1=0.617/F2=0.615。"
        "两者数据集、语言和单元不同，数值不可直接比较，但阶段间的升降方向一致。",
        "",
        "## 附：分项目结果（正例召回 / 负例准确率）",
        "",
        "| 项目 | 正例数 | 维护后召回 | 融合后召回 | Post-check 后召回 | 负例数 | 维护后准确率 | 融合后准确率 | Post-check 后准确率 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for proj in sorted(by_project):
        d = by_project[proj]
        pos_cells = " | ".join(
            (pct(d["pos_pred"][i] / d["pos"]) if d["pos"] else "—") for i in range(3)
        )
        neg_cells = " | ".join(
            (pct((d["neg"] - d["neg_pred"][i]) / d["neg"]) if d["neg"] else "—")
            for i in range(3)
        )
        lines.append(f"| {proj} | {d['pos']} | {pos_cells} | {d['neg']} | {neg_cells} |")

    lines += [
        "",
        "## 复现",
        "",
        "```bash",
        "python run_dataset_v9.py --out dataset_results/v9      # 48 条样本",
        "python eval_three_stages.py                            # 生成本文档",
        "```",
        "",
        "运行环境：`01_MAST复现/code/repro/.venv`（Python 3.10，tree-sitter / LangGraph / FAISS 等）。"
        "`MAST_LANG=c` 由 `run_dataset_v9.py` 自动设置；LLM/embedding 通过 "
        "`MAST_LLM_MODE=openai` + DashScope 兼容端点接入，也可用 `mock`/`hashing` 离线跑通。",
    ]

    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")

    with open(OUT_CSV, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["stage", "tp", "fp", "fn", "tn", "accuracy", "precision",
                    "recall", "f1", "f2", "positive_recall", "negative_accuracy"])
        for name, _ in stages:
            m = overall[name]
            w.writerow([name, m["tp"], m["fp"], m["fn"], m["tn"],
                        f"{m['acc']:.4f}", f"{m['prec']:.4f}", f"{m['rec']:.4f}",
                        f"{m['f1']:.4f}", f"{m['f2']:.4f}",
                        f"{m['rec']:.4f}",
                        f"{m['tn'] / max(1, m['tn'] + m['fp']):.4f}"])

    print(f"Wrote {OUT_MD}")
    print(f"Wrote {OUT_CSV}")
    for name, _ in stages:
        m = overall[name]
        print(f"{name}: TP={m['tp']} FP={m['fp']} FN={m['fn']} TN={m['tn']} "
              f"Acc={pct(m['acc'])} P={pct(m['prec'])} R={pct(m['rec'])} "
              f"F1={pct(m['f1'])} F2={pct(m['f2'])}")


if __name__ == "__main__":
    main()
