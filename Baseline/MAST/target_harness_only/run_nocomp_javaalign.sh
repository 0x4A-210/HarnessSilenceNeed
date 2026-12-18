#!/usr/bin/env bash
# 不压不截（Dec-01 老代码）+ javaalign 最小改动 prompt
set -u
cd "$(dirname "$0")"
PY=/c/Users/Seven/mastvenv/Scripts/python.exe
mkdir -p logs dataset_results

# teacher gateway (360)
get_env() { grep -E "^$1=" "$2" | head -1 | cut -d= -f2- | tr -d '\r'; }
TEACHER_BASE_URL=$(get_env TEACHER_BASE_URL .env.teacher.local)
TEACHER_MODEL=$(get_env TEACHER_MODEL .env.teacher.local)
TEACHER_API_KEY=$(get_env TEACHER_API_KEY .env.teacher.local)
if [ -z "${TEACHER_API_KEY:-}" ]; then echo "missing teacher key"; exit 1; fi

# common
export MAST_LANG=c
export MAST_LLM_MODE=openai
export MAST_LLM_MAX_RETRIES=2
export MAST_EMBEDDING_MODE=openai
export EMBEDDING_API_KEY="${DASHSCOPE_API_KEY:-}"
export EMBEDDING_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
export EMBEDDING_MODEL=text-embedding-v3
export EMBEDDING_BATCH_SIZE=10

DASH_BASE=https://dashscope.aliyuncs.com/compatible-mode/v1

run_model() {
  local name="$1" base="$2" key="$3" model="$4" maxtok="$5" timeout="$6" out="$7" note="$8"
  echo ""
  echo "########## $name -> $out ##########"
  API_BASE_URL="$base" API_KEY="$key" MAST_LLM_MODEL="$model" \
  MAST_LLM_MAX_TOKENS="$maxtok" MAST_LLM_TIMEOUT="$timeout" \
    "$PY" -u run_dataset_v9.py --max-tests 8 --max-rows 6 --resume \
      --out "$out" 2> "logs/${name}.err.log" | tee "logs/${name}.log"
  local rc=${PIPESTATUS[0]}
  echo "########## $name exit=$rc ##########"
  if [ "$rc" -eq 0 ]; then
    "$PY" eval_three_stages.py --out "$out" --note "$note" || echo "eval failed: $name"
  fi
}

export NO_PROXY="api.360.cn"
export no_proxy="api.360.cn"

run_model "full_nocomp_javaalign_dsv41flash360" \
  "https://api.360.cn/v1" "$TEACHER_API_KEY" "deepseek/deepseek-v4.1-flash" 16384 300 \
  "dataset_results/v9_nocomp_javaalign_dsv41flash360_20261207" \
  "javaalign prompts; no-compress/no-truncate old code; ds-v4.1-flash (360); caps 8/6"

run_model "full_nocomp_javaalign_qwenmax" \
  "$DASH_BASE" "${DASHSCOPE_API_KEY:-}" "qwen-max" 4096 600 \
  "dataset_results/v9_nocomp_javaalign_qwenmax_20261207" \
  "javaalign prompts; no-compress/no-truncate old code; qwen-max; caps 8/6"

run_model "full_nocomp_javaalign_qwen3coderflash" \
  "$DASH_BASE" "${DASHSCOPE_API_KEY:-}" "qwen3-coder-flash" 4096 600 \
  "dataset_results/v9_nocomp_javaalign_qwen3coderflash_20261207" \
  "javaalign prompts; no-compress/no-truncate old code; qwen3-coder-flash; caps 8/6"

echo ""
echo "ALL DONE"
