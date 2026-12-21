#!/usr/bin/env bash
# Run each not-yet-clean case in its own fresh Python process.
# Usage: run_missing_percase.sh <name> <final_out> <cases_root> <base> <key> <model> <maxtok> <timeout> [seed]
set -u
cd "$(dirname "$0")"
PY=/c/Users/Seven/mastvenv/Scripts/python.exe

name="$1"; final_out="$2"; cases_root="$3"; base="$4"; key="$5"
model="$6"; maxtok="$7"; timeout="$8"; seed="${9:-}"

export PYTHONFAULTHANDLER=1
export MAST_LANG=c
export MAST_LLM_MODE=openai
export MAST_LLM_MAX_RETRIES=2
export MAST_EMBEDDING_MODE=openai
export EMBEDDING_API_KEY="${DASHSCOPE_API_KEY:-}"
export EMBEDDING_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
export EMBEDDING_MODEL=text-embedding-v3
export EMBEDDING_BATCH_SIZE=10

mkdir -p "$cases_root" logs

todo=$("$PY" - "$seed" "$cases_root" <<'PY'
import json, sys
from pathlib import Path
import run_dataset_v9 as m

seed_path = Path(sys.argv[1]) if len(sys.argv) > 1 else None
cases_root = Path(sys.argv[2]) if len(sys.argv) > 2 else None

def bad(e):
    return bool(e.get("error")) or any((r or {}).get("error") for r in (e.get("rows") or []))

done = set()
if seed_path and seed_path.exists():
    try:
        for e in json.loads(seed_path.read_text(encoding="utf-8")):
            if not bad(e):
                done.add(e.get("dir"))
    except Exception:
        pass
if cases_root and cases_root.exists():
    for p in cases_root.glob("*/v9_shortlist.json"):
        try:
            for e in json.loads(p.read_text(encoding="utf-8")):
                done.add(e.get("dir"))
        except Exception:
            pass
for p in m.iter_cases(m.DEFAULT_DATASET):
    if p.name not in done:
        print(p.name)
PY
) ; todo=$(printf '%s\n' "$todo" | tr -d '\r')

total=$(printf '%s\n' "$todo" | grep -c . || true)
echo "[percase] $name to-run=$total"
idx=0
for c in $todo; do
  c="${c%$'\r'}"
  idx=$((idx + 1))
  out="$cases_root/$c"
  ok=0
  for attempt in 1 2 3; do
    rm -rf "$out"
    API_BASE_URL="$base" API_KEY="$key" MAST_LLM_MODEL="$model" \
    MAST_LLM_MAX_TOKENS="$maxtok" MAST_LLM_TIMEOUT="$timeout" \
      "$PY" -u probe_wrapper.py --only "$c" --max-tests 8 --max-rows 6 \
        --out "$out" >> "logs/${name}_percase.log" 2>> "logs/${name}_percase.err.log"
    rc=$?
    clean=$("$PY" - "$out/v9_shortlist.json" <<'PY'
import json, sys
from pathlib import Path
p = Path(sys.argv[1])
if not p.exists():
    print("0"); raise SystemExit
try:
    d = json.loads(p.read_text(encoding="utf-8"))
except Exception:
    print("0"); raise SystemExit
def bad(e):
    return bool(e.get("error")) or any((r or {}).get("error") for r in (e.get("rows") or []))
print("1" if d and not bad(d[0]) else "0")
PY
) ; clean=$(printf '%s' "$clean" | tr -d '\r\n')
    echo "[percase] $name ($idx/$total) $c attempt=$attempt rc=$rc clean=$clean"
    if [ "$rc" -eq 0 ] && [ -f "$out/v9_shortlist.json" ]; then ok=1; break; fi
    sleep 2
  done
  if [ "$ok" -ne 1 ]; then echo "[percase] $name $c KEPT-WITH-ERROR"; fi
done

"$PY" merge_percase.py --cases "$cases_root" --out "$final_out" ${seed:+--seed "$seed"}
echo "PERCASE DONE $name"
