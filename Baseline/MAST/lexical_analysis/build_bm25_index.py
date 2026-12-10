import os
import pickle
import subprocess
import string
import re
from pathlib import Path
from typing import List, Dict

from rank_bm25 import BM25Okapi, BM25Plus

# ---------------------------
# Anchor paths to script dir
# ---------------------------
SCRIPT_DIR = Path(__file__).resolve().parent

# ---------------------------
# Git commit helper
# ---------------------------
def get_current_git_commit(repo_path: str = ".") -> str:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=repo_path,
            capture_output=True,
            text=True,
            check=True,
        )
        return result.stdout.strip()
    except Exception as e:
        print(f"⚠️  Could not get Git commit: {e}")
        return "unknown"

# ---------------------------
# Parse tests from file
# ---------------------------
def parse_tests_from_file(filepath: str) -> List[Dict[str, str]]:
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    test_snippets = content.split("\n----------------------------------------\n")
    test_corpus = []

    for snippet in test_snippets:
        snippet = snippet.strip()
        if not snippet:
            continue

        # Extract method name. The C/C++ front-end writes an explicit marker,
        # which takes precedence; Java snippets fall back to the void signature.
        marker = re.search(r"//\s*MAST_TEST_NAME:\s*(\S+)", snippet)
        if marker:
            method_name = marker.group(1)
        else:
            method_match = re.search(r"void\s+(\w+)\s*\(", snippet)
            method_name = method_match.group(1) if method_match else "unknown_method"

        # Extract @DisplayName
        display_match = re.search(r'@DisplayName\("([^"]+)"\)', snippet)
        if display_match:
            snippet = f"{display_match.group(1)} {snippet}"

        test_corpus.append(
            {
                "test_name": method_name,
                "content": snippet,
            }
        )

    return test_corpus

# ---------------------------
# Build BM25 index (public API)
# ---------------------------
def build_bm25_index(
    test_corpus: List[Dict[str, str]],
    repo_path: str,
    output_dir_name: str = "bm25_index",
) -> Path:
    """
    Build a BM25 index.
    The index is saved under the script directory with commit hash suffix.
    If the index already exists, it will NOT be rebuilt.
    """
    # MAST_WORK_KEY lets dataset runs index per sample without a git repo.
    commit_hash = os.getenv("MAST_WORK_KEY") or get_current_git_commit(repo_path)

    output_dir = SCRIPT_DIR / f"{output_dir_name}_{commit_hash}"
    model_path = output_dir / "bm25_model.pkl"
    names_path = output_dir / "test_names.pkl"

    if output_dir.exists():
        print(
            f"ℹ️  BM25 index already exists for commit {commit_hash}: "
            f"{output_dir}. Skipping build."
        )
        return output_dir

    output_dir.mkdir(parents=True, exist_ok=True)

    def preprocess(text: str):
        # 1. Handle test-prefixed identifiers only
        #    testABC → test ABC
        text = re.sub(
            r'\b(test)([A-Z][A-Za-z0-9_]*)',
            r'\1 \2',
            text,
            flags=re.IGNORECASE
        )

        # 2. Split on dots (important for method access)
        text = text.replace('.', ' ')

        # 3. Lowercase
        text = text.lower()

        # 4. Remove punctuation (after dot handling)
        text = re.sub(r'[^\w\s]', ' ', text)

        # 5. Tokenize
        return text.split()


    documents = []
    test_names = []

    for item in test_corpus:
        documents.append(preprocess(item["content"]))
        test_names.append(item["test_name"])

    # BM25Okapi's IDF turns negative on tiny C/C++ harness corpora, which
    # pushes every match below any positive threshold. BM25Plus is the same
    # BM25 family but with non-negative IDF. Java keeps BM25Okapi unchanged.
    variant = os.getenv("MAST_BM25_VARIANT", "").lower()
    use_plus = variant == "plus" or (
        variant != "okapi"
        and os.getenv("MAST_LANG", "java").lower() == "c"
        and len(documents) < 50
    )
    bm25 = BM25Plus(documents) if use_plus else BM25Okapi(documents)

    with open(model_path, "wb") as f:
        pickle.dump(bm25, f)

    with open(names_path, "wb") as f:
        pickle.dump(test_names, f)

    print(f"✅ BM25 index saved to {output_dir}")

    return output_dir

# ---------------------------
# CLI entry point
# ---------------------------
if __name__ == "__main__":
    TEST_FILE = "../tests_tmp.txt"
    REPO_PATH = "" #only when running this file alone, otherwise repo dir is inherited from batch_main.py

    corpus = parse_tests_from_file(TEST_FILE)
    build_bm25_index(
        test_corpus=corpus,
        repo_path=REPO_PATH,
    )
