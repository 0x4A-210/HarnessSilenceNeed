import json

def load_call_graph(filename: str):
    with open(filename, "r") as f:
        return json.load(f)

def find_matching_tests(changed_items, call_graph, include_path=True):
    """
    changed_items: list of dicts like:
        [{"class": "DumpArchiveProcessor", "method": "publishDirectly"},
         {"class": "DumpArchiveListener", "method": None},
         {"class": None, "method": "publishDirectly"}]

    call_graph: dict of "ClassName.method" -> [tests...]
    include_path: whether to include full file path in test names
    """
    results = {}

    for item in changed_items:
        class_name = item.get("class")
        method_name = item.get("method")
        matches = []

        for key, tests in call_graph.items():
            key_parts = key.split(".")
            key_class = key_parts[0]
            key_method = key_parts[1] if len(key_parts) > 1 else None

            # Case 1: class + method
            if class_name and method_name:
                if key_class == class_name and key_method == method_name:
                    matches.extend(tests)

            # Case 2: class only
            elif class_name and not method_name:
                if key_class == class_name:
                    matches.extend(tests)

            # Case 3: method only
            elif not class_name and method_name:
                if key_method == method_name:
                    matches.extend(tests)

        # Optionally strip paths
        if not include_path:
            matches = [
                test.split("::")[-1]  # keep only TestClass.testMethod
                for test in matches
            ]

        results[f"{class_name or ''}.{method_name or ''}".strip(".")] = list(set(matches))

    return results


if __name__ == "__main__":
    # Load your call graph
    call_graph = load_call_graph("call_graph_<commit_id>.json") # when testing the file along, inpuy the callgraph manually

    # Example changed items
    changed = [
        {"class": None, "method": "sendRetentionRequest"}   # class only
    ]

    # Full test paths
    results_with_path = find_matching_tests(changed, call_graph, include_path=True)

    # Only class + method (no file paths)
    results_no_path = find_matching_tests(changed, call_graph, include_path=False)

    print("=== WITH PATHS ===")
    for changed_item, tests in results_with_path.items():
        print(f"🔹 {changed_item}:")
        if tests:
            for t in tests:
                print(f"   → {t}")
        else:
            print("   ❌ No tests found")

    print("\n=== NO PATHS ===")
    for changed_item, tests in results_no_path.items():
        print(f"🔹 {changed_item}: {tests if tests else '❌ No tests found'}")
