"""Offline check: does each sample expose the WHOLE test/harness suite?

No LLM, no embedding.  For each Dataset-v9 case it builds the same candidate
corpus as run_dataset_v9.py and prints:

  files      number of C/C++ test/harness files found
  units      number of candidate test/fuzz units (whole suite)
  fuzz       number of LLVMFuzzerTestOneInput entries (all fuzz targets)
  target     display path(s) of the sample's own harness
  dup ids    duplicate harness-qualified unit ids (must be 0)

Usage:
  python verify_wholesuite.py --limit 6
  python verify_wholesuite.py --only V3-23,V3-42,V3-20
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEFAULT_DATASET = ROOT.parent / "Dataset-v9" / "Dataset-v7" / "dataset"


def iter_cases(dataset: Path):
    for case_json in sorted((dataset / "cases").rglob("case.json")):
        yield case_json.parent


def load_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    ap.add_argument("--only", default="")
    ap.add_argument("--limit", type=int, default=6)
    args = ap.parse_args()

    os.chdir(ROOT)
    sys.path.insert(0, str(ROOT))
    os.environ["MAST_LANG"] = "c"
    os.environ["MAST_C_MAX_TESTS"] = "0"

    import run_dataset_v9 as R
    import test_summarizer

    cases = list(iter_cases(args.dataset))
    if args.only:
        toks = [t.strip() for t in args.only.split(",") if t.strip()]
        cases = [c for c in cases if any(t in c.name for t in toks)]
    if args.limit:
        cases = cases[: args.limit]

    failures = 0
    for cd in cases:
        case = load_json(cd / "case.json")
        inp = cd / "input"
        entries, targets = R.collect_whole_suite_files(
            inp / "source", inp / "harness", case
        )
        work = Path(tempfile.mkdtemp()) / "tests"
        work.mkdir(parents=True)
        lines = []
        for disp, src in entries:
            dst = work / disp
            dst.parent.mkdir(parents=True, exist_ok=True)
            if not dst.exists():
                shutil.copy2(src, dst)
            lines.append(f"{disp}\t{dst.resolve()}")

        os.environ["MAST_C_TEST_DIRS"] = str(work.resolve())
        os.environ["MAST_C_TEST_FILES"] = "\n".join(lines)
        docs, n_units = test_summarizer.find_test_cases(work, "**/*.c")
        ids = [d.metadata.get("test_name", "") for d in docs]
        dups = [k for k, v in Counter(ids).items() if v > 1]
        fuzz = [i for i in ids if i.lower().endswith("#llvmfuzzertestoneinput")]
        target_stems = sorted(
            str(Path(t).with_suffix("")).replace("\\", "/") for t in targets
        )
        ok = bool(entries) and n_units > 0 and not dups and bool(target_stems)
        failures += 0 if ok else 1
        print(
            f"{'OK ' if ok else 'BAD'} {case.get('id','?'):6s} "
            f"{case.get('project','?'):12s} files={len(entries):3d} "
            f"units={n_units:4d} fuzz={len(fuzz):3d} "
            f"target={target_stems or 'MISSING'} dup_ids={len(dups)}"
        )
        for t in target_stems:
            print(f"      target stem: {t}")
        shutil.rmtree(work.parent, ignore_errors=True)

    print(f"\n{len(cases) - failures}/{len(cases)} cases OK")
    raise SystemExit(1 if failures else 0)


if __name__ == "__main__":
    main()
