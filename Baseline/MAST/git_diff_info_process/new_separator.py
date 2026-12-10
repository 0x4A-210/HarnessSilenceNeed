import os
import re
from collections import defaultdict

# ---------------------------
# Function to parse a single hunk for function/class names
# ---------------------------
import re

def parse_hunk(hunk_text):
    """
    Extracts a simplified Java function or class name from a git hunk header (@@ ... @@).
    Returns a cleaned function/class name and the hunk content.
    Marks top-level changes like imports as 'IMPORT/OTHER'.
    """
    lines = hunk_text.splitlines()
    func_name = "UNKNOWN_FUNCTION"  # default

    if lines:
        hunk_header = lines[0]
        if '@@' in hunk_header:
            # Extract candidate after the second @@
            match = re.search(r'@@.*@@\s*(.*)', hunk_header)
            if match:
                candidate = match.group(1).strip()
                if candidate:
                    candidate = re.sub(r'[\{\(].*$', '', candidate).strip()

                    # Detect Java class declaration
                    if 'class ' in candidate:
                        m = re.search(r'class\s+(\w+)', candidate)
                        if m:
                            func_name = m.group(1)
                    # Detect Java method declaration (roughly)
                    elif re.match(r'(public|private|protected|static|\s)+[\w<>\[\]]+\s+\w+\s*\(.*\)', candidate):
                        func_name = candidate.split()[-1]
                    # Detect import or other top-level
                    elif candidate.startswith("import ") or candidate.startswith("package "):
                        func_name = "IMPORT/OTHER"
                    else:
                        func_name = candidate.split()[-1] if candidate else "UNKNOWN_FUNCTION"

    return func_name, hunk_text


# ---------------------------
# Extract the real file path from the diff header
# ---------------------------
def extract_source_file(file_text):
    """
    Extract the real source file path from a 'diff --git' line.
    Example:
      diff --git a/src/... b/src/...
      → returns 'src/...'
    """
    for line in file_text.splitlines():
        if line.startswith("diff --git"):
            parts = line.split()
            if len(parts) >= 3:
                return parts[2][2:]  # strip leading "a/"
    return "UNKNOWN_FILE"

# ---------------------------
# Split a file into individual hunks
# ---------------------------
def split_hunks(file_text):
    """
    Split a git diff file into a list of hunks (each starting with @@ ... @@).
    """
    hunks = []
    current_hunk = []
    for line in file_text.splitlines():
        if line.startswith('@@'):
            if current_hunk:
                hunks.append('\n'.join(current_hunk))
            current_hunk = [line]
        elif current_hunk:
            current_hunk.append(line)
    if current_hunk:
        hunks.append('\n'.join(current_hunk))
    return hunks

# ---------------------------
# Scan folder and collect hunks
# ---------------------------
def scan_hunk_folder(folder_path):
    """
    Scans a folder of hunk files and returns a dictionary:
    { (source_file_name, hunk_index): { 'function': func_name, 'content': hunk_text } }
    """
    all_hunks = {}

    for file_name in sorted(os.listdir(folder_path)):
        if not file_name.endswith('.diff'):
            continue
        file_path = os.path.join(folder_path, file_name)
        with open(file_path, 'r', encoding='utf-8') as f:
            file_text = f.read()

        # ✅ Get the real source file path from diff header
        source_file_name = extract_source_file(file_text)

        # Extract individual hunks
        hunks_in_file = split_hunks(file_text)

        for i, hunk_text in enumerate(hunks_in_file, start=1):
            func_name, content = parse_hunk(hunk_text)
            all_hunks[(source_file_name, i)] = {
                'function': func_name,
                'content': content
            }

    return all_hunks

# ---------------------------
# Save each hunk to a separate file
# ---------------------------
def save_hunks_per_chunk(all_hunks, output_dir="structured_hunks_per_chunk"):
    os.makedirs(output_dir, exist_ok=True)

    for (source_file, hunk_idx), h in all_hunks.items():
        base_name = os.path.basename(source_file).replace("/", "_")
        output_path = os.path.join(output_dir, f"{base_name}_hunk{hunk_idx}.diff")

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(f"📄 File: {source_file}\n")   # ✅ keep the real path inside
            f.write(f"Function/Class: {h['function']}\n")
            f.write(h['content'])

    print(f"\n✅ Saved {len(all_hunks)} hunks in '{output_dir}/'.")

# ---------------------------
# Usage
# ---------------------------
if __name__ == "__main__":
    SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
    print("DIR is:", SCRIPT_DIR)
    folder_path = os.path.join(SCRIPT_DIR, "file_chunks")

    all_hunks = scan_hunk_folder(folder_path)
    save_hunks_per_chunk(all_hunks, output_dir=os.path.join(SCRIPT_DIR, "structured_hunks_per_chunk"))

