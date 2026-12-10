#!/usr/bin/env bash
# GPT-6.2-sol (360 gateway, direct API) + javaalign prompts + no-compress/no-truncate.
# Controlled against the three-model 2026-12-07 runs (ds-v4.1-flash / qwen-max /
# qwen3-coder-flash), same caps 8/6 and the same prompts_c suite.
set -u
cd "$(dirname "$0")"
PY=/c/Users/Seven/mastvenv/Scripts/python.exe
mkdir -p logs dataset_results

get_env() { grep -E "^$1=" "$2" | head -1 | cut -d= -f2- | tr -d '\r'; }
TEACHER_BASE_URL=$(get_env TEACHER_BASE_URL .env.teacher.local)
TEACHER_BASE_URL="${TEACHER_BASE_URL%/}"
case "$TEACHER_BASE_URL" in */v1) ;; *) TEACHER_BASE_URL="$TEACHER_BASE_URL/v1" ;; esac
TEACHER_API_KEY=$(get_env TEACHER_API_KEY .env.teacher.local)
if [ -z "${TEACHER_API_KEY:-}" ]; then echo "missing teacher key"; exit 1; fi
MODEL=${GPT_MODEL:-codex-ccmax/gpt-6.2-sol}

export MAST_LANG=c
export MAST_LLM_MODE=openai
export MAST_LLM_MAX_RETRIES=2
export MAST_EMBEDDING_MODE=openai
export EMBEDDING_API_KEY="${DASHSCOPE_API_KEY:-}"
export EMBEDDING_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
export EMBEDDING_MODEL=text-embedding-v3
export EMBEDDING_BATCH_SIZE=10

export NO_PROXY="api.360.cn"
export no_proxy="api.360.cn"

name="full_nocomp_javaalign_gpt62sol360"
out="dataset_results/v9_nocomp_javaalign_gpt62sol360_20261209"

echo ""
echo "########## $name -> $out (model=$MODEL) ##########"
API_BASE_URL="$TEACHER_BASE_URL" API_KEY="$TEACHER_API_KEY" MAST_LLM_MODEL="$MODEL" \
MAST_LLM_MAX_TOKENS=16384 MAST_LLM_TIMEOUT=600 \
  "$PY" -u run_dataset_v9.py --max-tests 8 --max-rows 6 --resume \
    --out "$out" 2> "logs/${name}.err.log" | tee "logs/${name}.log"
rc=${PIPESTATUS[0]}
echo "########## $name exit=$rc ##########"
if [ "$rc" -eq 0 ]; then
  "$PY" eval_three_stages.py --out "$out" \
    --note "javaalign prompts; no-compress/no-truncate old code; gpt-6.2-sol via 360 API (not codex CLI); caps 8/6" \
    || echo "eval failed: $name"
fi
