import os
import shutil
import pandas as pd
import glob

def delete_invalid_commit_folders(root_folder):
    deleted_commits = []

    for commit_id in os.listdir(root_folder):
        commit_path = os.path.join(root_folder, commit_id)

        if not os.path.isdir(commit_path):
            continue

        # Find metrics_*.xlsx file
        metrics_files = glob.glob(os.path.join(commit_path, "metrics_*.xlsx"))

        # Case 1: No metrics file → delete folder
        if not metrics_files:
            shutil.rmtree(commit_path)
            deleted_commits.append(commit_id)
            print(f"Deleted (no metrics file): {commit_id}")
            continue

        # If multiple metrics files exist, take the first one
        metrics_file = metrics_files[0]

        try:
            df = pd.read_excel(metrics_file)

            if "ground_truth_cnt" not in df.columns:
                print(f"Skipping {commit_id} (column not found)")
                continue

            # Safe numeric conversion
            df["ground_truth_cnt"] = pd.to_numeric(
                df["ground_truth_cnt"], errors="coerce"
            ).fillna(0)

            # Case 2: All values are zero → delete folder
            if (df["ground_truth_cnt"] == 0).all():
                shutil.rmtree(commit_path)
                deleted_commits.append(commit_id)
                print(f"Deleted (all zero ground_truth_cnt): {commit_id}")

        except Exception as e:
            print(f"Error processing {commit_id}: {e}")

    print("\n========== SUMMARY ==========")
    print(f"Total deleted commit folders: {len(deleted_commits)}")
    print("Deleted commit IDs:")
    for cid in deleted_commits:
        print(cid)


# 🔧 Usage
root_folder = "" # path for your result_collection folder
delete_invalid_commit_folders(root_folder)