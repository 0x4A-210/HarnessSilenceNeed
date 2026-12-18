import os
import re
from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_community.document_loaders import DirectoryLoader, TextLoader
from langchain_core.output_parsers import StrOutputParser
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pathlib import Path
from lexical_analysis.build_bm25_index import parse_tests_from_file,build_bm25_index
########################################
from llm_loader import llm
llm

# ============================================================================
# HELPER: Remove Java comments (MORE CAREFUL - preserves strings)
# ============================================================================
def remove_java_comments(content: str) -> str:
    """
    Strip Java comments while preserving string literals.
    This is more careful than simple regex to avoid breaking code in strings.
    """
    result = []
    i = 0
    in_string = False
    in_char = False
    escape_next = False
    
    while i < len(content):
        char = content[i]
        
        # Handle escape sequences in strings/chars
        if escape_next:
            result.append(char)
            escape_next = False
            i += 1
            continue
        
        if char == '\\':
            escape_next = True
            result.append(char)
            i += 1
            continue
        
        # Toggle string/char state
        if char == '"' and not in_char:
            in_string = not in_string
            result.append(char)
            i += 1
            continue
        
        if char == "'" and not in_string:
            in_char = not in_char
            result.append(char)
            i += 1
            continue
        
        # Only remove comments when NOT in string or char
        if not in_string and not in_char:
            # Single-line comment
            if char == '/' and i + 1 < len(content) and content[i + 1] == '/':
                # Skip until end of line
                while i < len(content) and content[i] != '\n':
                    i += 1
                continue
            
            # Multi-line comment
            if char == '/' and i + 1 < len(content) and content[i + 1] == '*':
                i += 2
                while i < len(content) - 1:
                    if content[i] == '*' and content[i + 1] == '/':
                        i += 2
                        break
                    i += 1
                continue
        
        result.append(char)
        i += 1
    
    return ''.join(result)

# ============================================================================
# HELPER: Normalize content for deduplication
# ============================================================================
def normalize_test_content(content: str) -> str:
    """Normalize whitespace for comparison."""
    if not content:
        return ""
    normalized = re.sub(r'\s+', ' ', content.strip())
    return normalized

# ============================================================================
# HELPER: Validate a test method
# ============================================================================
def is_valid_test_method(content: str) -> bool:
    """Check if content is a valid test method."""
    if not content.strip():
        return False
    
    # Must have test annotation
    has_annotation = any(ann in content for ann in ['@Test', '@ParameterizedTest', '@RepeatedTest'])
    if not has_annotation:
        return False
    
    # Must have method structure
    has_void = re.search(r'\bvoid\s+\w+\s*\(', content)
    has_braces = '{' in content and '}' in content
    
    # Check brace balance
    brace_count = content.count('{') - content.count('}')
    
    return bool(has_void) and has_braces and brace_count == 0

# ============================================================================
# CORE: Extract test methods (MORE FLEXIBLE PATTERN)
# ============================================================================
def extract_test_methods(content: str, debug: bool = False) -> list[str]:
    """
    Extract test methods using a simpler, more robust approach.
    """
    content = remove_java_comments(content)
    test_methods = []
    
    if debug:
        print(f"  [DEBUG] Content length: {len(content)}")
        print(f"  [DEBUG] @Test count: {content.count('@Test')}")
        print(f"  [DEBUG] @ParameterizedTest count: {content.count('@ParameterizedTest')}")
    
    # Find ALL test annotation positions
    test_annotations = ['@Test', '@ParameterizedTest', '@RepeatedTest']
    annotation_positions = []
    
    for ann in test_annotations:
        for match in re.finditer(re.escape(ann), content):
            annotation_positions.append((match.start(), match.group()))
    
    # Sort by position
    annotation_positions.sort(key=lambda x: x[0])
    
    if debug:
        print(f"  [DEBUG] Total annotation positions found: {len(annotation_positions)}")
        for pos, ann in annotation_positions[:5]:  # Show first 5
            snippet = content[max(0,pos-20):pos+50].replace('\n', '\\n')
            print(f"    [DEBUG] {ann} at {pos}: {snippet}...")
    
    # For each annotation, extract the complete method
    for ann_start, ann_text in annotation_positions:
        if debug:
            print(f"\n  [DEBUG] Processing {ann_text} at position {ann_start}")
        
        # Find the method signature AFTER this annotation
        # Look for: void methodName(...) { 
        rest = content[ann_start:]
        
        # Simple pattern: find void + method name + params + {
        method_sig_pattern = re.compile(
            r'void\s+(\w+)\s*\([^)]*\)\s*(?:throws\s+[\w,\s]+)?\s*\{',
            re.MULTILINE
        )
        
        sig_match = method_sig_pattern.search(rest)
        
        if not sig_match:
            if debug:
                print(f"    [DEBUG] ⚠ No method signature found after {ann_text}")
                snippet = rest[:300].replace('\n', '\\n')
                print(f"    [DEBUG] Content after annotation: {snippet}...")
            continue
        
        if debug:
            print(f"    [DEBUG] ✓ Found method signature: {sig_match.group(1)}")
        
        # Find opening brace position (relative to rest)
        brace_pos = sig_match.end() - 1
        brace_count = 1
        i = brace_pos + 1
        
        # Balance braces to find method end
        while i < len(rest) and brace_count > 0:
            char = rest[i]
            if char == '{':
                brace_count += 1
            elif char == '}':
                brace_count -= 1
            i += 1
        
        if brace_count == 0:
            # Extract from annotation start to method end
            full_method = rest[:i].strip()
            
            if debug:
                print(f"    [DEBUG] ✓ Braces balanced, extracted {len(full_method)} chars")
            
            if is_valid_test_method(full_method):
                test_methods.append(full_method)
                if debug:
                    print(f"    [DEBUG] ✓ Method added to results")
            else:
                if debug:
                    print(f"    [DEBUG] ⚠ Method failed validation")
                    # Show why
                    if not any(ann in full_method for ann in test_annotations):
                        print(f"      [DEBUG] Reason: No test annotation in extracted content")
                    if not re.search(r'\bvoid\s+\w+\s*\(', full_method):
                        print(f"      [DEBUG] Reason: No void method signature")
                    brace_diff = full_method.count('{') - full_method.count('}')
                    if brace_diff != 0:
                        print(f"      [DEBUG] Reason: Unbalanced braces ({brace_diff})")
        else:
            if debug:
                print(f"    [DEBUG] ⚠ Unbalanced braces (remaining: {brace_count})")
    
    if debug:
        print(f"\n  [DEBUG] Total methods extracted: {len(test_methods)}")
    
    return test_methods
# ============================================================================
# C / C++ test discovery (MAST_LANG=c); Java path below is unchanged
# ============================================================================
def _find_c_test_cases(path_to_directory, glob_pattern_in_directory, debug=False):
    """Discover C/C++ test functions / fuzz harnesses and write tests_tmp.txt."""
    from static_analysis.tree import collect_c_test_units, _C_CALL_RE

    root = Path(path_to_directory)
    if not root.exists():
        print(f"Error: Path doesn't exist: {root}")
        return [], 0

    keep = set()
    gt_env = os.getenv("MAST_KEEP_NAMES", "")
    if gt_env:
        keep = {n.strip() for n in gt_env.split(",") if n.strip()}
    units = collect_c_test_units(
        str(root),
        # 0 = whole suite, matching the Java pipeline (no candidate cap).
        max_units=int(os.getenv("MAST_C_MAX_TESTS", "0") or 0),
        keep_names=keep,
    )

    skip_calls = {"if", "for", "while", "switch", "return", "sizeof", "assert",
                  "printf", "TEST", "REQUIRE", "CHECK"}
    docs = []
    for u in units:
        calls = [c for c in sorted(set(_C_CALL_RE.findall(u["source"]))) if c not in skip_calls][:80]
        # The identity is harness-qualified (file#function).  It must be used by
        # all three routes and by GT, otherwise N harnesses that all export
        # LLVMFuzzerTestOneInput collapse into one indistinguishable candidate.
        uid = u.get("unit_id") or u["name"]
        content = (
            f"// MAST_TEST_NAME: {uid}\n"
            f"// TEST_FILE: {u['file']}\n"
            f"// CALLS: {' '.join(calls)}\n"
            f"{u['source'].strip()}"
        )
        docs.append(Document(
            page_content=content,
            metadata={
                "source": u["file"],
                "source_file": u["file"],
                "test_method": True,
                "test_name": uid,
                "unit_id": uid,
                "body": u["source"],
            },
        ))

    with open("tests_tmp.txt", "w", encoding="utf-8") as f:
        for doc in docs:
            f.write(doc.page_content)
            f.write("\n----------------------------------------\n")

    print(f"\n✓ Total detected test cases: {len(docs)}")
    if debug:
        for d in docs:
            print(f"  [DEBUG] {d.metadata.get('test_name')} <- {d.metadata.get('source')}")
    return docs, len(docs)


# ============================================================================
# MAIN: Find test cases with debug option
# ============================================================================
def find_test_cases(path_to_directory: Path, glob_pattern_in_directory: str, debug: bool = False) -> tuple[list[Document], int]:
    """
    Load Java test files and extract individual test methods.
    Set debug=True to see what's being found/skipped.

    When MAST_LANG=c, discover C/C++ test functions / fuzz harnesses instead.
    """
    if os.getenv("MAST_LANG", "java").lower() == "c":
        return _find_c_test_cases(path_to_directory, glob_pattern_in_directory, debug)
    if not os.path.exists(path_to_directory): 
        print(f"Error: Path doesn't exist: {path_to_directory}")
        return [], 0

    loader = DirectoryLoader(
        path_to_directory, 
        glob=glob_pattern_in_directory, 
        show_progress=True, 
        loader_cls=TextLoader, 
        loader_kwargs={'encoding': 'utf-8'}
    ) 
    docs = loader.load()
    
    if not docs:
        print(f"Warning: No files loaded with pattern {glob_pattern_in_directory}")
        return [], 0

    if debug:
        print(f"\n[DEBUG] Loaded {len(docs)} files")
    
    extracted_tests = []
    
    for doc in docs:
        content = doc.page_content
        file_path = doc.metadata.get('source', 'unknown')
        
        if debug:
            print(f"\n[DEBUG] Processing: {file_path}")
            print(f"[DEBUG] File size: {len(content)} chars")
        
        test_methods = extract_test_methods(content, debug=debug)
        
        if debug and test_methods:
            print(f"[DEBUG] ✓ Found {len(test_methods)} tests in {file_path}")
        elif debug:
            print(f"[DEBUG] ✗ No tests found in {file_path}")
        
        for method_content in test_methods:
            if method_content.strip():
                test_doc = Document(
                    page_content=method_content.strip(),
                    metadata={
                        **(doc.metadata if hasattr(doc, 'metadata') else {}),
                        'test_method': True,
                        'source_file': file_path
                    }
                )
                extracted_tests.append(test_doc)
    
    # Deduplicate
    unique_tests = []
    seen_normalized = set()
    
    for test in extracted_tests:
        normalized = normalize_test_content(test.page_content)
        dedup_key = f"{test.metadata.get('source_file', '')}::{normalized}"
        
        if normalized and dedup_key not in seen_normalized:
            if is_valid_test_method(test.page_content):
                unique_tests.append(test)
                seen_normalized.add(dedup_key)

    print(f"\n✓ Total detected test cases: {len(unique_tests)}")
    
    # Write to temp file
    with open("tests_tmp.txt", "w", encoding="utf-8") as f:
        for idx, doc in enumerate(unique_tests):
            #f.write(f"=== TEST {idx+1} [Source: {doc.metadata.get('source_file', 'unknown')}] ===\n")
            f.write(doc.page_content)
            f.write("\n----------------------------------------\n")
    
    return unique_tests, len(unique_tests)

def summarise_test_cases(test_cases: list) -> list:

    # load prompt from file (C/C++ variant when MAST_LANG=c)
    prompt_path = Path("prompts/test_summarizer.txt")
    if os.getenv("MAST_LANG", "java").lower() == "c":
        alt = Path("prompts_c/test_summarizer.txt")
        if alt.exists():
            prompt_path = alt
    if not prompt_path.exists():
        raise FileNotFoundError(f"Prompt file not found: {prompt_path}")

    with open(prompt_path, "r", encoding="utf-8", errors="replace") as f:
        summarizer_prompt = f.read()
    
    # set up summarisation chain
    chain = ({"prompt": lambda x: x} | ChatPromptTemplate.from_template("{prompt}") | llm | StrOutputParser())
    total = len(test_cases)
    try:
        max_chars = int(os.getenv("MAST_SUMMARY_MAX_CHARS", "20000") or 0)
    except ValueError:
        max_chars = 20000
    for idx, test in enumerate(test_cases, start=1):
        percent = (idx / total) * 100
        # Whole-suite C/C++ runs can have hundreds of units per sample; do not
        # dump every body into the log.
        preview = str(test.page_content).splitlines()[0][:100] if test.page_content else ""
        print(f"Test {idx}/{total} ({percent:.1f}%): {preview}")
        body = test.page_content
        if max_chars > 0:
            body = body[:max_chars]
        prompt = f"Make a short description of this test case:\n\n{body}\n\n{summarizer_prompt}"
        summarised_test_case = chain.invoke(prompt)
        test.page_content = summarised_test_case

    return test_cases
    
def find_and_summarise_test_cases(path_to_directory: Path, glob_pattern_in_directory: str, commit_id: str=""):

    #Check if there is summarized txt with commit id file exists already
    if commit_id:
        filename = f"summaries_of_test_cases_{commit_id}.txt"
    else:
        filename = "summaries_of_test_cases.txt"
    filepath = Path("Test_Summaries") / filename
    if commit_id and filepath.exists():
        print(f"⚠️ File already exists: {filepath}, skipping generation.")
        return filepath

    # Step 1: Find tests
    test_cases, _ = find_test_cases(path_to_directory, glob_pattern_in_directory)
    
    # TO CHECK: need to prove this right when processing unseen commit
    print("Parsing tests file")
    test_corpus = parse_tests_from_file("tests_tmp.txt")
    build_bm25_index(test_corpus=test_corpus, repo_path=path_to_directory)
    print("Parsing tests file finished")


    summarised_test_cases = summarise_test_cases(test_cases)

    
    with open(filepath, "w", encoding="utf-8") as file:
        for test_case in summarised_test_cases:
            file.write(test_case.page_content + "\n###\n")

if __name__ == "__main__":
    glob_pattern_test = "src/test/**/*.java"
    repository_directory = ""
    find_and_summarise_test_cases(repository_directory, glob_pattern_test)