"""Run frozen REACCEPT experiences on the prepared C/C++ Harness cases."""

import argparse
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
from run_identification import PendingPredictionError, get_prediction_from_llm, load_experiences_from_csv

SELECTED = HERE / "selected_inputs"
RESULTS = HERE / "runs"
PREDICTIONS = RESULTS / "predictions.jsonl"
PENDING = RESULTS / "pending.jsonl"
MODEL = "deepseek/deepseek-v4.1-flash"


def read_jsonl(path):
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def append_jsonl(path, item):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as file:
        file.write(json.dumps(item, ensure_ascii=False) + "\n")


def run(limit, experience_dir=None, result_dir=RESULTS):
    out = experience_dir or HERE / "experiences/cpp"
    manifest_path = out / "manifest.json"
    if manifest_path.exists():
        frozen = json.loads(manifest_path.read_text(encoding="utf-8"))
        for name, expected in frozen["sha256"].items():
            actual = hashlib.sha256((out / name).read_bytes()).hexdigest()
            if actual != expected:
                raise RuntimeError(f"Frozen experience file changed: {name}")
    predictions_path = result_dir / "predictions.jsonl"
    pending_path = result_dir / "pending.jsonl"
    positive = load_experiences_from_csv(out / "final_positive_experiences.csv")
    negative = load_experiences_from_csv(out / "final_negative_experiences.csv")
    done = {item["case_id"] for item in read_jsonl(predictions_path)}
    paths = sorted(SELECTED.glob("V3-*.json"))
    if limit is not None:
        paths = paths[:limit]
    print(f"Starting {len(paths)} cases; {len(done)} already saved", flush=True)
    for index, path in enumerate(paths, 1):
        case = json.loads(path.read_text(encoding="utf-8"))
        case_id = case["case_id"]
        if case_id in done:
            continue
        print(f"[{index}/{len(paths)}] {case_id} prompt_est={case['audit']['total_prompt_tokens_est']}", flush=True)
        strategy = "full experiences and selected code"
        try:
            try:
                pred, answer = get_prediction_from_llm(case["old_product"], case["new_product"],
                                                       case["old_test"], positive, negative, MODEL)
            except PendingPredictionError as first:
                print(f"  Incomplete: {first}; trying concise answer", flush=True)
                strategy += "; concise retry"
                pred, answer = get_prediction_from_llm(case["old_product"], case["new_product"],
                                                       case["old_test"], positive, negative, MODEL,
                                                       concise_retry=True)
        except PendingPredictionError as error:
            append_jsonl(pending_path, {"case_id": case_id, "reason": str(error)})
            print(f"  Pending: {error}", flush=True)
            continue
        append_jsonl(predictions_path, {"case_id": case_id, "project": case["project"],
                                   "prediction": bool(pred), "response": answer,
                                   "strategy": strategy, "model": MODEL,
                                   "estimated_prompt_tokens": case["audit"]["total_prompt_tokens_est"]})
        print(f"  Saved: {'yes' if pred else 'no'}", flush=True)
    metrics(result_dir)


def metrics(result_dir=RESULTS):
    by_id = {item["case_id"]: item for item in read_jsonl(result_dir / "predictions.jsonl")}
    labels = {k:v=="positive" for k,v in json.loads((HERE/"labels.json").read_text()).items()}
    joined = [(by_id[key]["prediction"], truth) for key, truth in labels.items() if key in by_id]
    tp = sum(pred and truth for pred, truth in joined)
    fp = sum(pred and not truth for pred, truth in joined)
    tn = sum(not pred and not truth for pred, truth in joined)
    fn = sum(not pred and truth for pred, truth in joined)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    report = {"total": len(labels), "evaluated": len(joined),
              "unresolved": sorted(set(labels) - set(by_id)),
              "tp": tp, "fp": fp, "tn": tn, "fn": fn,
              "precision": precision, "recall": recall, "f1": f1,
              "accuracy": (tp + tn) / len(joined) if joined else 0.0}
    final_line = {}
    for key, item in by_id.items():
        tail = item["response"].strip().splitlines()[-1].strip().lower().strip("* ")
        match = re.fullmatch(r"(?:final answer\s*:\s*)?(yes|no)", tail)
        if match:
            final_line[key] = match.group(1) == "yes"
    disagreements = [key for key, pred in final_line.items() if pred != by_id[key]["prediction"]]
    alternate = {key: final_line.get(key, item["prediction"]) for key, item in by_id.items()}
    alt_joined = [(alternate[key], truth) for key, truth in labels.items() if key in alternate]
    alt_tp = sum(pred and truth for pred, truth in alt_joined)
    alt_fp = sum(pred and not truth for pred, truth in alt_joined)
    alt_tn = sum(not pred and not truth for pred, truth in alt_joined)
    alt_fn = sum(not pred and truth for pred, truth in alt_joined)
    alt_precision = alt_tp / (alt_tp + alt_fp) if alt_tp + alt_fp else 0.0
    alt_recall = alt_tp / (alt_tp + alt_fn) if alt_tp + alt_fn else 0.0
    report["parser_audit"] = {
        "strict_final_line_parseable": len(final_line),
        "disagreements": disagreements,
        "alternate_final_line_or_original": {
            "tp": alt_tp, "fp": alt_fp, "tn": alt_tn, "fn": alt_fn,
            "precision": alt_precision, "recall": alt_recall,
            "f1": 2 * alt_precision * alt_recall / (alt_precision + alt_recall)
                  if alt_precision + alt_recall else 0.0,
            "accuracy": (alt_tp + alt_tn) / len(alt_joined) if alt_joined else 0.0,
        },
    }
    result_dir.mkdir(parents=True, exist_ok=True)
    (result_dir / "metrics.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    with (result_dir / "case_results.csv").open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow(("case_id", "label", "author_parser_prediction", "correct",
                         "final_line_prediction", "parser_disagreement", "strategy"))
        for key in sorted(labels):
            item = by_id.get(key)
            writer.writerow((key, "positive" if labels[key] else "negative",
                             "" if item is None else "positive" if item["prediction"] else "negative",
                             "" if item is None else item["prediction"] == labels[key],
                             "" if key not in final_line else "positive" if final_line[key] else "negative",
                             "" if item is None else key in disagreements,
                             "" if item is None else item["strategy"]))
    print(f"Metrics: {len(joined)}/{len(labels)} F1={f1:.4f}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int)
    parser.add_argument("--experience-dir", type=Path)
    parser.add_argument("--result-dir", type=Path, default=RESULTS)
    args = parser.parse_args()
    run(args.limit, args.experience_dir, args.result_dir)
