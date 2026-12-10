import openpyxl
import json
from typing import Set, List
import openpyxl
import ast
from typing import Set, Tuple, Optional
import sys
import os
import re

def extract_json_from_text(text: str) -> dict:
    """Extract JSON object from text that may have prefix."""
    start = text.find('{')
    end = text.rfind('}')
    if start == -1 or end == -1:
        return {}
    json_str = text[start:end+1]
    try:
        return json.loads(json_str)
    except json.JSONDecodeError:
        return {}

def extract_predicted_test_names(
    excel_path: str,
    sheet_name: str = None,
    column_g: str = "G",
    column_h: str = "H",
    column_i: str = "I",
    column_j: str = "J",
    column_l: str = "L",
    column_m: str = "M",
    column_n: str = "N",
    column_o: str = "O",
    column_p: str = "P",
    column_q: str = "Q",
    column_a: str = "A",
    start_row: int = 2
) -> Tuple[Set[str], Set[str], Set[str]]:
    """Extract predicted test names from columns with flexible parsing."""
    workbook = openpyxl.load_workbook(excel_path)
    sheet = workbook[sheet_name] if sheet_name else workbook.active

    tests_g: Set[str] = set()
    tests_h: Set[str] = set()
    tests_i: Set[str] = set()
    tests_j: Set[str] = set()
    tests_l: Set[str] = set()
    tests_m: Set[str] = set()
    tests_n: Set[str] = set()
    tests_o: Set[str] = set()
    tests_p: Set[str] = set()
    data_q: Optional[int] = None
    max_row = sheet.max_row

    for row_idx in range(start_row, max_row + 1):
        # Skip if column A contains '#'
        cell_a = sheet[f"{column_a}{row_idx}"]
        if cell_a.value and isinstance(cell_a.value, str) and '#' in cell_a.value:
            continue
        # --- Column G ---
        cell_g = sheet[f"{column_g}{row_idx}"]
        data_g = cell_g.value
        if data_g:
            try:
                parsed = extract_json_from_text(str(data_g))
                for test in parsed.get("relevant_tests", []):
                    if test_name_raw := test.get("test_name"):
                            test_name = re.sub(r"\s*\(\s*\)\s*$", "", test_name_raw)
                            tests_g.add(test_name)
            except Exception:
                pass
        # --- Column H ---
        cell_h = sheet[f"{column_h}{row_idx}"]
        data_h = cell_h.value
        if data_h:
            try:
                parsed = ast.literal_eval(str(data_h))
                if isinstance(parsed, list):
                    for item in parsed:
                        if isinstance(item, str):
                            # Handle "Class.Method"
                            tests_h.add(item.split(".")[-1])
            except Exception:
                pass

        # --- Column I ---
        cell_i = sheet[f"{column_i}{row_idx}"]
        data_i = cell_i.value
        if data_i:
            try:
                parsed = ast.literal_eval(str(data_i))
                if isinstance(parsed, list):
                    for item in parsed:
                        if isinstance(item, str):
                            tests_i.add(item)
            except Exception:
                pass

        # --- Column J ---
        cell_j = sheet[f"{column_j}{row_idx}"]
        data_j = cell_j.value
        if data_j:
            try:
                parsed = ast.literal_eval(str(data_j))
                if isinstance(parsed, list):
                    for item in parsed:
                        if isinstance(item, str):
                            tests_j.add(item)
            except Exception:
                pass
        # --- Column L ---
        cell_l = sheet[f"{column_l}{row_idx}"]
        data_l = cell_l.value
        if data_l:
            try:
                parsed = ast.literal_eval(str(data_l))
                if isinstance(parsed, list):
                    for item in parsed:
                        if isinstance(item, str):
                            tests_l.add(item)
            except Exception:
                pass
        # --- Column M ---
        cell_m = sheet[f"{column_m}{row_idx}"]
        data_m = cell_m.value
        if data_m:
            try:
                parsed = ast.literal_eval(str(data_m))
                if isinstance(parsed, dict):
                    for key in parsed.keys():
                        if isinstance(key, str):
                            tests_m.add(key)
            except Exception:
                pass
        # --- Column N ---
        cell_n = sheet[f"{column_n}{row_idx}"]
        data_n = cell_n.value
        if data_n:
            try:
                parsed = ast.literal_eval(str(data_n))
                if isinstance(parsed, list):
                    for item in parsed:
                        if isinstance(item, str):
                            tests_n.add(item)
            except Exception:
                pass
        # --- Column O ---
        cell_o = sheet[f"{column_o}{row_idx}"]
        data_o = cell_o.value
        if data_o:
            try:
                parsed = ast.literal_eval(str(data_o))
                if isinstance(parsed, list):
                    for item in parsed:
                        if isinstance(item, str):
                            tests_o.add(item)
            except Exception:
                pass
        # --- Column P ---
        cell_p = sheet[f"{column_p}{row_idx}"]
        data_p = cell_p.value
        if data_p:
            try:
                parsed = ast.literal_eval(str(data_p))
                if isinstance(parsed, list):
                    for item in parsed:
                        if isinstance(item, str):
                            tests_p.add(item)
            except Exception:
                pass
        # --- Column Q ---
        cell_q = sheet[f"{column_q}{row_idx}"]
        value = cell_q.value
        if value is not None:
            data_q = value

    return tests_g,tests_h, tests_i, tests_j, tests_l, tests_m, tests_n, tests_o, tests_p, data_q



def load_ground_truth_tests(ground_truth_text: str) -> Set[str]:
    """Load ground truth test names from multiline string (ignore lines starting with * or empty)."""
    ground_truth = set()
    for line in ground_truth_text.strip().splitlines():
        line = line.strip()
        ground_truth.add(line)
    return ground_truth

def calculate_metrics(predicted: Set[str], ground_truth: Set[str], amount_of_test_cases: int) -> dict:
    """Calculate precision, recall, and components."""
    tp = predicted & ground_truth  # True Positives
    fp = predicted - ground_truth  # False Positives
    fn = ground_truth - predicted  # False Negatives
    tn = (
    amount_of_test_cases
    - len(tp if tp is not None else [])
    - len(fp if fp is not None else [])
    - len(fn if fn is not None else [])
         )



    precision = len(tp) / len(predicted) if len(predicted) > 0 else 0.0
    recall = len(tp) / len(ground_truth) if len(ground_truth) > 0 else 0.0
    accuracy = (len(tp)+tn)/amount_of_test_cases

    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "amount_of_test_cases" : amount_of_test_cases,
        "precision": precision,
        "recall": recall,
        "accuracy": accuracy,
        "f1": 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0
    }
def metric_report(metrics,predicted_tests, ground_truth_tests,save_path):
        # Step 5: Save to file
        
    with open(save_path, "w") as f:
        f.write("LLM Test Prediction Evaluation Report\n")
        f.write("="*40 + "\n\n")
        f.write(f"Precision: {metrics['precision']:.4f}\n")
        f.write(f"Recall:    {metrics['recall']:.4f}\n")
        f.write(f"F1-Score:  {metrics['f1']:.4f}\n\n")
        f.write(f"True Positives ({len(metrics['tp'])}):\n")
        for test in sorted(metrics['tp']):
            f.write(f"  • {test}\n")
        f.write(f"\nFalse Positives ({len(metrics['fp'])}):\n")
        for test in sorted(metrics['fp']):
            f.write(f"  • {test}\n")
        f.write(f"\nFalse Negatives ({len(metrics['fn'])}):\n")
        for test in sorted(metrics['fn']):
            f.write(f"  • {test}\n")

    print(f"\n💾 Saved detailed report.")
from openpyxl import Workbook

def create_metrics_workbook(commit_id: str):
    wb = Workbook()
    ws = wb.active
    ws.title = "metrics"

    ws.append([
        "method",
        "precision",
        "recall",
        "accuracy",
        "f1",
        "tp",
        "fp",
        "fn",
        "tn",
        "total",
        "predicted_cnt",
        "ground_truth_cnt"
    ])

    return wb, ws

def append_method_metrics(
    ws,
    method_name: str,
    metrics: dict,
    predicted_tests: set,
    ground_truth_tests: set
):
    ws.append([
        method_name,
        metrics["precision"],
        metrics["recall"],
        metrics["accuracy"],
        metrics["f1"],
        len(metrics["tp"]),
        len(metrics["fp"]),
        len(metrics["fn"]),
        metrics["tn"],
        metrics["amount_of_test_cases"],
        len(predicted_tests),
        len(ground_truth_tests),
    ])

if __name__ == "__main__":
    # Read command-line arguments or environment variables
    if len(sys.argv) != 3:
        print("Usage: python3 metrics_calculation.py <excel_path> <ground_truth_file>")
        sys.exit(1)

    EXCEL_PATH = sys.argv[1]
    GROUND_TRUTH_FILE = sys.argv[2]
    # Extract commit ID from Excel filename
    excel_basename = os.path.basename(EXCEL_PATH)        # e.g., b3f19d728cd5f5bad2f2e82fd60a8e5c6fa42687.xlsx
    commit_id = os.path.splitext(excel_basename)[0]      # the excel has to be named as <commit_id>.xlsx for this to work

    # Load ground truth tests from file
    with open(GROUND_TRUTH_FILE, "r", encoding="utf-8") as f:
        GROUND_TRUTH_TEXT = f.read()  # keep as a single string

    # Step 1: Extract predicted tests
    predicted_tests_RAG,predicted_tests_callgraph,predicted_tests_BM25,predicted_tests_fusion,predicted_tests_common,predicted_tests_weighted,predicted_tests_postcheck,postcheck_predicted_tests_common,postcheck_predicted_tests_weighted, amount_of_test_cases = extract_predicted_test_names(EXCEL_PATH)
    #print("excel test case output:", amount_of_test_cases)
    """
    print(f"✅ Extracted {len(predicted_tests_RAG)} RAG test names")
    print(f"✅ Extracted {len(predicted_tests_callgraph)} callgraph test names")
    print(f"✅ Extracted {len(predicted_tests_BM25)} BM25 test names")
    print(f"✅ Extracted {len(predicted_tests_fusion)} fusion test names")
    print(f"✅ Extracted {len(predicted_tests_common)} common test names")
    print(f"✅ Extracted {len(predicted_tests_weighted)} weighted test names")
    print(f"✅ Extracted {len(predicted_tests_postcheck)} postchecked test names")
    print(f"✅ Extracted {len(postcheck_predicted_tests_common)} postchecked test names")
    print(f"✅ Extracted {len(postcheck_predicted_tests_weighted)} postchecked test names")
    """
    # Step 2: Load ground truth (ignore lines starting with *)
    ground_truth_tests = load_ground_truth_tests(GROUND_TRUTH_TEXT)
    #print(f"✅ Loaded {len(ground_truth_tests)} ground truth test names")

    # Ensure result directory exists
    BASE_RESULT_DIR = "result_collection"
    COMMIT_RESULT_DIR = os.path.join(BASE_RESULT_DIR, commit_id)

    os.makedirs(COMMIT_RESULT_DIR, exist_ok=True)

    
    METRICS_EXCEL = os.path.join(
        COMMIT_RESULT_DIR,
        f"metrics_{commit_id}.xlsx"
    )

    wb, ws = create_metrics_workbook(commit_id)


    # Step 3: Calculate metrics
    metrics_RAG = calculate_metrics(predicted_tests_RAG, ground_truth_tests, amount_of_test_cases)
    metric_report(
        metrics_RAG,
        predicted_tests_RAG,
        ground_truth_tests,
        os.path.join(COMMIT_RESULT_DIR, f"report_RAG_{commit_id}.txt")
    )

    metrics_callgraph = calculate_metrics(predicted_tests_callgraph, ground_truth_tests, amount_of_test_cases)
    metric_report(
        metrics_callgraph,
        predicted_tests_callgraph,
        ground_truth_tests,
        os.path.join(COMMIT_RESULT_DIR, f"report_callgraph_{commit_id}.txt")
    )

    metrics_BM25 = calculate_metrics(predicted_tests_BM25, ground_truth_tests, amount_of_test_cases)
    metric_report(
        metrics_BM25,
        predicted_tests_BM25,
        ground_truth_tests,
        os.path.join(COMMIT_RESULT_DIR, f"report_BM25_{commit_id}.txt")
    )

    metrics_fusion = calculate_metrics(predicted_tests_fusion, ground_truth_tests, amount_of_test_cases)
    metric_report(
        metrics_fusion,
        predicted_tests_fusion,
        ground_truth_tests,
        os.path.join(COMMIT_RESULT_DIR, f"report_llmfusion_{commit_id}.txt")
    )

    metrics_common = calculate_metrics(predicted_tests_common, ground_truth_tests, amount_of_test_cases)
    metric_report(
        metrics_common,
        predicted_tests_common,
        ground_truth_tests,
        os.path.join(COMMIT_RESULT_DIR, f"report_common_{commit_id}.txt")
    )

    metrics_weighted = calculate_metrics(predicted_tests_weighted, ground_truth_tests, amount_of_test_cases)
    metric_report(
        metrics_weighted,
        predicted_tests_weighted,
        ground_truth_tests,
        os.path.join(COMMIT_RESULT_DIR, f"report_weighted_{commit_id}.txt")
    )

    metrics_postcheck = calculate_metrics(predicted_tests_postcheck, ground_truth_tests, amount_of_test_cases)
    metric_report(
        metrics_postcheck,
        predicted_tests_postcheck,
        ground_truth_tests,
        os.path.join(COMMIT_RESULT_DIR, f"report_llmfusion_postcheck_{commit_id}.txt")
    )

    metrics_postcheck_common = calculate_metrics(postcheck_predicted_tests_common, ground_truth_tests, amount_of_test_cases)
    metric_report(
        metrics_postcheck_common,
        postcheck_predicted_tests_common,
        ground_truth_tests,
        os.path.join(COMMIT_RESULT_DIR, f"report_common_postcheck_{commit_id}.txt")
    )

    metrics_postcheck_weighted = calculate_metrics(postcheck_predicted_tests_weighted, ground_truth_tests, amount_of_test_cases)
    metric_report(
        metrics_postcheck_weighted,
        postcheck_predicted_tests_weighted,
        ground_truth_tests,
        os.path.join(COMMIT_RESULT_DIR, f"report_weighted_postcheck_{commit_id}.txt")
    )



    append_method_metrics(ws, "RAG", metrics_RAG, predicted_tests_RAG, ground_truth_tests)
    append_method_metrics(ws, "callgraph", metrics_callgraph, predicted_tests_callgraph, ground_truth_tests)
    append_method_metrics(ws, "BM25", metrics_BM25, predicted_tests_BM25, ground_truth_tests)
    append_method_metrics(ws, "fusion", metrics_fusion, predicted_tests_fusion, ground_truth_tests)
    append_method_metrics(ws, "common", metrics_common, predicted_tests_common, ground_truth_tests)
    append_method_metrics(ws, "weighted", metrics_weighted, predicted_tests_weighted, ground_truth_tests)
    append_method_metrics(ws, "postcheck", metrics_postcheck, predicted_tests_postcheck, ground_truth_tests)
    append_method_metrics(ws, "postcheck_common", metrics_postcheck_common, postcheck_predicted_tests_common, ground_truth_tests)
    append_method_metrics(ws, "postcheck_weighted", metrics_postcheck_weighted, postcheck_predicted_tests_weighted, ground_truth_tests)

    wb.save(METRICS_EXCEL)
    print(f"📊 Saved metrics Excel: {METRICS_EXCEL}")
