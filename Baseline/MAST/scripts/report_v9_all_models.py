"""Quadrant + per-degradation-type metrics for every Dataset-v9 run.

Writes:
  dataset_results/MAST_v9_quadrant_type_all_models.md
  dataset_results/quadrant_metrics_all_models.csv
  dataset_results/positive_cells_all_models.csv
  dataset_results/type_metrics_all_models.csv
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from eval_by_type import (  # noqa: E402
    STAGES,
    TYPES,
    evaluate as eval_by_type,
    load_run,
)
from eval_by_quadrant import (  # noqa: E402
    DEFAULT_DATASET,
    POS_CELLS,
    QUADRANTS,
    evaluate as eval_by_quadrant,
    load_case_labels,
)

OUT = ROOT / "dataset_results"
RUNS = [
    (
        "flash_all",
        "qwen3-coder-flash（全量，v9_newmap）",
        OUT / "v9_newmap",
        "qwen3-coder-flash",
        "qwen3-coder-flash",
        "API（DashScope）",
    ),
    (
        "max_all",
        "qwen-max（全量，v9_max_all）",
        OUT / "v9_max_all",
        "qwen-max",
        "qwen-max",
        "API（DashScope）",
    ),
    (
        "gpt_all",
        "GPT-6.2-Sol（Codex agent，v9_gpt6sol_20261130）",
        OUT / "v9_gpt6sol_20261130",
        "GPT-6.2-Sol",
        "GPT-6.2-Sol",
        "Codex CLI exec（agent mode）",
    ),
    (
        "hybrid",
        "flash 摘要 + qwen-max 后段（v9_strong）",
        OUT / "v9_strong",
        "qwen3-coder-flash",
        "qwen-max",
        "API（DashScope）",
    ),
    (
        "deepseek_flash",
        "DeepSeek-flash（API，v9_deepseek_flash_20261201）",
        OUT / "v9_deepseek_flash_20261201",
        "deepseek-flash",
        "deepseek-flash",
        "OpenAI-compatible API（DeepSeek）",
    ),
]


def fmt(x) -> str:
    return "—" if x is None else f"{x * 100:.1f}%"


def csv_val(x) -> str:
    return "" if x is None else f"{x:.4f}"


def build() -> None:
    rows_by_run = {key: load_run(path) for key, _, path, _, _, _ in RUNS}
    type_evals = {key: eval_by_type(rows) for key, rows in rows_by_run.items()}
    case_labels = load_case_labels(Path(DEFAULT_DATASET))
    quad_evals = {
        key: eval_by_quadrant(rows, case_labels)
        for key, rows in rows_by_run.items()
    }

    OUT.mkdir(parents=True, exist_ok=True)

    # ---- CSVs -----------------------------------------------------------
    with open(OUT / "type_metrics_all_models.csv", "w", newline="",
              encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["run", "run_label", "stage", "type", "n_pos", "n_neg",
                    "tp", "fp", "fn", "tn", "accuracy", "precision", "recall",
                    "f1", "f2"])
        for key, label, *_ in RUNS:
            for stage, _ in STAGES:
                for t in TYPES + ["__all__"]:
                    m = type_evals[key][stage][t]
                    w.writerow([
                        key, label, stage, "ALL" if t == "__all__" else t,
                        m["tp"] + m["fn"], m["tn"] + m["fp"],
                        m["tp"], m["fp"], m["fn"], m["tn"],
                        csv_val(m["acc"]), csv_val(m["prec"]),
                        csv_val(m["rec"]), csv_val(m["f1"]), csv_val(m["f2"]),
                    ])

    with open(OUT / "quadrant_metrics_all_models.csv", "w", newline="",
              encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["run", "run_label", "stage", "quadrant", "n", "hits",
                    "tp", "fp", "fn", "tn", "accuracy", "precision", "recall",
                    "f1", "f2", "positive_recall", "negative_accuracy"])
        for key, label, *_ in RUNS:
            for stage, _ in STAGES:
                for qkey, _, _, _ in QUADRANTS:
                    m = quad_evals[key][stage]["quadrants"][qkey]
                    w.writerow([
                        key, label, stage, qkey, m["n"], m["hits"],
                        m["tp"], m["fp"], m["fn"], m["tn"],
                        csv_val(m["accuracy"]), csv_val(m["precision"]),
                        csv_val(m["recall"]), csv_val(m["f1"]), csv_val(m["f2"]),
                        csv_val(m["pos_rec"]), csv_val(m["neg_acc"]),
                    ])

    with open(OUT / "positive_cells_all_models.csv", "w", newline="",
              encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["run", "run_label", "stage", "cell", "n", "hits",
                    "tp", "fp", "fn", "tn", "accuracy", "precision", "recall",
                    "f1", "f2"])
        for key, label, *_ in RUNS:
            for stage, _ in STAGES:
                for ckey, _, _, _ in POS_CELLS:
                    m = quad_evals[key][stage]["cells"][ckey]
                    w.writerow([
                        key, label, stage, ckey, m["n"], m["hits"],
                        m["tp"], m["fp"], m["fn"], m["tn"],
                        csv_val(m["accuracy"]), csv_val(m["precision"]),
                        csv_val(m["recall"]), csv_val(m["f1"]), csv_val(m["f2"]),
                    ])

    # ---- Markdown -------------------------------------------------------
    lines = [
        "# Dataset-v9 × C/C++ MAST：全模型四象限 + 分类型指标",
        "",
        "## 0. 运行与摘要来源",
        "",
        "| run | 配置 | 摘要模型 | 决策模型 | 调用方式 |",
        "|---|---|---|---|---|",
    ]
    for key, label, _, summ, agent, mode in RUNS:
        lines.append(f"| `{key}` | {label} | {summ} | {agent} | {mode} |")
    lines += [
        "",
        "- GPT 运行的 83 条摘要全部由 `gpt-6-sol` 生成（82 次 summary 调用，模型字段全为 gpt-6-sol）；"
        "最终修复版因缓存复用，重新摘要次数为 0。因此 `gpt_all` 是 **GPT 摘要 + GPT agents**，"
        "不是旧 Qwen 摘要。",
        "- `hybrid`（v9_strong）使用 flash 摘要 + qwen-max 决策，仅作参考，不是纯模型对比。",
        "- 公共设置：embedding `text-embedding-v3`；caps `max-tests 8 / max-rows 6`；"
        "预测单元为每条样本的 harness，非空 shortlist = 判为需要维护。",
        "",
        "> 四象限是 label × visibility；正象限是纯正例（Precision 结构性为 1），"
        "负象限是纯负例（Recall/F1 结构性无定义）。跨象限比较请看正象限 Recall 与负象限 Accuracy；"
        "F1/F2 只在正负混合的子集（分类型、总体）里比较。每象限 n=12，每类型 n=8，"
        "每正例小格 n=6，数值波动大。",
        "",
        "## 1. 总体三阶段指标",
        "",
        "| run | 阶段 | TP | FP | FN | TN | Accuracy | Precision | Recall | F1 | F2 |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for key, label, *_ in RUNS:
        for stage, stage_label in STAGES:
            m = type_evals[key][stage]["__all__"]
            lines.append(
                f"| `{key}` | {stage_label} | {m['tp']} | {m['fp']} | {m['fn']} | "
                f"{m['tn']} | {fmt(m['acc'])} | {fmt(m['prec'])} | {fmt(m['rec'])} | "
                f"{fmt(m['f1'])} | {fmt(m['f2'])} |"
            )
    lines.append("")

    for stage, stage_label in STAGES:
        lines += [
            f"## 2.{STAGES.index((stage, stage_label)) + 1} 四象限：{stage_label}",
            "",
            "| run | 象限 | n | TP | FP | FN | TN | Acc | P | R | F1 | F2 | 正例召回 | 负例准确率 |",
            "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
        for key, label, *_ in RUNS:
            for qkey, qlabel, _, _ in QUADRANTS:
                m = quad_evals[key][stage]["quadrants"][qkey]
                lines.append(
                    f"| `{key}` | {qlabel} | {m['n']} | {m['tp']} | {m['fp']} | "
                    f"{m['fn']} | {m['tn']} | {fmt(m['accuracy'])} | "
                    f"{fmt(m['precision'])} | {fmt(m['recall'])} | {fmt(m['f1'])} | "
                    f"{fmt(m['f2'])} | {fmt(m['pos_rec'])} | {fmt(m['neg_acc'])} |"
                )
        lines.append("")

    lines += [
        "## 3. 正例内部四格（Post-check）：可见性 × 引入方式",
        "",
        "| run | 格子 | n | TP | FP | FN | TN | Acc | P | R | F1 | F2 |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for key, label, *_ in RUNS:
        for ckey, clabel, _, _ in POS_CELLS:
            m = quad_evals[key]["postcheck"]["cells"][ckey]
            lines.append(
                f"| `{key}` | {clabel} | {m['n']} | {m['tp']} | {m['fp']} | "
                f"{m['fn']} | {m['tn']} | {fmt(m['accuracy'])} | "
                f"{fmt(m['precision'])} | {fmt(m['recall'])} | {fmt(m['f1'])} | "
                f"{fmt(m['f2'])} |"
            )
    lines.append("")

    for stage, stage_label in STAGES:
        lines += [
            f"## 4.{STAGES.index((stage, stage_label)) + 1} 分退化类型：{stage_label}",
            "",
            "| run | 类型 | 正/负 | TP | FP | FN | TN | Accuracy | Precision | Recall | F1 | F2 |",
            "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
        for key, label, *_ in RUNS:
            for t in TYPES:
                m = type_evals[key][stage][t]
                n_pos = m["tp"] + m["fn"]
                n_neg = m["tn"] + m["fp"]
                lines.append(
                    f"| `{key}` | {t} | {n_pos}/{n_neg} | {m['tp']} | {m['fp']} | "
                    f"{m['fn']} | {m['tn']} | {fmt(m['acc'])} | {fmt(m['prec'])} | "
                    f"{fmt(m['rec'])} | {fmt(m['f1'])} | {fmt(m['f2'])} |"
                )
            m = type_evals[key][stage]["__all__"]
            lines.append(
                f"| `{key}` | **ALL** | 24/24 | {m['tp']} | {m['fp']} | {m['fn']} | "
                f"{m['tn']} | {fmt(m['acc'])} | {fmt(m['prec'])} | {fmt(m['rec'])} | "
                f"{fmt(m['f1'])} | {fmt(m['f2'])} |"
            )
        lines.append("")

    gpt_post = type_evals["gpt_all"]["postcheck"]
    ranked = sorted(TYPES, key=lambda t: gpt_post[t]["f1"], reverse=True)
    gq = quad_evals["gpt_all"]["postcheck"]["quadrants"]
    mq = type_evals["max_all"]["postcheck"]["__all__"]
    gq_all = type_evals["gpt_all"]["postcheck"]["__all__"]
    lines += [
        "## 5. 要点（自动生成）",
        "",
        f"- **GPT-6.2-Sol 总体**：Post-check F1 {fmt(gq_all['f1'])}"
        f"（P {fmt(gq_all['prec'])} / R {fmt(gq_all['rec'])}，TP {gq_all['tp']} / FN {gq_all['fn']}）；"
        f"qwen-max 全量 Post-check F1 {fmt(mq['f1'])}（P {fmt(mq['prec'])} / R {fmt(mq['rec'])}）。",
        f"- **GPT 四象限（Post-check）**：正-显式 {fmt(gq['pos_explicit']['pos_rec'])}，"
        f"正-隐式 {fmt(gq['pos_silent']['pos_rec'])}；"
        f"负-显式 {fmt(gq['neg_explicit']['neg_acc'])}，"
        f"负-隐式 {fmt(gq['neg_silent']['neg_acc'])}。",
        f"- **GPT 分类型 Post-check F1 排序**："
        + " > ".join(f"{t}（{fmt(gpt_post[t]['f1'])}）" for t in ranked) + "。",
        "- GPT 的瓶颈在 post-check：维护/融合阶段召回很高，但 post-check 把大部分正例滤掉，"
        "只剩 `api`/少数类型还能保留少量命中；负例全部被正确排除，因此 Precision=100%。",
        "- 每类 n=8（正 4 / 负 4）、每象限 n=12、每正例小格 n=6，一格约 8–17 个百分点；"
        "这些拆分只适合归因，不宜当作稳定结论。",
        "",
        "## 6. 数据文件",
        "",
        "- `dataset_results/quadrant_metrics_all_models.csv`",
        "- `dataset_results/positive_cells_all_models.csv`",
        "- `dataset_results/type_metrics_all_models.csv`",
        "",
    ]
    (OUT / "MAST_v9_quadrant_type_all_models.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )
    print("Wrote", OUT / "MAST_v9_quadrant_type_all_models.md")
    for name in (
        "quadrant_metrics_all_models.csv",
        "positive_cells_all_models.csv",
        "type_metrics_all_models.csv",
    ):
        print("Wrote", OUT / name)


if __name__ == "__main__":
    build()
