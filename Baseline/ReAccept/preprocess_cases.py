"""Prepare C/C++ fuzz-harness cases for REACCEPT Identification.

Read-only with respect to the source dataset. Labels and verification material
are intentionally not loaded into model inputs.
"""

import hashlib
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
CASES = ROOT / "Dataset/Dataset-v9/cases"
OUTPUT = Path(__file__).resolve().parent / "preprocessed"
HUNK_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+\d+(?:,\d+)? @@")
CODE_EXTENSIONS = {".c", ".cc", ".cpp", ".cxx", ".h", ".hh", ".hpp", ".hxx",
                   ".s", ".S", ".asm", ".re", ".l", ".y", ".am", ".cmake"}
BUILD_NAMES = {"Makefile", "CMakeLists.txt", "configure", "meson.build"}
EXCLUDED_PARTS = {"test", "tests", "testdata", "fuzz", "fuzzing", "bench", "benchmark",
                  "examples", "example", "docs", "doc"}


def is_production_path(path: str) -> bool:
    parts = Path(path).parts
    if any(part.lower() in EXCLUDED_PARTS for part in parts[:-1]):
        return False
    name = Path(path).name
    return Path(path).suffix in CODE_EXTENSIONS or name in BUILD_NAMES


def parse_diff(text: str):
    current_path = None
    current_hunk = None
    for line in text.splitlines():
        if line.startswith("diff --git a/"):
            current_path = line.split(" b/", 1)[-1] if " b/" in line else None
            current_hunk = None
        elif current_path is not None and HUNK_RE.match(line):
            current_hunk = {"path": current_path, "header": line, "old": [], "new": []}
            yield current_hunk
        elif current_hunk is not None and line and line[0] in " +-":
            if line[0] in " -":
                current_hunk["old"].append(line[1:])
            if line[0] in " +":
                current_hunk["new"].append(line[1:])


def harness_files(case_dir: Path, listed_paths: list[str]) -> list[Path]:
    base = case_dir / "input/harness"
    found = []
    for listed in listed_paths:
        direct = base / listed
        if direct.is_file():
            found.append(direct)
            continue
        matches = [p for p in base.rglob(Path(listed).name) if p.is_file()]
        if len(matches) != 1:
            raise ValueError(f"Cannot uniquely resolve harness {listed}: {matches}")
        found.append(matches[0])
    return found


def prepare(case_path: Path) -> dict:
    case = json.loads(case_path.read_text(encoding="utf-8"))
    case_dir = case_path.parent
    diff_path = case_dir / "input/change.diff"
    diff = diff_path.read_text(encoding="utf-8", errors="replace")
    hunks = list(parse_diff(diff))
    production = [h for h in hunks if is_production_path(h["path"])]
    old = []
    new = []
    for h in production:
        header = f"// File: {h['path']} | {h['header']}"
        old.append(header + "\n" + "\n".join(h["old"]))
        new.append(header + "\n" + "\n".join(h["new"]))
    harness = []
    selected_harness = harness_files(case_dir, case["harness_files"])
    for path in selected_harness:
        harness.append(f"// Fuzz harness: {path.relative_to(case_dir / 'input/harness')}\n"
                       + path.read_text(encoding="utf-8", errors="replace"))
    return {
        "case_id": case["id"], "project": case["project"],
        "old_product": "\n\n".join(old),
        "new_product": "\n\n".join(new),
        "old_test": "\n\n".join(harness),
        "production_hunks_data": [
            {"path": h["path"], "header": h["header"],
             "old": "\n".join(h["old"]), "new": "\n".join(h["new"])}
            for h in production
        ],
        "audit": {
            "source_diff_sha256": hashlib.sha256(diff_path.read_bytes()).hexdigest(),
            "all_diff_hunks": len(hunks), "production_hunks": len(production),
            "production_paths": sorted({h["path"] for h in production}),
            "excluded_paths": sorted({h["path"] for h in hunks if not is_production_path(h["path"])}),
            "harness_paths": [str(p.relative_to(case_dir / "input/harness")) for p in selected_harness],
            "old_chars": sum(map(len, old)), "new_chars": sum(map(len, new)),
            "harness_chars": sum(map(len, harness)),
        },
    }


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    cases = sorted(CASES.rglob("case.json"))
    for case_path in cases:
        result = prepare(case_path)
        (OUTPUT / f"{result['case_id']}.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    summary = {
        "cases": len(cases),
        "zero_production_hunks": [p.stem for p in OUTPUT.glob("V3-*.json")
                                  if json.loads(p.read_text(encoding="utf-8"))["audit"]["production_hunks"] == 0],
        "method": "full changed production hunks reconstructed into old/new; target harness file(s); no labels",
    }
    (OUTPUT / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
