import os
import re
from collections import defaultdict
from pathlib import Path
from tree_sitter_languages import get_language, get_parser
from typing import Dict, List, Set
import subprocess
import json

SCRIPT_DIR = Path(__file__).resolve().parent

# ---------------------------
# Initialize Tree-sitter
# ---------------------------
JAVA_LANGUAGE = get_language("java")
parser = get_parser("java")

# ---------------------------
# Mockito methods to ignore
# ---------------------------
MOCKITO_METHODS = {
    "mock",
    "spy",
    "verify",
    "when",
    "doReturn",
    "doThrow",
    "times",
    "any",
    "clearInvocations",
}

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
    except Exception:
        return "unknown"

# ---------------------------
# Map production methods to classes
# ---------------------------
def map_methods_to_classes(
    repo_path: str, module_path: str="",src_dir: str = "src/main/java"
) -> Dict[str, str]:
    method_to_class: Dict[str, str] = {}
    # Build the full path: repo_path / module_path / src_dir
    if module_path:
        src_path = Path(repo_path) / module_path / src_dir
    else:
        src_path = Path(repo_path) / src_dir
    if not src_path.exists():
        return method_to_class

    query = JAVA_LANGUAGE.query(
        """
        (method_declaration name: (identifier) @method_name)
        """
    )

    for java_file in src_path.rglob("*.java"):
        try:
            code = java_file.read_text(encoding="utf-8")
        except Exception:
            continue

        tree = parser.parse(code.encode("utf8"))
        captures = query.captures(tree.root_node)

        for method_node, _ in captures:
            method_name = method_node.text.decode("utf8")

            parent = method_node.parent
            class_name = "UNKNOWN_CLASS"
            while parent:
                if parent.type == "class_declaration":
                    name_node = parent.child_by_field_name("name")
                    if name_node:
                        class_name = name_node.text.decode("utf8")
                    break
                parent = parent.parent

            method_to_class[method_name] = class_name

    return method_to_class

# ---------------------------
# Index all methods in a test file
# ---------------------------
def index_methods(tree):
    """
    Returns: method_name -> method_declaration_node
    """
    method_index = {}

    query = JAVA_LANGUAGE.query(
        """
        (method_declaration
          name: (identifier) @method_name) @method
        """
    )

    captures = query.captures(tree.root_node)

    i = 0
    while i < len(captures):
        method_node, _ = captures[i]
        name_node, _ = captures[i + 1]

        method_name = name_node.text.decode("utf8")
        method_index[method_name] = method_node

        i += 2

    return method_index

# ---------------------------
# Recursively collect called methods
# ---------------------------
def collect_called_methods(
    method_node,
    method_index,
    method_to_class,
    visited: Set[str],
) -> Set[str]:
    called = set()

    call_query = JAVA_LANGUAGE.query(
        """
        (method_invocation name: (identifier) @called_method)
        """
    )

    captures = call_query.captures(method_node)

    for call_node, _ in captures:
        called_name = call_node.text.decode("utf8")

        # Ignore Mockito / test scaffolding
        if called_name in MOCKITO_METHODS:
            continue

        # Production method
        if called_name in method_to_class:
            class_name = method_to_class[called_name]
            called.add(f"{class_name}.{called_name}")

        # Helper method inside test class
        elif called_name in method_index and called_name not in visited:
            visited.add(called_name)
            helper_node = method_index[called_name]
            called |= collect_called_methods(
                helper_node,
                method_index,
                method_to_class,
                visited,
            )

    return called

# ---------------------------
# Extract test methods and their production calls
# ---------------------------
def extract_test_methods_and_calls(
    file_path: Path, method_to_class: Dict[str, str]
) -> Dict[str, Set[str]]:
    try:
        code = file_path.read_text(encoding="utf-8")
    except Exception:
        return {}

    tree = parser.parse(code.encode("utf8"))
    method_index = index_methods(tree)

    test_query = JAVA_LANGUAGE.query(
        """
        (method_declaration
          (modifiers
            (marker_annotation
              name: (identifier) @annotation))
          name: (identifier) @test_method)
        """
    )

    SUPPORTED_TEST_ANNOTATIONS = {"Test", "ParameterizedTest"}
    captures = test_query.captures(tree.root_node)

    results: Dict[str, Set[str]] = {}

    i = 0
    while i < len(captures):
        annotation_node, _ = captures[i]
        method_name_node, _ = captures[i + 1]

        annotation = annotation_node.text.decode("utf8")
        test_method_name = method_name_node.text.decode("utf8")

        if annotation in SUPPORTED_TEST_ANNOTATIONS:
            method_node = method_index.get(test_method_name)
            if not method_node:
                i += 2
                continue

            visited = {test_method_name}
            called = collect_called_methods(
                method_node,
                method_index,
                method_to_class,
                visited,
            )

            results[test_method_name] = called

        i += 2

    return results

# ---------------------------
# Extract class name from file
# ---------------------------
def extract_class_name(file_path: Path) -> str:
    try:
        code = file_path.read_text(encoding="utf-8")
    except Exception:
        return "UNKNOWN_CLASS"

    tree = parser.parse(code.encode("utf8"))
    query = JAVA_LANGUAGE.query(
        """
        (class_declaration name: (identifier) @class_name)
        """
    )

    captures = query.captures(tree.root_node)
    if captures:
        return captures[0][0].text.decode("utf8")

    return "UNKNOWN_CLASS"

# ---------------------------
# Build call graph
# ---------------------------
def build_call_graph(
    repo_path: str, module_path: str = "", test_dir: str = "src/test/java"
) -> Dict[str, List[str]]:
    call_graph: Dict[str, List[str]] = {}
    # Build the full test path: repo_path / module_path / test_dir
    if module_path:
        test_path = Path(repo_path) / module_path / test_dir
    else:
        test_path = Path(repo_path) / test_dir
    if not test_path.exists():
        return call_graph

    method_to_class = map_methods_to_classes(repo_path,module_path)

    for test_file in test_path.rglob("*.java"):
        relative_path = test_file.relative_to(repo_path)
        class_name = extract_class_name(test_file)

        test_methods = extract_test_methods_and_calls(
            test_file, method_to_class
        )

        for test_method, called_methods in test_methods.items():
            test_id = f"{relative_path}::{class_name}.{test_method}"
            for called in called_methods:
                call_graph.setdefault(called, []).append(test_id)

    return call_graph

# ===========================================================================
# C / C++ front-end (used when MAST_LANG=c; the Java path above is unchanged)
# ===========================================================================
C_SOURCE_EXTS = {".c", ".cc", ".cpp", ".cxx"}
C_ALL_EXTS = C_SOURCE_EXTS | {".h", ".hpp", ".hh", ".hxx"}

_C_VENDOR_RE = re.compile(
    r"(^|/)(tests?/unity|unity|googletest[^/]*|googlemock[^/]*|gtest|gmock|"
    r"catch2[^/]*|doctest[^/]*|third[_-]?party|3rdparty|vendor|deps|external|"
    r"extern|contrib|build|cmake|generated|\.git)(/|$)",
    re.I,
)
_C_TEST_DIR_RE = re.compile(
    r"(^|/)(tests?|testing|fuzz(?:ing|ers)?|oss[-_]?fuzz|unittests?|harness|testcases?)(/|$)",
    re.I,
)
_C_TEST_BASE_RE = re.compile(
    r"^(test\d*|test[_-].+|.+[_-]test|.+[_-]unittest|.*fuzz.*|.*harness.*|"
    r".*test|frametest|pngtest|xmltest|unit_tests?)\.(c|cc|cpp|cxx)$",
    re.I,
)
_C_CALL_RE = re.compile(r"\b([A-Za-z_]\w*)\s*\(")
_C_NOT_TEST_NAMES = {"main", "setup", "teardown", "setUp", "tearDown"}
_C_LIBC = {
    "if", "for", "while", "do", "switch", "case", "return", "sizeof", "typedef",
    "printf", "fprintf", "sprintf", "snprintf", "puts", "putchar", "malloc",
    "calloc", "realloc", "free", "memcpy", "memmove", "memset", "memcmp",
    "strlen", "strcmp", "strncmp", "strcpy", "strncpy", "strdup", "strchr",
    "strstr", "abort", "exit", "fopen", "fclose", "fread", "fwrite", "fseek",
    "ftell", "fflush", "assert", "isprint", "isdigit", "isalpha", "toupper",
    "tolower", "atoi", "strtol", "strtoul", "rand", "srand", "time", "qsort",
}


def _c_lang() -> bool:
    """True when the pipeline is asked to analyse C/C++ instead of Java."""
    return os.getenv("MAST_LANG", "java").lower() == "c"


def _env_paths(name: str) -> List[str]:
    raw = os.getenv(name, "")
    if not raw:
        return []
    return [p.strip() for p in re.split(r"[;\n]", raw) if p.strip()]


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return ""


def _c_parsers() -> Dict[str, object]:
    return {"c": get_parser("c"), "cpp": get_parser("cpp")}


def _c_parser_for(path: str, parsers: Dict[str, object]):
    ext = Path(path).suffix.lower()
    return parsers["cpp"] if ext in {".cc", ".cpp", ".cxx", ".hpp", ".hh", ".hxx"} else parsers["c"]


def _c_text(node) -> str:
    return node.text.decode("utf-8", errors="replace")


def _brace_block_end(source: str, open_idx: int) -> int:
    depth = 0
    i = open_idx
    while i < len(source):
        c = source[i]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return len(source) - 1


def _line_at(source: str, idx: int) -> int:
    return source.count("\n", 0, idx) + 1


def _function_name_from_declarator(node) -> str:
    if node is None:
        return ""
    if node.type in ("function_declarator", "pointer_declarator", "reference_declarator",
                     "parenthesized_declarator"):
        decl = node.child_by_field_name("declarator")
        if decl is not None:
            name = _function_name_from_declarator(decl)
            if name:
                return name
    if node.type in ("identifier", "field_identifier", "type_identifier"):
        return _c_text(node)
    names = re.findall(r"([A-Za-z_]\w*)\s*\(", _c_text(node))
    return names[-1] if names else ""


def _type_definition_name(node) -> str:
    """Name declared by a typedef (e.g. ``typedef struct {...} Foo;`` -> Foo)."""
    if node is None:
        return ""
    if node.type in ("type_identifier", "identifier"):
        return _c_text(node)
    for child in node.children:
        name = _type_definition_name(child)
        if name:
            return name
    return ""


def _norm_c_name(raw: str) -> str:
    name = raw.split("::")[-1]
    return re.sub(r"[^A-Za-z0-9_]+", "_", name).strip("_") or "unknown"


# A fuzz *target* in OSS-Fuzz is one harness entry point, not every helper that
# happens to live in a file whose path contains "fuzz".  This mirrors the Java
# side, where only @Test methods are candidate units, not arbitrary helpers.
_C_FUZZ_ENTRY_RE = re.compile(
    r"^(?:llvmfuzzertestoneinput|fuzzertestoneinput|testoneinput|fuzz_target)$",
    re.I,
)


def _c_unit_id(display_path: str, name: str) -> str:
    """Stable harness-qualified identity, the C/C++ analogue of ``Class.method``.

    Java test ids are ``Class.method``; a C fuzz target's "class" is its test /
    harness file.  The separator is ``#`` and dots are sanitised so that the
    original metric/fusion normalisers (which split on ``.`` and ``::``) never
    collapse two different harnesses that share an entry function name such as
    ``LLVMFuzzerTestOneInput``.
    """
    stem = Path(display_path).with_suffix("")
    stem = str(stem).replace("\\", "/")
    stem = re.sub(r"[^A-Za-z0-9_/\-]+", "_", stem).strip("/_")
    return f"{stem or 'unknown'}#{_norm_c_name(name)}"


def _c_test_kind(path: str, source: str = "") -> str:
    low, src = path.lower(), source.lower()
    if ("fuzz" in low or "ossfuzz" in low or "oss-fuzz" in low
            or "llvmfuzzertestoneinput" in src or "fuzz_target" in src):
        return "fuzz"
    if (re.search(r"\b(test|expect|assert)_\w+", source)
            or any(k in source for k in (
                "TEST(", "TEST_F(", "TEST_P(", "ASSERT_", "EXPECT_",
                "CU_ASSERT", "munit_assert", "ck_assert", "cr_assert", "TEST_CASE",
            ))):
        return "test"
    return "helper"


def is_c_test_path(path: str) -> bool:
    return (
        Path(path).suffix.lower() in C_SOURCE_EXTS
        and not _C_VENDOR_RE.search(path.replace("\\", "/"))
        and bool(_C_TEST_DIR_RE.search(path.replace("\\", "/"))
                 or _C_TEST_BASE_RE.match(Path(path).name))
    )


def is_c_prod_path(path: str) -> bool:
    return (
        Path(path).suffix.lower() in C_ALL_EXTS
        and not _C_VENDOR_RE.search(path.replace("\\", "/"))
        and not (_C_TEST_DIR_RE.search(path.replace("\\", "/"))
                 or _C_TEST_BASE_RE.match(Path(path).name))
    )


def parse_c_units(source: str, path: str, parser, kind: str = "helper") -> List[Dict]:
    """Test/fuzz functions and GoogleTest/Catch2 blocks found in one C/C++ file."""
    units: List[Dict] = []
    spans = []

    def add(name, start_idx, end_idx, unit_kind):
        start, end = _line_at(source, start_idx), _line_at(source, end_idx)
        flat = _norm_c_name(name)
        units.append({
            "name": flat,
            # Harness-qualified identity used by all three routes and by GT.
            "unit_id": _c_unit_id(path, flat),
            "path": f"{path}::{flat}",
            "source": source[start_idx:end_idx + 1],
            "start": start, "end": end, "kind": unit_kind,
            "file": path, "class_name": Path(path).stem,
        })
        spans.append((start, end))

    for m in re.finditer(r"\bTEST(?:_F|_P)?\s*\(([^)]*)\)\s*\{", source):
        open_idx = source.find("{", m.start())
        add(m.group(1), m.start(), _brace_block_end(source, open_idx), "test")

    for m in re.finditer(r"\b(TEST_CASE|TEST_CASE_METHOD|SCENARIO)\s*\(([^)]*)\)\s*\{", source):
        quoted = re.search(r'"([^"]+)"', m.group(2))
        name = quoted.group(1) if quoted else m.group(2)
        open_idx = source.find("{", m.start())
        add("TESTCASE_" + _norm_c_name(name), m.start(),
            _brace_block_end(source, open_idx), "test")

    tree = parser.parse(source.encode("utf-8", errors="replace"))
    stack = [tree.root_node]
    while stack:
        node = stack.pop()
        if node.type == "function_definition":
            name = _function_name_from_declarator(node.child_by_field_name("declarator"))
            start, end = node.start_point[0] + 1, node.end_point[0] + 1
            if name and not any(s <= start <= e for s, e in spans):
                low = name.lower()
                unit_kind = "helper"
                # Only real harness entry points are fuzz units.  Previously
                # every function in a *file* with "fuzz" in its path was marked
                # as fuzz, which polluted the candidate pool with helpers.
                if _C_FUZZ_ENTRY_RE.match(name):
                    unit_kind = "fuzz"
                elif "test" in low or "should" in low or "check" in low:
                    unit_kind = "test"
                elif kind == "prod":
                    unit_kind = "prod"
                add(name, node.start_byte, node.end_byte, unit_kind)
        elif node.type == "declaration" and kind == "prod":
            # Public prototype in a header: map the declared symbol to the header.
            decl = node.child_by_field_name("declarator")
            if decl is not None and decl.type == "function_declarator":
                name = _function_name_from_declarator(decl)
                if name:
                    add(name, node.start_byte, node.end_byte, "prod")
        elif kind == "prod" and node.type in (
            "struct_specifier", "union_specifier", "enum_specifier", "class_specifier"
        ):
            name_node = node.child_by_field_name("name")
            if name_node is not None:
                add(_c_text(name_node), node.start_byte, node.end_byte, "prod")
        elif kind == "prod" and node.type == "type_definition":
            name = _type_definition_name(node.child_by_field_name("declarator"))
            if name:
                add(name, node.start_byte, node.end_byte, "prod")
        elif kind == "prod" and node.type in ("preproc_def", "preproc_function_def"):
            name_node = node.child_by_field_name("name")
            name = _c_text(name_node) if name_node is not None else ""
            if not name:
                m = re.match(r"\s*#\s*define\s+([A-Za-z_]\w*)", _c_text(node))
                name = m.group(1) if m else ""
            if name:
                add(name, node.start_byte, node.end_byte, "prod")
        stack.extend(node.children)
    return units


def _is_c_test_unit(unit: Dict) -> bool:
    name = unit["name"]
    if name in _C_NOT_TEST_NAMES:
        return False
    if unit.get("kind") in ("fuzz", "test"):
        return True
    low = name.lower()
    if "test" in low or "should" in low or "fuzz" in low:
        return True
    if re.search(
        r"\b(assert|EXPECT_|ASSERT_|TEST_|REQUIRE|CHECK|ck_assert|munit_assert|"
        r"CU_ASSERT|cr_assert)\w*",
        unit["source"], re.I,
    ):
        return True
    # Helpers are NOT candidate units (Java only takes @Test methods).  Their
    # production calls are still attributed to the owning harness by
    # build_call_graph_c(), which walks helper bodies recursively.
    return False


def _env_test_files(repo: Path) -> List[tuple]:
    """Explicit candidate files from ``MAST_C_TEST_FILES``.

    Each line is either ``<abs-or-rel-path>`` or ``<display-path>\\t<path>``.
    ``display-path`` is what appears in the harness-qualified unit id, so callers
    can keep project-relative names even when files live in a work directory.
    """
    raw = os.getenv("MAST_C_TEST_FILES", "")
    # Windows caps an env var at 32767 chars; large projects use @manifest.
    if raw.startswith("@"):
        try:
            raw = Path(raw[1:]).read_text(encoding="utf-8", errors="replace")
        except Exception:
            raw = ""
    out: List[tuple] = []
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        if "\t" in line:
            disp, path_text = line.split("\t", 1)
            disp, path_text = disp.strip(), path_text.strip()
        else:
            path_text, disp = line, ""
        p = Path(path_text)
        if not p.is_absolute():
            p = repo / p
        if not disp:
            try:
                disp = str(p.relative_to(repo))
            except ValueError:
                disp = str(p)
        out.append((p, disp.replace("\\", "/")))
    return out


def _collect_c_test_units(repo_path: str, test_dirs: List[str] = None,
                          max_units: int = 0, keep_names: Set[str] = None):
    """Return (candidate_units, all_units_in_test_files).

    ``all_units_in_test_files`` also contains helpers/runner functions.  They are
    not candidates (Java only takes @Test methods), but the static route walks
    them to attribute production calls made through harness helpers.
    """
    parsers = _c_parsers()
    repo = Path(repo_path)
    entries: List[tuple] = _env_test_files(repo)
    if not entries:
        explicit = test_dirs if test_dirs is not None else _env_paths("MAST_C_TEST_DIRS")
        if explicit:
            for d in explicit:
                p = Path(d)
                if not p.is_absolute():
                    p = repo / p
                if not p.is_dir():
                    continue
                for q in p.rglob("*"):
                    if q.suffix.lower() not in C_ALL_EXTS:
                        continue
                    try:
                        rel = str(q.relative_to(repo))
                    except ValueError:
                        rel = str(q)
                    entries.append((q, rel.replace("\\", "/")))
        else:
            for q in repo.rglob("*"):
                if q.suffix.lower() not in C_SOURCE_EXTS:
                    continue
                try:
                    rel = str(q.relative_to(repo))
                except ValueError:
                    rel = str(q)
                if is_c_test_path(rel):
                    entries.append((q, rel.replace("\\", "/")))

    all_units: List[Dict] = []
    seen_files = set()
    for f, rel in entries:
        try:
            key = str(f.resolve())
        except Exception:
            key = str(f)
        if key in seen_files:
            continue
        seen_files.add(key)
        src = _read_text(f)
        if not src or len(src) > 400_000:
            continue
        all_units.extend(
            parse_c_units(src, rel, _c_parser_for(str(f), parsers), _c_test_kind(rel, src))
        )

    candidates = [u for u in all_units if _is_c_test_unit(u)]
    candidates.sort(key=lambda u: (0 if u["kind"] == "fuzz" else 1, u["file"], u["start"]))

    # Deduplicate exactly like the Java loader: same file + same span is the
    # same unit.  Crucially we do NOT deduplicate by bare function name: every
    # fuzz target defines LLVMFuzzerTestOneInput, and collapsing on the name was
    # what made all-but-one harness disappear.
    out, seen, used_ids = [], set(), set()
    for u in candidates:
        key = (u["file"], u["name"], u.get("start"))
        if key in seen:
            continue
        seen.add(key)
        uid = u.get("unit_id") or _c_unit_id(u["file"], u["name"])
        if uid in used_ids:
            uid = f"{uid}~{u.get('start', len(used_ids))}"
        used_ids.add(uid)
        u["unit_id"] = uid
        out.append(u)

    if max_units and max_units > 0 and len(out) > max_units:
        keep = keep_names or set()
        raw_prefixes = os.getenv("MAST_KEEP_PREFIXES", "")
        prefixes = [
            p.strip()
            for p in re.split(r"[;\n]", raw_prefixes)
            if p.strip()
        ]
        kept, rest = [], []
        for u in out:
            uid = u.get("unit_id", "")
            wanted = (
                uid in keep
                or u["name"] in keep
                or any(uid.startswith(p + "#") for p in prefixes)
            )
            (kept if wanted else rest).append(u)
        out = kept + rest[: max(0, max_units - len(kept))]
    return out, all_units


def collect_c_test_units(repo_path: str, test_dirs: List[str] = None,
                         max_units: int = 0, keep_names: Set[str] = None) -> List[Dict]:
    """All candidate test/fuzz units in the C/C++ test area.

    Default ``max_units=0`` means no truncation, matching the Java pipeline,
    which takes the whole test suite for every hunk.
    """
    return _collect_c_test_units(
        repo_path, test_dirs=test_dirs, max_units=max_units, keep_names=keep_names
    )[0]


def build_prod_map_c(repo_path: str, prod_files: List[str] = None) -> Dict[str, List[str]]:
    """Production function name -> file stem(s)."""
    parsers = _c_parsers()
    repo = Path(repo_path)
    mapping: Dict[str, List[str]] = defaultdict(list)
    explicit = prod_files if prod_files is not None else _env_paths("MAST_C_PROD_FILES")
    files: List[Path] = []
    if explicit:
        for f in explicit:
            p = Path(f)
            if not p.is_absolute():
                p = repo / p
            if p.is_file() and p.suffix.lower() in C_ALL_EXTS:
                files.append(p)
    else:
        for q in repo.rglob("*"):
            if q.suffix.lower() in C_ALL_EXTS:
                try:
                    rel = str(q.relative_to(repo))
                except ValueError:
                    rel = str(q)
                if is_c_prod_path(rel):
                    files.append(q)
    for f in files:
        src = _read_text(f)
        if not src or len(src) > 500_000:
            continue
        stem = f.stem
        for u in parse_c_units(src, str(f), _c_parser_for(str(f), parsers), "prod"):
            if stem not in mapping[u["name"]]:
                mapping[u["name"]].append(stem)
        if f.suffix.lower() in {".h", ".hh", ".hpp", ".hxx"}:
            for m in re.finditer(r"^\s*#\s*define\s+([A-Za-z_]\w*)", src, re.M):
                name = m.group(1)
                if stem not in mapping[name]:
                    mapping[name].append(stem)
    return dict(mapping)


_C_CALL_SKIP = set(_C_LIBC) | {
    "TEST", "TEST_F", "TEST_P", "TEST_CASE", "TEST_CASE_METHOD", "SCENARIO",
    "CHECK", "REQUIRE", "EXPECT", "ASSERT", "ck_assert", "munit_assert",
    "CU_ASSERT", "cr_assert", "std", "namespace",
}


def build_call_graph_c(units: List[Dict], prod_map: Dict[str, List[str]],
                       all_units: List[Dict] = None) -> Dict[str, List[str]]:
    """``FileStem.function -> [path::unit_id]`` with helper recursion.

    This mirrors the Java static route: calls are followed through helper
    methods declared in the same test file (``collect_called_methods``), and
    production calls are mapped to the production class (here: file stem).
    """
    body_calls: Dict[tuple, Set[str]] = defaultdict(set)
    for u in (all_units or units):
        body_calls[(u["file"], u["name"])].update(_C_CALL_RE.findall(u["source"]))

    def resolve(file: str, name: str, visited: Set[str]) -> Set[tuple]:
        found: Set[tuple] = set()
        for call in body_calls.get((file, name), set()):
            if call in _C_CALL_SKIP:
                continue
            if call in prod_map:
                for stem in prod_map[call]:
                    found.add((stem, call))
            elif call in visited:
                continue
            elif (file, call) in body_calls:
                visited.add(call)
                found |= resolve(file, call, visited)
        return found

    graph: Dict[str, Set[str]] = defaultdict(set)
    for u in units:
        for stem, call in resolve(u["file"], u["name"], {u["name"]}):
            graph[f"{stem}.{call}"].add(f"{u['file']}::{u['unit_id']}")
    return {k: sorted(v) for k, v in sorted(graph.items())}


def _work_key(repo_path: str) -> str:
    return os.getenv("MAST_WORK_KEY") or get_current_git_commit(repo_path)


def generate_call_graph_c(repo_path: str, module_path: str = "",
                          test_dir: str = "") -> Dict[str, List[str]]:
    key = _work_key(repo_path)
    keep = set()
    gt_env = os.getenv("MAST_KEEP_NAMES", "")
    if gt_env:
        keep = {n.strip() for n in gt_env.split(",") if n.strip()}
    units, all_units = _collect_c_test_units(
        repo_path,
        max_units=int(os.getenv("MAST_C_MAX_TESTS", "0") or 0),
        keep_names=keep,
    )
    prod_map = build_prod_map_c(repo_path)
    graph = build_call_graph_c(units, prod_map, all_units=all_units)

    output_path = SCRIPT_DIR / f"call_graph_{key}.json"
    if output_path.exists() and os.getenv("MAST_FORCE_REBUILD") != "1":
        print(f"ℹ️  Call graph already exists: {output_path}. Skipping save.")
    else:
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(graph, f, indent=2, ensure_ascii=False)
        print(f"💾 Saved call graph to {output_path}")
    return graph


# ---------------------------
# Public API
# ---------------------------
def generate_call_graph(
    repo_path: str,
    module_path: str = "",
    test_dir: str = "src/test/java",
) -> Dict[str, List[str]]:
    """
    Generate call graph for a repository.
    If a file with the same name already exists, it will not be overwritten.
    """
    if _c_lang():
        return generate_call_graph_c(repo_path, module_path, test_dir)
    commit_hash = get_current_git_commit(repo_path)
    call_graph = build_call_graph(repo_path, module_path, test_dir)


    output_path = SCRIPT_DIR / f"call_graph_{commit_hash}.json"

    if output_path.exists():
        print(
            f"ℹ️  Call graph already exists: {output_path}. Skipping save."
        )
    else:
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(call_graph, f, indent=2)
        print(f"💾 Saved call graph to {output_path}")

    return call_graph

# ---------------------------
# Main
# ---------------------------
if __name__ == "__main__":
    REPO_PATH = "" # only when running this file alone, otherwise repo dir inherited from batch_main.py
    MODULE_PATH = ""  # Change this to your module name (or "" for root)

    call_graph = generate_call_graph(REPO_PATH, MODULE_PATH)

    sorted_methods = sorted(
        call_graph.items(), key=lambda x: len(x[1]), reverse=True
    )

    for method, tests in sorted_methods[:20]:
        print(f"{method} (called by {len(tests)} tests)")