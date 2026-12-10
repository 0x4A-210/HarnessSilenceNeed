#!/usr/bin/env python3
import sys
import git
try:
    import javalang  # Java path only; not needed for MAST_LANG=c
except ImportError:  # pragma: no cover
    javalang = None
import re
import os

def get_method_line_range(method_node):
    """Recursively find the true start and end line of a method (inclusive)."""
    if not method_node.position:
        return (None, None)
    start = method_node.position.line
    end = start

    def traverse(node):
        nonlocal end
        if hasattr(node, 'position') and node.position and node.position.line > end:
            end = node.position.line
        if hasattr(node, '__dict__'):
            for value in node.__dict__.values():
                if isinstance(value, list):
                    for item in value:
                        if hasattr(item, '__dict__'):
                            traverse(item)
                elif hasattr(value, '__dict__'):
                    traverse(value)

    traverse(method_node)
    return (start, end)

def extract_test_methods_with_positions(java_code):
    """Return list of (method_name, start_line, end_line) for methods annotated with @Test."""
    if not java_code.strip():
        return []
    try:
        tree = javalang.parse.parse(java_code)
    except (javalang.parser.JavaSyntaxError, ValueError, TypeError, RecursionError, AttributeError):
        return []

    methods = []
    for _, node in tree:
        if isinstance(node, javalang.tree.ClassDeclaration):
            for member in node.body:
                if isinstance(member, javalang.tree.MethodDeclaration):
                    if member.annotations and any(
                        getattr(ann, 'name', None) in ('Test', 'ParameterizedTest') for ann in member.annotations
                    ):
                        start, end = get_method_line_range(member)
                        if start is not None and end is not None:
                            methods.append((member.name, start, end))
    return methods

def parse_diff_for_line_changes(diff_text):
    """
    Parse git diff and return:
      - added_or_modified_lines_new: set of line numbers in NEW file that were added/changed
      - deleted_lines_old: set of line numbers in OLD file that were deleted
    """
    added_or_modified_lines_new = set()
    deleted_lines_old = set()

    current_line_old = 1
    current_line_new = 1

    for line in diff_text.splitlines():
        if line.startswith('@@ '):
            # Example: @@ -10,5 +12,6 @@
            match = re.search(r'@@ -(\d+),?(\d*) \+(\d+),?(\d*) @@', line)
            if match:
                old_start = int(match.group(1))
                old_size = int(match.group(2)) if match.group(2) != '' else 1
                new_start = int(match.group(3))
                new_size = int(match.group(4)) if match.group(4) != '' else 1

                current_line_old = old_start
                current_line_new = new_start
            continue

        if line.startswith(' '):  # Context line (unchanged)
            current_line_old += 1
            current_line_new += 1
        elif line.startswith('+'):
            if not line.startswith('+++'):  # Skip file header
                added_or_modified_lines_new.add(current_line_new)
                current_line_new += 1
        elif line.startswith('-'):
            if not line.startswith('---'):  # Skip file header
                deleted_lines_old.add(current_line_old)
                current_line_old += 1
        # Note: empty lines or unrecognized lines are skipped (rare in git diff)

    return added_or_modified_lines_new, deleted_lines_old

def _run_c(commit_hash: str, repo_path: str) -> None:
    """C/C++ counterpart of the javalang-based ground-truth extraction."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if root not in sys.path:
        sys.path.insert(0, root)
    from static_analysis.tree import (
        parse_c_units, _c_parsers, _c_parser_for, _is_c_test_unit, is_c_test_path,
    )

    repo = git.Repo(repo_path)
    try:
        commit = repo.commit(commit_hash)
    except ValueError:
        print(f"Error: Commit '{commit_hash}' not found.", file=sys.stderr)
        sys.exit(1)

    parent = commit.parents[0] if commit.parents else git.NULL_TREE
    diffs = parent.diff(commit, create_patch=True)
    parsers = _c_parsers()

    all_modified_or_deleted = set()
    all_newly_added = set()
    print(f"🔍 Analyzing modified/deleted C/C++ test functions in commit: {commit.hexsha}")
    print()

    for diff_item in diffs:
        file_path = diff_item.a_path or diff_item.b_path
        if not file_path:
            continue
        rel = file_path.replace("\\", "/")
        if not is_c_test_path(rel):
            continue
        print(f"📄 File: {rel}")

        try:
            old_content = repo.git.show(f"{parent}:{diff_item.a_path}") if not diff_item.new_file else ""
            new_content = repo.git.show(f"{commit.hexsha}:{diff_item.b_path}") if not diff_item.deleted_file else ""
        except git.exc.GitCommandError as e:
            print(f"  -> Skipped (Git error: {e})")
            continue

        diff_text = diff_item.diff.decode("utf-8", errors="ignore")
        added_lines_new, deleted_lines_old = parse_diff_for_line_changes(diff_text)

        def _units(src):
            if not src:
                return []
            return [u for u in parse_c_units(src, rel, _c_parser_for(rel, parsers), "test")
                    if _is_c_test_unit(u)]

        new_units, old_units = _units(new_content), _units(old_content)
        new_names = {u["name"] for u in new_units}
        old_names = {u["name"] for u in old_units}

        modified, newly_added, deleted = [], [], []
        for u in new_units:
            if u["name"] not in old_names:
                newly_added.append(u["name"])
            elif any(u["start"] <= ln <= u["end"] for ln in added_lines_new):
                modified.append(u["name"])
        for u in old_units:
            if any(u["start"] <= ln <= u["end"] for ln in deleted_lines_old):
                modified.append(u["name"])
            if u["name"] not in new_names and any(
                u["start"] <= ln <= u["end"] for ln in deleted_lines_old
            ):
                deleted.append(u["name"])

        modified = list(dict.fromkeys(modified))
        newly_added = list(dict.fromkeys(newly_added))
        deleted = list(dict.fromkeys(deleted))
        all_modified_or_deleted.update(modified)
        all_modified_or_deleted.update(deleted)
        all_newly_added.update(newly_added)

        changes = []
        if newly_added:
            changes.append(f"🆕 Newly added: {newly_added}")
        if modified:
            changes.append(f"✏️ Modified: {modified}")
        if deleted:
            changes.append(f"🗑️ Deleted: {deleted}")
        print("  " + ("; ".join(changes) if changes else "-> No test functions changed"))

    print("\n" + "=" * 60)
    print(f"🎯 Total affected C/C++ test functions: {len(all_modified_or_deleted)}")
    for name in sorted(all_modified_or_deleted):
        print(f" - {name}")
    print(f"🎯 Total newly added C/C++ test functions: {len(all_newly_added)}")

    script_dir = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.path.join(script_dir, "GroundTruth_modified_test")
    os.makedirs(out_dir, exist_ok=True)
    out_file = os.path.join(out_dir, f"all_modified_or_deleted_{commit_hash}.txt")
    with open(out_file, "w", encoding="utf-8") as f:
        for item in sorted(all_modified_or_deleted):
            f.write(f"{item}\n")


def main():
    if len(sys.argv) != 3:
        print("Usage: python extract_modified_test_methods.py <commit-hash> <repo_path>")
        sys.exit(1)

    commit_hash = sys.argv[1]
    repo_path = sys.argv[2]

    if os.getenv("MAST_LANG", "java").lower() == "c":
        _run_c(commit_hash, repo_path)
        return

    repo = git.Repo(repo_path)


    try:
        commit = repo.commit(commit_hash)
    except ValueError:
        print(f"Error: Commit '{commit_hash}' not found.", file=sys.stderr)
        sys.exit(1)

    parent = commit.parents[0] if commit.parents else git.NULL_TREE
    diffs = parent.diff(commit, create_patch=True)

    #diffs = commit.diff(parent, create_patch=True)

    all_modified_or_deleted = set()
    all_newly_added = set()

    print(f"🔍 Analyzing modified/deleted test methods in commit: {commit.hexsha}")
    print()

    for diff_item in diffs:
        file_path = diff_item.a_path or diff_item.b_path
        if not file_path or not file_path.endswith('.java') or 'test' not in file_path.lower():
            continue
        ''' # this was used to skip fully deleted files
        if diff_item.deleted_file:
            # Entire test file deleted → all its test methods are gone
            # But we can't parse it now; skip (or optionally handle via old version)
            continue
        '''
        print(f"📄 File: {file_path}")

        try:
            old_content = repo.git.show(f"{parent}:{diff_item.a_path}") if not diff_item.new_file else ""
            new_content = repo.git.show(f"{commit.hexsha}:{diff_item.b_path}") if not diff_item.deleted_file else ""
        except git.exc.GitCommandError as e:
            print(f"  -> Skipped (Git error: {e})")
            continue

        diff_text = diff_item.diff.decode('utf-8', errors='ignore')
        added_lines_new, deleted_lines_old = parse_diff_for_line_changes(diff_text)
        print("added_lines_new is:", added_lines_new)
        print("deleted_lines_old is:", deleted_lines_old)

        new_methods = extract_test_methods_with_positions(new_content)
        print("new methods are:", new_methods)
        old_methods = extract_test_methods_with_positions(old_content)
        print("old methods are:", old_methods)

        new_method_names = {name for name, _, _ in new_methods}
        old_method_names = {name for name, _, _ in old_methods}

        modified = []
        newly_added = []
        deleted = []

        # 🧩 1. Check for modified methods with added lines
        for name, start, end in new_methods:
            if name not in old_method_names:
                newly_added.append(name)
            elif any(ln in added_lines_new for ln in range(start, end + 1)):
                modified.append(name)

        # 🧩 2. Check for modified methods with deleted lines
        for name, start, end in old_methods:
            if any(ln in deleted_lines_old for ln in range(start, end + 1)):
                modified.append(name)

        # 🗑️ 3. Check for deleted test methods
        for name, start, end in old_methods:
            if name not in new_method_names:
                if any(ln in deleted_lines_old for ln in range(start, end + 1)):
                    deleted.append(name)

        # Record results
        all_modified_or_deleted.update(modified)
        all_modified_or_deleted.update(deleted)
        all_newly_added.update(newly_added)

        # Output
        changes = []
        if newly_added:
            changes.append(f"🆕 Newly added: {newly_added}")
        if modified:
            changes.append(f"✏️ Modified: {modified}")
        if deleted:
            changes.append(f"🗑️ Deleted: {deleted}")
        if changes:
            for msg in changes:
                print(f"  {msg}")
        else:
            print("  -> No test methods were modified, added, or deleted")

    print("\n" + "=" * 60)
    print(f"🎯 Total affected test methods: {len(all_modified_or_deleted)}")
    for name in sorted(all_modified_or_deleted):
        print(f" - {name}")
    print(f"🎯 Total newly added test methods: {len(all_newly_added)}")
    for name in sorted(all_newly_added):
        print(f" - {name}")

    # Directory where THIS python file is located
    script_dir = os.path.dirname(os.path.abspath(__file__))
   # ✅ Parent folder for all outputs
    output_parent_dir = os.path.join(script_dir, "GroundTruth_modified_test")
    os.makedirs(output_parent_dir, exist_ok=True)  # Create folder if it doesn't exist

    # Output file path (same directory as this script)
    output_file = os.path.join(
        output_parent_dir,
        f"all_modified_or_deleted_{commit_hash}.txt"
    )


    with open(output_file, "w", encoding="utf-8") as f:
        for item in sorted(all_modified_or_deleted):
            f.write(f"{item}\n")

if __name__ == '__main__':
    main()