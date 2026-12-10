#!/bin/bash

# Check commit ID argument
if [ $# -ne 1 ]; then
    echo "Usage: bash analyze_1_excel.sh <commit_id>"
    exit 1
fi

COMMIT_ID=$1

# Paths
SCRIPT_DIR="./git_diff_info_process"
EXCEL_FILE="${SCRIPT_DIR}/input_excels/${COMMIT_ID}.xlsx"
GROUND_TRUTH_FILE="${SCRIPT_DIR}/GroundTruth_modified_test/all_modified_or_deleted_${COMMIT_ID}.txt"

# Output directory
BASE_RESULT_DIR="result_collection"
COMMIT_RESULT_DIR="${BASE_RESULT_DIR}/${COMMIT_ID}"

mkdir -p "${COMMIT_RESULT_DIR}"

echo "🚀 Running analysis for commit: ${COMMIT_ID}"

# Run batch_main.py and save stdout
python3 batch_main.py "$EXCEL_FILE" \
    > "${COMMIT_RESULT_DIR}/output_${COMMIT_ID}.txt"

# Run data analysis
python3 "data_analysis/metrics_calculation.py" \
    "$EXCEL_FILE" \
    "$GROUND_TRUTH_FILE"

echo "✅ Analysis completed for commit: ${COMMIT_ID}"
echo "📁 Results saved to: ${COMMIT_RESULT_DIR}"
