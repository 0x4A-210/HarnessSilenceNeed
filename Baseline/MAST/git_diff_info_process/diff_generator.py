import subprocess
from collections import defaultdict
import os
import sys

def get_previous_commit(current_commit, repo_path, branch='master'):
    result = subprocess.run(
        ['git', '-C',repo_path,'log', branch, '--no-merges', '--pretty=format:%H'],
        stdout=subprocess.PIPE,
        text=True
    )
    commits = result.stdout.strip().splitlines()
    try:
        idx = commits.index(current_commit)
        return commits[idx + 1] if idx + 1 < len(commits) else None
    except ValueError:
        print(f"Commit {current_commit} not found in branch history.")
        return None

def get_diff_by_file(commit_new, commit_old, repo_path, exclude_tests=False):
    """
    Returns a dict where keys are file paths and values are diffs for each file.
    """
    if not commit_old:
        print("Previous commit not found.")
        return {}


    result = subprocess.run(
        ['git', '-C', repo_path,'diff', '--name-only', commit_old, commit_new],
        stdout=subprocess.PIPE,
        text=True
    )
    files = result.stdout.strip().splitlines()
    if exclude_tests:
        files = [f for f in files if 'test' not in f.lower()]

    file_diffs = {}
    # modify -Ux to get x lines before and after the change
    for file_path in files:
        #full_path=os.path.join(repo_path,file_path)
        diff_cmd = ['git', '-C', repo_path,'diff',  f'-U9',commit_old, commit_new, '--', file_path]
        #To show the whole file, use below with -U99999
        #diff_cmd = ['git', '-C', repo_path,'diff',  f'-U999999',commit_old, commit_new, '--', full_path]
        # when you want to see the whole function including the change use the line below, beware that the
        # @@ sign will disappear with the "-W" enabled
        #diff_cmd = ['git', '-C', repo_path,'diff',  '-W',f'-U9',commit_old, commit_new, '--', full_path]
        result = subprocess.run(diff_cmd, stdout=subprocess.PIPE, text=True)
        file_diffs[file_path] = result.stdout.strip()

    return file_diffs

# 🎯 Usage example
if len(sys.argv) != 3:
    print("Usage: python3 diff_generator.py <commit_id> <repo_path>")
    sys.exit(1)

commit_id = sys.argv[1]
repo_path = sys.argv[2]
branch = "main" # the branch of the repo you want to parse

prev_commit = get_previous_commit(commit_id, repo_path=repo_path,branch=branch)
print("prev_commit is:",prev_commit)
# change to false to include test code changes
diffs = get_diff_by_file(commit_id, prev_commit, repo_path,exclude_tests=False)

import os
script_dir = os.path.dirname(os.path.abspath(__file__))
output_dir = os.path.join(script_dir, "file_chunks")
os.makedirs(output_dir, exist_ok=True)

for file, diff in diffs.items():
    safe_file_name = file.replace("/", "_")  # convert path to a safe file name
    output_path = os.path.join(output_dir, f"{safe_file_name}.diff")
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(f"Diff between:\n- NEW: {commit_id}\n- OLD: {prev_commit}\n\n")
        f.write(diff)

print(f"\n✅ All diffs saved in directory: {output_dir}")


