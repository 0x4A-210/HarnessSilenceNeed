#!/usr/bin/env bash
# Whole-suite C/C++ MAST run on the Harness-Degradation Dataset (v9).
#
# Required environment variables (do NOT commit them):
#   API_KEY            chat endpoint key
#   API_BASE_URL       chat endpoint base URL (OpenAI-compatible, .../v1)
#   MAST_LLM_MODEL     chat model name
# Optional:
#   EMBEDDING_API_KEY / EMBEDDING_BASE_URL / EMBEDDING_MODEL
#                      embedding endpoint (defaults to the chat key/URL)
#   PY                 python interpreter (default: python)
#   OUT                output directory (default: dataset_results/v9_wholesuite)
#
# Usage:
#   API_KEY=... API_BASE_URL=... MAST_LLM_MODEL=... \
#       bash scripts/run_wholesuite_example.sh /path/to/Dataset-v9/Dataset-v7/dataset
set -euo pipefail
cd "$(dirname "$0")/.."

PY="${PY:-python}"
DATASET="${1:-../Dataset-v9/Dataset-v7/dataset}"
OUT="${OUT:-dataset_results/v9_wholesuite}"

: "${API_KEY:?set API_KEY}"
: "${API_BASE_URL:?set API_BASE_URL}"
: "${MAST_LLM_MODEL:?set MAST_LLM_MODEL}"

export MAST_LANG=c
export MAST_LLM_MODE=openai
export MAST_LLM_MAX_RETRIES="${MAST_LLM_MAX_RETRIES:-2}"
export MAST_LLM_MAX_TOKENS="${MAST_LLM_MAX_TOKENS:-16384}"
export MAST_LLM_TIMEOUT="${MAST_LLM_TIMEOUT:-600}"

export MAST_EMBEDDING_MODE=openai
export EMBEDDING_MODEL="${EMBEDDING_MODEL:-text-embedding-v3}"
export EMBEDDING_BATCH_SIZE="${EMBEDDING_BATCH_SIZE:-10}"
if [ -n "${EMBEDDING_API_KEY:-}" ]; then
  export EMBEDDING_API_KEY
fi
if [ -n "${EMBEDDING_BASE_URL:-}" ]; then
  export EMBEDDING_BASE_URL
fi

mkdir -p logs
echo "########## whole-suite run -> $OUT (model=$MAST_LLM_MODEL, max-tests=0 max-rows=0) ##########"
"$PY" -u run_dataset_v9.py --dataset "$DATASET" --out "$OUT" \
  --max-tests 0 --max-rows 0 --resume \
  2> "logs/wholesuite.err.log" | tee "logs/wholesuite.log"

"$PY" eval_three_stages.py --out "$OUT" \
  --note "whole visible test/harness suite; harness-qualified ids; target-harness-hit metrics" \
  || echo "eval failed"
