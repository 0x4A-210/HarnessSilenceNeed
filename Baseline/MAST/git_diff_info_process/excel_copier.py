#!/usr/bin/env python3
import pandas as pd
from openpyxl import load_workbook, Workbook
from openpyxl.styles import Font
import sys
import os

# -------------------------------
# 1️⃣ Command-line argument
if len(sys.argv) != 2:
    print("Usage: python3 excel_copier.py <commit_id>")
    sys.exit(1)

commit_id = sys.argv[1]

# 2️⃣ Source Excel
source_file = "git_hunks_chunks.xlsx"  # source Excel
columns_to_copy = ["File", "Hunk"]     # columns to copy
check_column = "File"                  # stop at empty rows in this column
sheet_name = "Sheet1"

# Destination columns (0-indexed)
# B = 1, C = 2, F = 5
dest_columns_index = [2, 5]
dest_columns_names = ["File", "Hunk"]

commit_id_column_index = 1  # Column B (0-indexed)
commit_id_column_name = "Commit id"
# -------------------------------

# 3️⃣ Load source Excel
df = pd.read_excel(source_file, sheet_name=sheet_name)

# Keep only rows where check_column has data
subset = df[columns_to_copy].loc[df[check_column].notna()]

# 4️⃣ Prepare destination folder and Excel
script_dir = os.path.dirname(os.path.abspath(__file__))
output_parent_dir = os.path.join(script_dir, "input_excels")
os.makedirs(output_parent_dir, exist_ok=True)  # Create folder if it doesn't exist

output_file = os.path.join(output_parent_dir, f"{commit_id}.xlsx")

# Load workbook if exists, else create new
try:
    wb = load_workbook(output_file)
    ws = wb[sheet_name]
except FileNotFoundError:
    wb = Workbook()
    ws = wb.active
    ws.title = sheet_name

# Font for headers
bold_font = Font(bold=True)

# 5️⃣ Write headers with bold font
ws.cell(row=1, column=commit_id_column_index + 1, value=commit_id_column_name).font = bold_font
for idx, col_idx in enumerate(dest_columns_index):
    ws.cell(row=1, column=col_idx + 1, value=dest_columns_names[idx]).font = bold_font

# 6️⃣ Write data
for row_idx, (_, row) in enumerate(subset.iterrows(), start=2):
    # Commit ID column (same value for all rows)
    ws.cell(row=row_idx, column=commit_id_column_index + 1, value=commit_id)

    # File and Hunk columns
    for col_idx, col_name in zip(dest_columns_index, columns_to_copy):
        ws.cell(row=row_idx, column=col_idx + 1, value=row[col_name])

# 7️⃣ Save the destination Excel
wb.save(output_file)

print(f"✅ {len(subset)} rows copied to {output_file} with bold headers")
