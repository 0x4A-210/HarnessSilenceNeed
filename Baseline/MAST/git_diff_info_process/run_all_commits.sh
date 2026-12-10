#!/usr/bin/env bash

set -e  # fail fast

if [ "$#" -ne 1 ]; then
  echo "Usage: ./run_all_commits.sh <repo_path>"
  exit 1
fi

REPO_PATH="$1"

if [ ! -d "${REPO_PATH}/.git" ]; then
  echo "❌ Not a valid git repository: ${REPO_PATH}"
  exit 1
fi


# ===============================
# Configuration
# ===============================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

PIPELINE_SCRIPT="${SCRIPT_DIR}/run_input_excel_generator.sh"
COMMIT_FILE="${SCRIPT_DIR}/commit_ids.txt"

# ===============================
# Safety checks
# ===============================

if [ ! -f "${PIPELINE_SCRIPT}" ]; then
  echo "❌ Pipeline script not found: ${PIPELINE_SCRIPT}"
  exit 1
fi

if [ ! -f "${COMMIT_FILE}" ]; then
  echo "❌ Commit list file not found: ${COMMIT_FILE}"
  exit 1
fi

# ===============================
# Process commits
# ===============================

echo "▶ Reading commit IDs from ${COMMIT_FILE}"
echo

while IFS= read -r commit_id || [ -n "$commit_id" ]; do
  # Skip empty lines and comments
  if [[ -z "${commit_id}" || "${commit_id}" =~ ^# ]]; then
    continue
  fi

  echo "============================================================"
  echo "▶ Processing commit: ${commit_id}"
  echo "============================================================"

  "${PIPELINE_SCRIPT}" "${commit_id}" "${REPO_PATH}"

  echo "✔ Finished commit: ${commit_id}"
  echo
done < "${COMMIT_FILE}"

echo "✅ All commits processed successfully."
