#!/bin/bash

# Check input file
if [ $# -ne 1 ]; then
    echo "Usage: bash run_analyze_all_excel.sh <commit_list.txt>"
    exit 1
fi

COMMIT_LIST_FILE=$1

if [ ! -f "$COMMIT_LIST_FILE" ]; then
    echo "❌ Commit list file not found: $COMMIT_LIST_FILE"
    exit 1
fi

while read -r COMMIT_ID; do
    # Skip empty lines or comments
    [[ -z "$COMMIT_ID" || "$COMMIT_ID" == \#* ]] && continue

    echo "============================================"
    echo "▶ Processing commit: $COMMIT_ID"
    echo "============================================"

    bash run_analyze_1_excel.sh "$COMMIT_ID"

    if [ $? -ne 0 ]; then
        echo "❌ Failed on commit: $COMMIT_ID"
    else
        echo "✅ Finished commit: $COMMIT_ID"
    fi

done < "$COMMIT_LIST_FILE"
