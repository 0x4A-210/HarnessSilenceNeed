#!/usr/bin/env bash

# ============================================
# Configuration
# ============================================

PYTHON=python3


if [ "$#" -ne 2 ]; then
  echo "Usage: ./run_input_excel_generator.sh <commit_id> <repo_path>"
  exit 1
fi

COMMIT_ID="$1"
REPO_PATH="$2"

# Directories
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

FILE_CHUNKS_DIR="${SCRIPT_DIR}/file_chunks"
STRUCTURED_HUNKS_DIR="${SCRIPT_DIR}/structured_hunks_per_chunk"

# Python scripts
DIFF_GENERATOR="${SCRIPT_DIR}/diff_generator.py"
NEW_SEPARATOR="${SCRIPT_DIR}/new_separator.py"
NEW_EXCEL="${SCRIPT_DIR}/new_excel.py"
EXCEL_COPIER="${SCRIPT_DIR}/excel_copier.py"
EXTRACT_TEST_METHODS="${SCRIPT_DIR}/extract_test_methods.py"

# ============================================
# Safety checks
# ============================================

set -e  # Exit immediately if any command fails

echo "▶ Commit ID: ${COMMIT_ID}"
echo "▶ Working directory: ${SCRIPT_DIR}"

# ============================================
# Step 1: Generate file-level diffs
# ============================================

echo "▶ Running diff_generator.py..."
if [ -d "${STRUCTURED_HUNKS_DIR}" ]; then
  echo "▶ Removing existing file_chunks directory..."
  rm -rf "${FILE_CHUNKS_DIR}"
fi

${PYTHON} "${DIFF_GENERATOR}" "${COMMIT_ID}" "${REPO_PATH}"

# ============================================
# Step 2: Clean structured hunks directory
# ============================================

if [ -d "${STRUCTURED_HUNKS_DIR}" ]; then
  echo "▶ Removing existing structured_hunks_per_chunk  directory..."
  rm -rf "${STRUCTURED_HUNKS_DIR}"
fi

# ============================================
# Step 3: Split diffs into hunks
# ============================================

echo "▶ Running new_separator.py..."
${PYTHON} "${NEW_SEPARATOR}"

# ============================================
# Step 4: Generate Excel with hunks
# ============================================

echo "▶ Running new_excel.py..."
${PYTHON} "${NEW_EXCEL}"

# ============================================
# Step 5: Copy Excel into commit-specific file
# ============================================

echo "▶ Running excel_copier.py..."
${PYTHON} "${EXCEL_COPIER}" "${COMMIT_ID}"

# ============================================
# Step 6: Extract modified test methods
# ============================================

echo "▶ Running extract_test_methods.py..."
${PYTHON} "${EXTRACT_TEST_METHODS}" "${COMMIT_ID}" "${REPO_PATH}"


# ============================================
# Done
# ============================================

echo "✅ Pipeline completed successfully for commit ${COMMIT_ID}"
