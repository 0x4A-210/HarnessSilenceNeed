import os
import pandas as pd

def git_hunks_to_excel(hunks_dir, output_excel="git_hunks_chunks.xlsx"):
    """
    Reads structured hunk files (1 hunk per file) and saves each as a separate row in Excel.
    Columns: File | Function/Class | Hunk
    """
    rows = []

    for filename in sorted(os.listdir(hunks_dir)):
        if not filename.endswith(".diff"):
            continue

        file_path = os.path.join(hunks_dir, filename)
        with open(file_path, "r", encoding="utf-8") as f:
            lines = f.read().splitlines()

        current_file = None
        current_function = None
        hunk_lines = []

        for line in lines:
            line_strip = line.strip()

            # Detect file header
            if line_strip.startswith("📄 File:"):
                current_file = line_strip.replace("📄 File:", "").strip()
                continue

            # Detect function/class header
            if line_strip.startswith("Function/Class:"):
                current_function = line_strip.replace("Function/Class:", "").strip()
                continue

            # The rest is the hunk content
            hunk_lines.append(line)

        # Add row (each .diff file = one row)
        rows.append({
            "File": current_file,
            "Function/Class": current_function,
            "Hunk": "\n".join(hunk_lines)
        })

    # Save to Excel
    df = pd.DataFrame(rows, columns=["File", "Function/Class", "Hunk"])
    df.to_excel(output_excel, index=False)
    print(f"✅ Saved {len(df)} git hunks to {output_excel}")


# === Usage ===
git_hunks_to_excel("structured_hunks_per_chunk", output_excel="git_hunks_chunks.xlsx")
