"""Compare the gated run with the 'no maintenance gate' ablation on Dataset-v9.

Reads:
  dataset_results/v9/v9_shortlist.csv          (with maintenance gate)
  dataset_results/v9_nogate/v9_shortlist.csv   (MAST_SKIP_MAINTENANCE=1)

Writes a Markdown comparison and a CSV.  Metrics follow the paper (§4.4):
Accuracy, Precision, Recall, F1, F2.
"""
from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
GATED = ROOT / "dataset_results" / "v9" / "v9_shortlist.csv"
NOGATE = ROOT / "dataset_results" / "v9_nogate" / "v9_shortlist.csv"
OUT_MD = ROOT / "dataset_results" / "v9_nogate" / "nogate_vs_gate.md"
OUT_CSV = ROOT / "dataset_results" / "v9_nogate" / "nogate_vs_gate.csv"


def load(path: Path) -> list:
    return list(csv.DictReader(open(path, encoding="utf-8-sig")))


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
    return {
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "acc": (tp + tn) / total, "prec": prec, "rec": rec,
        "f1": 2 * prec * rec / max(1e-9, prec + rec),
        "f2": 5 * prec * rec / max(1e-9, 4 * prec + rec),
    }


def pct(x: float) -> str:
    return f"{x * 100:.1f}%"


def truthy(v) -> bool:
    return str(v).strip().lower() == "true"


def nonempty(v) -> bool:
    return bool(str(v).strip())


def stage_metrics(rows: list) -> dict:
    labels = [1 if r["label"] == "positive" else 0 for r in rows]
    return {
        "maintenance": metrics(
            [1 if truthy(r["needs_update"]) else 0 for r in rows], labels),
        "fusion": metrics([1 if nonempty(r["fusion"]) else 0 for r in rows], labels),
        "postcheck": metrics([1 if nonempty(r["shortlist"]) else 0 for r in rows], labels),
    }


def full_row(stage: str, setting: str, m: dict) -> str:
    return (f"| {stage} | {setting} | {m['tp']} | {m['fp']} | {m['fn']} | {m['tn']} | "
            f"{pct(m['acc'])} | {pct(m['prec'])} | {pct(m['rec'])} | {pct(m['f1'])} | "
            f"{pct(m['f2'])} |")


def main() -> None:
    gated, nogate = load(GATED), load(NOGATE)
    gm, nm = stage_metrics(gated), stage_metrics(nogate)
    gmap = {r["case_id"]: r for r in gated}
    nmap = {r["case_id"]: r for r in nogate}

    # The 11 positives the gate rejected, and the 9 negatives it correctly closed.
    gate_fn = [r for r in gated if r["label"] == "positive" and not truthy(r["needs_update"])]
    gate_tn = [r for r in gated if r["label"] == "negative" and not truthy(r["needs_update"])]
    recovered_fusion = sum(1 for r in gate_fn if nonempty(nmap[r["case_id"]]["fusion"]))
    recovered_post = sum(1 for r in gate_fn if nonempty(nmap[r["case_id"]]["shortlist"]))
    new_fp_fusion = sum(1 for r in gate_tn if nonempty(nmap[r["case_id"]]["fusion"]))
    new_fp_post = sum(1 for r in gate_tn if nonempty(nmap[r["case_id"]]["shortlist"]))

    lines = [
        "# Dataset-v9：有维护门 vs 去掉维护门（全量消融）",
        "",
        f"- 样本：{len(gated)}（正 24 / 负 24）",
        "- 有维护门：`run_dataset_v9.py` 原版（gate 判 False 直接 END）",
        "- 去掉维护门：`MAST_SKIP_MAINTENANCE=1`，48 条全部进入三路+融合+post-check，"
        "RAG 查询用 hunk 原文代替维护摘要",
        "",
        "## 指标对比（论文 §4.4 口径）",
        "",
        "| 阶段 | 设置 | TP | FP | FN | TN | Accuracy | Precision | Recall | F1 | F2 |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        full_row("维护", "有门", gm["maintenance"]),
        full_row("维护", "无门", nm["maintenance"]),
        full_row("融合", "有门", gm["fusion"]),
        full_row("融合", "无门", nm["fusion"]),
        full_row("Post-check", "有门", gm["postcheck"]),
        full_row("Post-check", "无门", nm["postcheck"]),
        "",
        "> 无门时所有能抽到 changed function 的样本都强制进入定位；唯一例外是预处理"
        "抽不到函数的 V3-02（rows=0），所以维护行是 TP=23/FP=24/FN=1/TN=0，而不是理想的 24/24/0/0。",
        "> 融合行与维护行相同：只要进入定位，融合都会产出非空列表。",
        "",
        "## 去掉门之后：救回 vs 新增误报",
        "",
        f"- 原来被 gate 拒掉的 **{len(gate_fn)} 个正例**：融合非空 **{recovered_fusion}/{len(gate_fn)}**，"
        f"Post-check 非空 **{recovered_post}/{len(gate_fn)}**。",
        f"- 原来被 gate 正确关闭的 **{len(gate_tn)} 个负例**：融合非空 **{new_fp_fusion}/{len(gate_tn)}**"
        f"（新增 FP），Post-check 非空 **{new_fp_post}/{len(gate_tn)}**（最终新增 FP）。",
        "",
        "### 被 gate 拒掉的正例，去掉门后的结果",
        "",
        "| 样本 | 项目 | 可见性 | 类型 | 融合非空 | Post-check 非空 |",
        "|---|---|---|---|---|---|",
    ]
    for r in gate_fn:
        n = nmap[r["case_id"]]
        lines.append(
            f"| {r['case_id']} | {r['project']} | {r['visibility']} | "
            f"{r['degradation_type']} | {'是' if nonempty(n['fusion']) else '否'} | "
            f"{'是' if nonempty(n['shortlist']) else '否'} |"
        )
    lines += [
        "",
        "### 原来正确关闭的负例，去掉门后的结果",
        "",
        "| 样本 | 项目 | 可见性 | 类型 | 融合非空 | Post-check 非空 |",
        "|---|---|---|---|---|---|",
    ]
    for r in gate_tn:
        n = nmap[r["case_id"]]
        lines.append(
            f"| {r['case_id']} | {r['project']} | {r['visibility']} | "
            f"{r['degradation_type']} | {'是' if nonempty(n['fusion']) else '否'} | "
            f"{'是' if nonempty(n['shortlist']) else '否'} |"
        )
    trans = {}
    for cid in gmap:
        y = gmap[cid]["label"]
        a, b = nonempty(gmap[cid]["shortlist"]), nonempty(nmap[cid]["shortlist"])
        trans[(y, a, b)] = trans.get((y, a, b), 0) + 1
    dtp = nm["postcheck"]["tp"] - gm["postcheck"]["tp"]
    dfp = nm["postcheck"]["fp"] - gm["postcheck"]["fp"]

    lines += [
        "",
        "## Post-check 逐样本转移（有门 → 无门）",
        "",
        "| 标签 | 转移 | 数量 |",
        "|---|---|---:|",
        f"| 正 | TP → TP | {trans.get(('positive', True, True), 0)} |",
        f"| 正 | FN → TP（救回） | {trans.get(('positive', False, True), 0)} |",
        f"| 正 | FN → FN（仍漏） | {trans.get(('positive', False, False), 0)} |",
        f"| 正 | TP → FN（流失） | {trans.get(('positive', True, False), 0)} |",
        f"| 负 | FP → FP（仍误报） | {trans.get(('negative', True, True), 0)} |",
        f"| 负 | TN → FP（新增 FP） | {trans.get(('negative', False, True), 0)} |",
        f"| 负 | FP → TN（消除 FP） | {trans.get(('negative', True, False), 0)} |",
        f"| 负 | TN → TN | {trans.get(('negative', False, False), 0)} |",
        "",
        "> 注意：无门模式同时把 RAG 查询从“维护摘要”换成了 hunk 原文，所以少数样本"
        "（如 V3-43 被救回、V3-33 的 FP 被消除）的变化来自 RAG 查询差异，而不只是门控。",
        "",
        "## 结论",
        "",
        f"- **融合**：Recall {pct(gm['fusion']['rec'])} → **{pct(nm['fusion']['rec'])}**，"
        f"Precision {pct(gm['fusion']['prec'])} → {pct(nm['fusion']['prec'])}，"
        f"F1 {pct(gm['fusion']['f1'])} → **{pct(nm['fusion']['f1'])}**。"
        "去掉门后融合召回接近饱和，但负例也几乎全被融合列出，precision 基本不动。",
        f"- **Post-check**：Recall {pct(gm['postcheck']['rec'])} → **{pct(nm['postcheck']['rec'])}**，"
        f"Precision {pct(gm['postcheck']['prec'])} → {pct(nm['postcheck']['prec'])}，"
        f"F1 {pct(gm['postcheck']['f1'])} → **{pct(nm['postcheck']['f1'])}**，"
        f"F2 {pct(gm['postcheck']['f2'])} → **{pct(nm['postcheck']['f2'])}**，"
        f"Accuracy {pct(gm['postcheck']['acc'])} → {pct(nm['postcheck']['acc'])}。",
        f"- 净变化：TP **{dtp:+d}**，FP **{dfp:+d}**；被 gate 拒掉的 {len(gate_fn)} 个正例里"
        f"后检救回 {recovered_post} 个，代价是负例侧净增 {dfp} 个 FP。",
        "- 解读：维护门本质是一个**精度过滤器**。删掉它把工作点从“保守”推向“高召回”："
        "F2 明显上升、F1 持平、但 Accuracy/Precision 明显下降。"
        "要同时拿到召回和精度，应该改门控本身（软门控/证据门控），而不是简单删掉。",
        "",
        "## 复现",
        "",
        "```bash",
        "cd _official_clone",
        "PY=../01_MAST复现/code/repro/.venv/Scripts/python.exe",
        "mkdir -p dataset_results/v9_nogate",
        "cp dataset_results/v9/summary_cache.json dataset_results/v9_nogate/",
        "MAST_SKIP_MAINTENANCE=1 PYTHONUTF8=1 \"$PY\" run_dataset_v9.py \\",
        "    --out dataset_results/v9_nogate --max-tests 8 --max-rows 6",
        "PYTHONUTF8=1 \"$PY\" eval_nogate.py",
        "```",
    ]

    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")

    with open(OUT_CSV, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["setting", "stage", "tp", "fp", "fn", "tn", "accuracy",
                    "precision", "recall", "f1", "f2"])
        for setting, mm in (("gated", gm), ("nogate", nm)):
            for stage, m in mm.items():
                w.writerow([setting, stage, m["tp"], m["fp"], m["fn"], m["tn"],
                            f"{m['acc']:.4f}", f"{m['prec']:.4f}", f"{m['rec']:.4f}",
                            f"{m['f1']:.4f}", f"{m['f2']:.4f}"])

    print(f"Wrote {OUT_MD}")
    print(f"Wrote {OUT_CSV}")
    for setting, mm in (("GATED", gm), ("NOGATE", nm)):
        for stage, m in mm.items():
            print(f"{setting:6} {stage:12} TP={m['tp']} FP={m['fp']} FN={m['fn']} "
                  f"TN={m['tn']} Acc={pct(m['acc'])} P={pct(m['prec'])} "
                  f"R={pct(m['rec'])} F1={pct(m['f1'])} F2={pct(m['f2'])}")
    print(f"\nrecovered (gate-FN positives): fusion={recovered_fusion}/{len(gate_fn)} "
          f"postcheck={recovered_post}/{len(gate_fn)}")
    print(f"new FP (gate-TN negatives): fusion={new_fp_fusion}/{len(gate_tn)} "
          f"postcheck={new_fp_post}/{len(gate_tn)}")


if __name__ == "__main__":
    main()
