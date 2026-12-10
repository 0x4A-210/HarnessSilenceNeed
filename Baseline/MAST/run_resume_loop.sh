#!/usr/bin/env bash
# Resume until all 48 cases are checkpointed (each iteration is a fresh process)
set -u
cd "$(dirname "$0")"
PY=/c/Users/Seven/mastvenv/Scripts/python.exe

name="$1"; out="$2"; base="$3"; key="$4"; model="$5"; maxtok="$6"; timeout="$7"

export MAST_LANG=c
export MAST_LLM_MODE=openai
export MAST_LLM_MAX_RETRIES=2
export MAST_EMBEDDING_MODE=openai
export EMBEDDING_API_KEY="${DASHSCOPE_API_KEY:-}"
export EMBEDDING_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
export EMBEDDING_MODEL=text-embedding-v3
export EMBEDDING_BATCH_SIZE=10

for i in $(seq 1 40); do
  n=$("$PY" -c "import json,sys;print(len(json.load(open(sys.argv[1],encoding='utf-8'))))" "$out/v9_shortlist.json" 2>/dev/null | tr -d '\r' || echo 0)
  echo "[loop $i] $name completed=$n"
  if [ "$n" -ge 48 ]; then break; fi
  API_BASE_URL="$base" API_KEY="$key" MAST_LLM_MODEL="$model" \
  MAST_LLM_MAX_TOKENS="$maxtok" MAST_LLM_TIMEOUT="$timeout" \
    "$PY" -u run_dataset_v9.py --max-tests 8 --max-rows 6 --resume \
      --out "$out" 2>> "logs/${name}_loop.err.log" >> "logs/${name}_loop.log"
  rc=$?
  echo "[loop $i] $name exit=$rc"
done

"$PY" eval_three_stages.py --out "$out" \
  --note "$name; javaalign prompts; no-compress/no-truncate old code; caps 8/6"
echo "LOOP DONE $name"
