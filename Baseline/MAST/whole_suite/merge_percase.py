import argparse
import json
from pathlib import Path

import run_dataset_v9 as r


def bad(entry):
    if entry.get("error"):
        return True
    return any((row or {}).get("error") for row in (entry.get("rows") or []))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", required=True, help="dir containing <case>/v9_shortlist.json")
    ap.add_argument("--out", required=True, help="final output dir")
    ap.add_argument("--seed", default="", help="existing partial v9_shortlist.json to reuse")
    args = ap.parse_args()

    results, seen = [], set()
    if args.seed and Path(args.seed).exists():
        for entry in json.loads(Path(args.seed).read_text(encoding="utf-8")):
            if not bad(entry) and entry.get("dir") not in seen:
                results.append(entry)
                seen.add(entry["dir"])

    for p in sorted(Path(args.cases).glob("*/v9_shortlist.json")):
        try:
            entries = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        for entry in entries:
            if entry.get("dir") not in seen:
                results.append(entry)
                seen.add(entry["dir"])

    order = {str(p.name): i for i, p in enumerate(r.iter_cases(r.DEFAULT_DATASET))}
    results.sort(key=lambda e: order.get(e.get("dir", ""), 10 ** 9))

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    r.write_outputs(results, out_dir)

    bad_cases = [e.get("dir") for e in results if bad(e)]
    print(f"merged {len(results)} case(s); bad={len(bad_cases)}")
    if bad_cases:
        print("bad:", ", ".join(bad_cases))


if __name__ == "__main__":
    main()
