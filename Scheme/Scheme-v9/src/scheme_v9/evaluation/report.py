"""Current-only scores, maintenance matrix and every sample's comparison."""
import os

from ..runner import verify_frozen
from ..util import digest, inside, read_json, write_json
from .dimensions import CELLS, TYPES
from .metrics import maintenance_matrix, maintenance_metrics


def percent(value):
    return "N/A" if value is None else f"{value:.2%}"


def cell_name(row):
    return next(title for title, truth, visibility in CELLS
                if row["truth"] == truth and row["need_visibility"] == visibility)


def render_report(rows, metrics, matrix, run, destination):
    manifest = read_json(run / "run_manifest.json")
    archived = manifest.get("kind") == "packaged_current_run"
    lines = ["# Scheme-v9 维护判断评测结果", "",
        ("本报告由随包保存的本轮冻结预测重新计算；本次整理没有重新调用模型。"
         if archived else "本报告由本目录新运行并冻结的预测计算。"),
        f"共 {len(rows)} 条样本。模型、推理配置、证据和原始响应均保存在本目录。",
        "类型和显/隐分组来自数据集真值，不代表检测器额外预测了这些类型。", "",
        "## 总体指标", "",
        "ACC 是准确率；P 是精确率。维护模块只有 needs_update 记为告警，unknown 记为未告警，"
        "因此阴性上的 unknown 可计入告警口径 TN，但不代表已经证明 satisfied_in_scope。", "",
        "| 判断 | ACC | P | 召回率 | 误报率 | 漏报率 | F1 | TP/FP/TN/FN |",
        "|---|---:|---:|---:|---:|---:|---:|---|"]
    m = metrics["maintenance"]
    lines.append("| 维护判断 | " + " | ".join(percent(m[x]) for x in
        ("accuracy", "precision", "recall", "false_positive_rate", "false_negative_rate", "f1"))
        + f" | {m['tp']}/{m['fp']}/{m['tn']}/{m['fn']} |")
    resolution = metrics["maintenance_resolution"]
    lines += ["", "## 未决与确认阴性", "", "| 真值 | needs_update | satisfied_in_scope | unknown |",
              "|---|---:|---:|---:|"]
    for truth, title in (("positive", "阳性"), ("negative", "阴性")):
        c = resolution["counts"][truth]
        lines.append(f"| {title} | {c['needs_update']} | {c['satisfied_in_scope']} | {c['unknown']} |")
    lines += ["", f"维护严格已证实判断准确率（unknown 均记错）：{percent(resolution['strict_decision_accuracy'])}。",
              f"已决比例为 {percent(resolution['decided_rate'])}，已决准确率为 {percent(resolution['decided_accuracy'])}。", "",
              "## 维护判断分组", "", "阳性格显示检出数/总数，阴性格显示未告警数/总数（含 unknown）。", "",
              "| 类型 | " + " | ".join(c[0] for c in CELLS) + " |", "|---|" + "---:|" * len(CELLS)]
    for kind in (*TYPES, "合计"):
        cells = []
        for name, truth, _ in CELLS:
            c = matrix[kind][name]
            count = c["detected"] if truth == "positive" else c["no_alarm"]
            cells.append(f"{count}/{c['total']}")
        lines.append("| " + kind + " | " + " | ".join(cells) + " |")
    lines += ["", "## 维护判断逐条对照", "", "| 样本 | 项目 | 类型 | 分组 | 真值 | 输出 | 对照 |",
              "|---|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: r["original_id"]):
        positive = r["truth"] == "positive"
        truth = "阳性" if positive else "阴性"
        output = r["maintenance_verdict"]
        outcome = ("TP" if positive else "FP") if r["maintenance_alarm"] else ("FN" if positive else "TN（未告警）")
        relative = os.path.relpath(run / r["selected_path"] / "report.md", destination.parent)
        lines.append(f"| [{r['original_id']}]({relative}) | {r['project']} | {r['degradation_type']} | "
                     f"{cell_name(r)} | {truth} | {output} | {outcome} |")
    lines.append("")
    lines += ["## 结果边界", "", "这些结果来自同一开发数据集，不能作为独立测试集的泛化结论。"
              "代码使用语法解析和符号搜索补读证据，不包含完整控制流图、符号执行或编译级数据流证明。", ""]
    return "\n".join(lines)


def evaluate_run(workspace, run, report_path):
    verify_frozen(run)
    predictions = read_json(run / "predictions.json")
    dataset_manifest = workspace / "dataset_manifest.json"
    if dataset_manifest.exists():
        for name, checksum in read_json(dataset_manifest)["private_files"].items():
            if digest(inside(workspace, name).read_bytes()) != checksum:
                raise ValueError("Label metadata checksum mismatch: " + name)
    truth_list = read_json(workspace / "private/ground_truth.json")
    truth = {r["sample_id"]: r for r in truth_list}
    if len(truth) != len(truth_list) or len({p["sample_id"] for p in predictions}) != len(predictions):
        raise ValueError("Duplicate sample IDs")
    expected_inputs = read_json(run / "run_manifest.json")["inputs"]
    if set(expected_inputs) != {p["sample_id"] for p in predictions}:
        raise ValueError("Predictions do not cover the frozen input set exactly")
    selections = read_json(run / "selection.json")
    rows = []
    for p in predictions:
        sample = p["sample_id"]
        metadata = workspace / "inputs" / sample / "manifest.json"
        if digest(metadata.read_bytes()) != expected_inputs[sample]:
            raise ValueError("Input identity mismatch: " + sample)
        selected = selections[sample]["selected_path"]
        if read_json(inside(run, selected) / "prediction.json") != p:
            raise ValueError("Selected prediction differs from aggregate: " + sample)
        t = truth[sample]
        label = t["label_data"]
        rows.append({"sample_id": sample, "original_id": t["original_id"], "project": t["project"],
            "truth": label["label"], "degradation_type": label["degradation_type"],
            "need_visibility": label["need_visibility"],
            "maintenance_verdict": p["maintenance_verdict"], "maintenance_alarm": p["maintenance_alarm"],
            "selected_path": selected})
    metrics = maintenance_metrics(rows)
    matrix = maintenance_matrix(rows)
    for name, value in (("rows", rows), ("metrics", metrics), ("matrix", matrix)):
        write_json(run / "evaluation" / (name + ".json"), value)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(render_report(rows, metrics, matrix, run, report_path), encoding="utf-8")
    return {"samples": len(rows), "metrics": metrics, "report": str(report_path)}
