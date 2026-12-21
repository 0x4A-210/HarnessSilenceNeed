from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from llm_loader import llm
#########################################
import os
from pathlib import Path
import statistics
import json

def _parse_json_response(raw: str) -> dict:
    """Parse a JSON object from an LLM reply (tolerates fences and prose)."""
    text = (raw or "").strip()
    if text.startswith("```json"):
        text = text[7:]
    if text.startswith("```"):
        text = text[3:]
    if text.endswith("```"):
        text = text[:-3]
    text = text.strip()
    try:
        # qwen sometimes emits raw control characters inside strings.
        return json.loads(text, strict=False)
    except json.JSONDecodeError:
        m = re.search(r"\{[\s\S]*\}", text)
        if not m:
            raise
        return json.loads(m.group(0), strict=False)


def _as_bool(value) -> bool:
    if isinstance(value, str):
        return value.strip().lower() == "true"
    return bool(value)


def _clip(text, env_name: str = "MAST_LLM_INPUT_MAX_CHARS",
          default: int = 20000) -> str:
    """Cap one LLM input field to stay inside provider context limits.

    Whole-suite C/C++ runs can produce very large hunks / test bodies.  This is
    input-level truncation only; the candidate pool itself is never truncated.
    """
    try:
        limit = int(os.getenv(env_name, str(default)) or default)
    except ValueError:
        limit = default
    s = str(text)
    if limit <= 0 or len(s) <= limit:
        return s
    return s[:limit] + "\n...[truncated by MAST]"


def load_prompt_template(file_path: str) -> str:
    """Load prompt template from a .txt file.

    When MAST_LANG=c and a language-level C/C++ counterpart exists under
    prompts_c/, use it. Java behaviour is unchanged (the file is used as-is).
    """
    path = Path(file_path)
    if os.getenv("MAST_LANG", "java").lower() == "c" and path.parent.name == "prompts":
        alt = path.parent.with_name("prompts_c") / path.name
        if alt.exists():
            path = alt
    if not path.exists():
        raise FileNotFoundError(f"Prompt file not found: {file_path}")
    with open(path, "r", encoding="utf-8") as f:
        return f.read().strip()
#########################################

class PreAnalysisAgent:
    def __init__(self):
        prompt_text = load_prompt_template("prompts/pre_analysis_agent.txt")
        prompt = ChatPromptTemplate.from_template(prompt_text)
        self.chain = prompt | llm | StrOutputParser()

    def decide(self, user_input: str, file_content: str) -> str:
        # Get LLM response
        response = self.chain.invoke({
            "user_input": user_input,
            "file_content": file_content
        })
            
        # Parse JSON response
        response_clean = response.strip()
        if response_clean.startswith("```json"):
            response_clean = response_clean[7:]  # Remove ```json
        if response_clean.startswith("```"):
            response_clean = response_clean[3:]  # Remove ```
        if response_clean.endswith("```"):
            response_clean = response_clean[:-3]  # Remove trailing ```
            
        result = json.loads(response_clean)
            
        # Validate and normalize decision
        decision = result.get("decision", "unknown")
        if decision not in ["test_maintenance", "unknown"]:
            decision = "unknown"
            
        return {
            "decision": decision,
            "changed_source_class": str(result.get("changed_source_class", [])),
            "changed_source_method": str(result.get("changed_source_method", []))
        }
#########################################
class TestMaintenanceAgent:

    def __init__(self):
        prompt_text = load_prompt_template("prompts/test_maintenance_agent.txt")
        self.prompt = ChatPromptTemplate.from_template(prompt_text)
        self.chain = self.prompt| llm | StrOutputParser()

    #def analyze(self, code_change: str, file_content: str) -> dict:
    def analyze(self, code_change: str) -> dict:
        import json

        raw = self.chain.invoke({
            "code_change": _clip(code_change, "MAST_HUNK_MAX_CHARS", 20000)
        })

        try:
            result = _parse_json_response(raw)
            # Ensure keys exist and normalise the boolean gate.
            result["needs_update"] = _as_bool(result.get("needs_update", False))
            result.setdefault("maintenance_reason", "No reason provided.")
            result.setdefault("code_summary", "No update needed.")
            return result
        except json.JSONDecodeError:
            # Fallback
            return {
                "needs_update": False,
                "maintenance_reason": f"Failed to parse LLM output: {raw}",
                "code_summary": code_change[:100]
            }
#########################################
class RAGLocalizationAgent:
    def __init__(self, rag_system):
        self.rag = rag_system
        prompt_text = load_prompt_template("prompts/test_localization_agent.txt")
        self.prompt = ChatPromptTemplate.from_template(prompt_text)
        self.chain = self.prompt | llm | StrOutputParser()

    def localize(self, context: str) -> str:
        # LangChain 0.3 retrievers expose invoke(); keep the legacy call as fallback.
        try:
            compressed_docs = self.rag.invoke(context)
        except Exception:
            compressed_docs = self.rag.get_relevant_documents(context)

        def similarity(doc) -> float:
            metadata = getattr(doc, "metadata", {}) or {}
            if "query_similarity_score" in metadata:
                return float(metadata["query_similarity_score"])
            state = getattr(doc, "state", None)
            if isinstance(state, dict) and "query_similarity_score" in state:
                return float(state["query_similarity_score"])
            return 0.0

        scores = [similarity(d) for d in compressed_docs]
        if not scores:
            final_list = []
        elif len(scores) == 1:
            final_list = list(compressed_docs)
        else:
            mean = statistics.mean(scores)
            stdev = statistics.stdev(scores)
            final_list = [
                d for d, s in zip(compressed_docs, scores) if s > mean + 0.25 * stdev
            ]
            if not final_list:
                final_list = [max(zip(compressed_docs, scores), key=lambda x: x[1])[0]]
        for d, s in zip(compressed_docs, scores):
            print("RAG score:", s)

        # Cap RAG context: whole-suite retrieval can return many large docs.
        try:
            total_limit = int(os.getenv("MAST_RAG_CONTEXT_MAX_CHARS", "20000"))
            per_doc = int(os.getenv("MAST_RAG_DOC_MAX_CHARS", "4000"))
        except ValueError:
            total_limit, per_doc = 20000, 4000
        parts, used = [], 0
        for d in final_list:
            text = str(d.page_content)[:per_doc]
            if total_limit > 0 and used + len(text) > total_limit:
                break
            parts.append(text)
            used += len(text)
        found_tests = "\n".join(parts)
        response = self.chain.invoke({"rag_results": found_tests})
        return response
###################################
#Static Analysis
###################################

import json
from pathlib import Path
import ast
from static_analysis.tree_retriever import load_call_graph, find_matching_tests

class StaticAnalysisAgent:
    def analyze(self, commit_hash: str, changed_source_class: str, changed_source_method: str):
        """
        Perform static analysis using a precomputed call graph.
        
        Args:
            commit_hash: Git commit hash to locate the correct call graph
            changed_source_class: String representation of a list (e.g., "['MyClass']")
            changed_source_method: String representation of a list (e.g., "['my_method']")
        
        Returns:
            dict with keys:
                - static_analysis_tests: list of test names (e.g., ["TestFoo.test_bar"])
                - static_analysis_result: descriptive message
        """
        call_graph_path = Path(f"./static_analysis/call_graph_{commit_hash}.json")
        print("Call graph path:", call_graph_path)

        if not call_graph_path.exists():
            return {
                "static_analysis_tests": [],
                "static_analysis_result": f"Static Analysis: Call graph not available for commit {commit_hash}."
            }

        with open(call_graph_path, 'r', encoding='utf-8', errors='replace') as f:
            call_graph = json.load(f)

        # Parse changed items
        try:
            classes = ast.literal_eval(changed_source_class)
            methods = ast.literal_eval(changed_source_method)
        except (ValueError, SyntaxError) as e:
            print(f"⚠️ Failed to parse changed items: {e}")
            return {
                "static_analysis_tests": [],
                "static_analysis_result": "Static Analysis: Invalid format for changed class/method."
            }

        if not classes or not methods:
            return {
                "static_analysis_tests": [],
                "static_analysis_result": "Static Analysis: No class or method identified for analysis."
            }

        # Assume one class for all methods (as per your note)
        changed_items = [{"class": classes[0], "method": method} for method in methods]

        # Find matching tests
        results = find_matching_tests(
            changed_items=changed_items,
            call_graph=call_graph,
            include_path=False
        )

        all_tests = []
        for test_list in results.values():
            all_tests.extend(test_list)
        all_tests = list(set(all_tests))  # deduplicate

        result_msg = (
            f"Static Analysis (Tree-sitter): {len(all_tests)} test(s) found "
            f"for class '{classes[0]}'"
        )

        return {
            "static_analysis_tests": all_tests,
            "static_analysis_result": result_msg
        }
###################################
#Lexical Analysis
###################################
# agents.py

import os
from pathlib import Path
from rank_bm25 import BM25Okapi
import pickle
import string
from typing import List, Dict, Any

class BM25LexicalAgent:
    def __init__(self, index_dir: str = "./lexical_analysis/bm25_index"):
        """
        Initialize BM25 agent with pre-built index.
        Assumes you have precomputed:
          - bm25_model.pkl: pickled BM25 model
          - test_names.pkl: list of test names in same order as model corpus
        """
        self.index_dir = Path(index_dir)
        self.bm25 = None
        self.test_names = []
        self.avg_doc_len = 0  # optional: for adaptive thresholds
        self._load_index()

    def _load_index(self):
        model_path = self.index_dir / "bm25_model.pkl"
        names_path = self.index_dir / "test_names.pkl"

        if not model_path.exists() or not names_path.exists():
            raise FileNotFoundError(
                f"BM25 index files not found in {self.index_dir}. "
                "Please run preprocessing to build the index."
            )

        with open(model_path, "rb") as f:
            self.bm25 = pickle.load(f)
        with open(names_path, "rb") as f:
            self.test_names = pickle.load(f)
        # Optional: compute average document length for smarter thresholds
        if hasattr(self.bm25, 'doc_len'):
            self.avg_doc_len = sum(self.bm25.doc_len) / len(self.bm25.doc_len)

    import re
    import string
    @staticmethod
    def _preprocess(text: str):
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


    def retrieve(self, query: str, top_k: int = 20, min_score: float = 1.0) -> List[str]:
        """
        Retrieve tests with BM25 score >= min_score (up to top_k max).
        
        Typical BM25 score ranges:
          - 0.0 to 1.0: very weak match
          - 1.0 to 5.0: moderate match
          - 5.0 to 20+: strong match (depends on corpus size & query)
        
        Args:
            query: Natural language or code snippet to match against test corpus
            top_k: Number of tests to return
        
        Returns:
            List of test names (e.g., ["TestUser.test_create", ...])
        """
        if self.bm25 is None:
            return []

        tokenized_query = self._preprocess(query)
        scores = self.bm25.get_scores(tokenized_query)

        # Get indices of docs with score >= threshold
        qualifying_indices = [
            i for i, score in enumerate(scores) 
            if score >= min_score
        ]
        
        # Sort by score (descending) and respect top_k cap
        qualifying_indices.sort(key=lambda i: scores[i], reverse=True)
        result_indices = qualifying_indices[:top_k]
        
        return [self.test_names[i] for i in result_indices]
###################################
#Fusion using LLM
###################################
class LLMFusionAgent:
    def __init__(self):
        prompt_text = load_prompt_template("prompts/llm_fusion_agent.txt")
        prompt = ChatPromptTemplate.from_template(prompt_text)
        self.chain = prompt | llm | StrOutputParser()

    def fusion(self, result: str, static_analysis_tests: str, lexical_analysis_tests: str) -> str:
        # Get LLM response

        if static_analysis_tests is None:
            static_methods = []
            # Normalize static analysis tests: Class.Method → Method
        else:
            static_methods = {
                t.split(".")[-1] for t in static_analysis_tests
                if isinstance(t, str)
            }
        response = self.chain.invoke({
            "result": _clip(result, "MAST_FUSION_RAG_MAX_CHARS", 12000),
            "static_analysis_tests": static_methods,
            "lexical_analysis_tests": lexical_analysis_tests
        })

        # Parse JSON response
        response_clean = response.strip()

        # Extract JSON block if the LLM added explanations or markdown
        import re
        match = re.search(r'\{[\s\S]*\}', response_clean)
        if match:
            json_str = match.group(0)
            return_value= json.loads(json_str, strict=False)
        else:
            raise ValueError(f"fusion(): No valid JSON found in response:\n{response_clean}")
        return return_value
###################################
#Finalizer using common and weighted tests
###################################
from collections import defaultdict
import os
import re
class CommonOnesAgent:
    def __init__(self, lexical_analysis_tests: str, static_analysis_tests: str, result: str)-> str:
        """
        source1: ['testA', 'testB']                 → method names only
        source2: ['ClassA.testA', 'ClassB.testC']   → extract method part
        source3: [
            {"test_name": "...", "file": "..."},
            ...
        ]                                           → extract test_name only
        """
        self.s1 = self._normalize_source1(lexical_analysis_tests)
        self.s2 = self._normalize_source2(static_analysis_tests)
        self.s3 = self._normalize_source3(result)

    
    # ---------------------------
    # Normalizers
    # ---------------------------

    def _normalize_source1(self, items):
        return set(items)

    def _normalize_source2(self, items):
        methods = set()
        for item in items:
            if "." in item:
                _, method = item.rsplit(".", 1)
            else:
                method = item
            methods.add(method)
        return methods

    # ---------------------------
    # Source 3: extract JSON inside a larger string
    # ---------------------------
    def _normalize_source3(self, raw_str):
        # Extract the first JSON object from the string
        json_obj = self._extract_json(raw_str)
        if not json_obj:
            return set()

        tests = json_obj.get("relevant_tests", [])
        return {t.get("test_name") for t in tests if "test_name" in t}

    # ---------------------------
    # Helper: extract JSON object from arbitrary text
    # ---------------------------
    def _extract_json(self, text):
        # Regex to capture the first {...} JSON block
        match = re.search(r'\{.*\}', text, re.DOTALL)
        if not match:
            return None
        try:
            return json.loads(match.group(0), strict=False)
        except json.JSONDecodeError:
            return None

    # ---------------------------
    # Compute overlaps
    # ---------------------------

    def compute_groups(self):
        all_methods = self.s1 | self.s2 | self.s3

        counts = defaultdict(int)
        for m in all_methods:
            if m in self.s1: counts[m] += 1
            if m in self.s2: counts[m] += 1
            if m in self.s3: counts[m] += 1
        groups = {
            "in_all_3":  [m for m, c in counts.items() if c == 3],#if want to convert to set, use {}
            "in_any_2":  [m for m, c in counts.items() if c == 2],
            "in_only_1": [m for m, c in counts.items() if c == 1],
        }

        # 🔥 NEW: remove empty groups
        #groups = {k: v for k, v in groups.items() if len(v) > 0}#uncomment if want to convert to set

        return groups
    def compute_weights(self, w1=0.2, w2=0.4, w3=0.4):
        """
        Compute weighted score for each test based on which source it appears in.
        Default weight for each source = 1.
        """
        weights = {}

        # Add weights for source 1
        for m in self.s1:
            weights[m] = weights.get(m, 0) + w1

        # Add weights for source 2
        for m in self.s2:
            weights[m] = weights.get(m, 0) + w2

        # Add weights for source 3
        for m in self.s3:
            weights[m] = weights.get(m, 0) + w3

        return weights

    def get_weighted_tests(self, threshold=0.5, w1=0.2, w2=0.4, w3=0.4):
        """
        Returns test cases with total weight >= threshold.
        """
        weights = self.compute_weights(w1=w1, w2=w2, w3=w3)

        # Tests with weight >= threshold
        selected = {m: w for m, w in weights.items() if w >= threshold}

        return selected
###################################
#Test checker (place holder)
###################################
from typing import Optional

class TestContentFetcherAgent:
    """
    A utility class to locate Java test methods by exact name in a repository.
    Designed for use as a tool in LangGraph/LangChain agents.
    """

    def __init__(self):
        pass  # stateless

    def find_method(self, method_name: str, repo_path: str) -> Dict[str, Any]:
        """
        Find a Java method by exact name in test files under repo_path.

        Args:
            method_name: Exact method name (e.g., "testSendArchiveEvent")
            repo_path: Absolute or relative path to Java repo root

        Returns:
            Dict with keys:
              - "found": bool
              - "matches": List[Dict] — each has "file", "start_line", "end_line", "content"
              - "error": Optional[str] — if any I/O or logic error occurred

        When MAST_LANG=c, search C/C++ test functions / fuzz harnesses instead.
        """
        if os.getenv("MAST_LANG", "java").lower() == "c":
            return self._find_c_method(method_name, repo_path)
        try:
            repo = Path(repo_path).resolve()
            if not repo.exists():
                return {
                    "found": False,
                    "matches": [],
                    "error": f"Repository path does not exist: {repo}"
                }

            test_files = self._find_java_test_files(repo)
            matches = []
            for file_path in test_files:
                methods = self._extract_method_content(file_path, method_name)
                matches.extend(methods)

            return {
                "found": len(matches) > 0,
                "matches": [
                    {
                        "file": str(match["file"].relative_to(repo)),
                        "start_line": match["start_line"],
                        "end_line": match["end_line"],
                        "content": match["content"]
                    }
                    for match in matches
                ],
                "error": None
            }

        except Exception as e:
            return {
                "found": False,
                "matches": [],
                "error": f"Unexpected error: {e}"
            }

    @staticmethod
    def _split_c_identity(method_name: str):
        """Split ``file#function[~start]`` into (file hint, function, start line).

        Plain bare names are returned unchanged (file hint and start are None).
        ``~N`` is only added when the same file contains two units with the same
        normalized name (C++ overloads, or two TEST macros whose arguments
        normalize to the same string).
        """
        name = str(method_name or "")
        if "#" not in name:
            return None, name, None
        file_hint, func = name.split("#", 1)
        start = None
        m = re.match(r"^(.*)~(\d+)$", func)
        if m:
            func, start = m.group(1), int(m.group(2))
        return file_hint, func, start

    def _find_c_method(self, method_name: str, repo_path: str) -> Dict[str, Any]:
        try:
            repo = Path(repo_path).resolve()
            if not repo.exists():
                return {
                    "found": False,
                    "matches": [],
                    "error": f"Repository path does not exist: {repo}",
                }
            roots = []
            raw = os.getenv("MAST_C_TEST_DIRS", "")
            for d in [x.strip() for x in raw.replace(";", "\n").splitlines() if x.strip()]:
                p = Path(d)
                if not p.is_absolute():
                    p = repo / p
                roots.append(p)
            restricted = bool(roots)
            if not roots:
                roots = [repo]
            suffixes = {".c", ".cc", ".cpp", ".cxx", ".h", ".hh", ".hpp", ".hxx"}
            file_hint, func, start_hint = self._split_c_identity(method_name)
            matches = []
            for root in roots:
                if not root.exists():
                    continue
                for f in root.rglob("*"):
                    if not f.is_file() or f.suffix.lower() not in suffixes:
                        continue
                    if file_hint is not None:
                        # Harness-qualified identity: only the owning file can
                        # contain this unit.  Without this, many fuzz targets
                        # exporting LLVMFuzzerTestOneInput all returned the body
                        # of whichever file the walker saw first.
                        cands = set()
                        for base in (root, repo):
                            try:
                                cands.add(f.relative_to(base).with_suffix("").as_posix())
                            except ValueError:
                                pass
                        cands.add(f.with_suffix("").name)
                        if not any(c.endswith(file_hint) or file_hint.endswith(c)
                                   for c in cands):
                            continue
                    else:
                        rel = str(f).lower()
                        if not restricted and not any(
                            k in rel for k in ("test", "fuzz", "harness")
                        ):
                            continue
                    file_matches = self._extract_c_named_block(f, func)
                    if start_hint is not None:
                        # Same-file duplicate name: pick the exact unit by span.
                        # A small upward window covers the return type / macro
                        # header being on an earlier line than the name.
                        narrowed = [
                            m for m in file_matches
                            if m["start_line"] - 8 <= start_hint <= m["end_line"]
                        ]
                        if narrowed:
                            file_matches = narrowed
                    matches.extend(file_matches)
            out = []
            for m in matches[:5]:
                try:
                    rel = str(m["file"].relative_to(repo))
                except ValueError:
                    rel = str(m["file"])
                out.append({
                    "file": rel,
                    "start_line": m["start_line"],
                    "end_line": m["end_line"],
                    "content": m["content"],
                })
            return {"found": len(out) > 0, "matches": out, "error": None}
        except Exception as e:
            return {"found": False, "matches": [], "error": f"Unexpected error: {e}"}

    @staticmethod
    def _extract_c_named_block(file_path: Path, func: str) -> List[Dict]:
        """Locate a C function / GoogleTest / Catch2 block by its unit name."""
        found = []
        try:
            text = file_path.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            return found

        def add(start_idx: int, end_idx: int):
            found.append({
                "file": file_path,
                "start_line": text.count("\n", 0, start_idx) + 1,
                "end_line": text.count("\n", 0, end_idx) + 1,
                "content": text[start_idx:end_idx + 1],
            })

        def brace_end(open_idx: int) -> int:
            depth, i = 0, open_idx
            while i < len(text):
                if text[i] == "{":
                    depth += 1
                elif text[i] == "}":
                    depth -= 1
                    if depth == 0:
                        return i
                i += 1
            return len(text) - 1

        def norm(raw: str) -> str:
            return re.sub(r"[^A-Za-z0-9_]+", "_", raw).strip("_") or "unknown"

        # GoogleTest TEST / TEST_F / TEST_P (name is "Suite, Test").
        for m in re.finditer(r"\bTEST(?:_F|_P)?\s*\(([^)]*)\)\s*\{", text):
            if norm(m.group(1)) == func:
                add(m.start(), brace_end(text.find("{", m.start())))
        # Catch2 / doctest.
        for m in re.finditer(
            r"\b(TEST_CASE|TEST_CASE_METHOD|SCENARIO)\s*\(([^)]*)\)\s*\{", text
        ):
            quoted = re.search(r'"([^"]+)"', m.group(2))
            name = quoted.group(1) if quoted else m.group(2)
            if "TESTCASE_" + norm(name) == func:
                add(m.start(), brace_end(text.find("{", m.start())))
        # Plain function definition.
        if re.search(r"\b" + re.escape(func) + r"\s*\(", text):
            found.extend(
                TestContentFetcherAgent()._extract_c_function_content(file_path, func)
            )
        return found

    def _extract_c_function_content(self, file_path: Path, method_name: str) -> List[Dict]:
        """Locate a C/C++ function definition by name and return its body."""
        try:
            text = file_path.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            return []
        if not re.search(r"\b" + re.escape(method_name) + r"\s*\(", text):
            return []
        lines = text.splitlines()
        pattern = re.compile(r"(^|[^\w])" + re.escape(method_name) + r"\s*\(")
        results = []
        i = 0
        while i < len(lines):
            if not pattern.search(lines[i]):
                i += 1
                continue
            j = i
            while j < len(lines) and "{" not in lines[j]:
                s = lines[j].strip()
                if s.endswith(";") or (s.startswith("#") and j > i):
                    break
                j += 1
            if j >= len(lines) or "{" not in lines[j]:
                i += 1
                continue
            depth = 0
            end = j
            for k in range(j, len(lines)):
                code = lines[k].split("//", 1)[0]
                depth += code.count("{") - code.count("}")
                if depth <= 0:
                    end = k
                    break
            content = "\n".join(lines[i:end + 1])
            results.append({
                "file": file_path,
                "start_line": i + 1,
                "end_line": end + 1,
                "content": content,
            })
            i = end + 1
        return results

    def _find_java_test_files(self, repo_path: Path) -> List[Path]:
        test_indicators = ['test', 'Test']
        java_files = []
        for root, _, files in os.walk(repo_path):
            root_path = Path(root)
            rel_parts = root_path.relative_to(repo_path).parts
            # Heuristic: include if 'test' in dir name (case-insensitive)
            if any(ti in part.lower() for part in rel_parts for ti in test_indicators) or \
               any(ti in root_path.name.lower() for ti in test_indicators):
                for file in files:
                    if file.endswith('.java'):
                        java_files.append(root_path / file)
        return java_files

    def _extract_method_content(self, file_path: Path, method_name: str) -> List[Dict]:
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                lines = f.readlines()
        except Exception:
            return []

        results = []
        i = 0
        while i < len(lines):
            line = lines[i]

            # Quick skip if method_name not present (early filter)
            if method_name not in line:
                i += 1
                continue

            # Match method signature with word boundary to avoid substrings
            if not re.search(r'\b' + re.escape(method_name) + r'\s*\(', line):
                i += 1
                continue

            # Stronger regex for method declaration (allow generic return types, annotations)
            sig_pattern = (
                r'(?:@\w+(?:\([^)]*\))?\s+)*'     # annotations
                r'(?:public|private|protected|static\s+)*\s*'
                r'(?:[\w.<>\[\]]+\s+)?'           # return type: void, String, List<R>, etc.
                r'\b' + re.escape(method_name) + r'\s*'
                r'\([^)]*\)'                      # parameters
                r'(?:\s+throws\s+[^{]+)?'
            )
            if not re.search(sig_pattern, line):
                i += 1
                continue

            # Locate opening brace '{' (same line or later)
            brace_line = -1
            j = i
            while j < len(lines):
                stripped = lines[j].strip()
                if stripped.startswith('//'):
                    j += 1
                    continue
                if '{' in lines[j]:
                    brace_line = j
                    break
                j += 1
            if brace_line == -1:
                i += 1
                continue

            # Brace counting from brace_line
            brace_count = 0
            k = brace_line
            while k < len(lines):
                l = lines[k]
                # Remove inline comments for brace counting
                if '//' in l:
                    l = l.split('//', 1)[0]
                brace_count += l.count('{') - l.count('}')
                if brace_count == 0:
                    end_line = k
                    break
                k += 1
            else:
                # Fallback: stop before next method-like declaration
                end_line = brace_line
                k = brace_line + 1
                while k < len(lines):
                    s = lines[k].strip()
                    if (s.startswith('@') or
                        re.match(r'(public|private|protected|static|[a-zA-Z][\w.<>\[\]]*\s+[a-zA-Z])', s)
                        and '(' in s and ')' in s and '{' not in s[:s.find('(')]):
                        end_line = k - 1
                        break
                    k += 1

            method_lines = lines[i:end_line + 1]
            content = ''.join(method_lines).rstrip()

            # Final validation: ensure method name is a full word in signature
            if re.search(r'\b' + re.escape(method_name) + r'\s*\(', lines[i]):
                results.append({
                    "file": file_path,
                    "start_line": i + 1,
                    "end_line": end_line + 1,
                    "content": content
                })

            i = end_line + 1  # skip scanned block

        return results
#########################################

class PostCheckAgent:
    def __init__(self):
        prompt_text = load_prompt_template("prompts/postcheck_agent.txt")
        prompt = ChatPromptTemplate.from_template(prompt_text)
        self.chain = prompt | llm | StrOutputParser()

    def decide(self, user_input: str, test_method_content: str) -> str:
        # Get LLM response
        response = self.chain.invoke({
            "user_input": _clip(user_input, "MAST_HUNK_MAX_CHARS", 20000),
            "test_method_content": _clip(
                test_method_content, "MAST_POSTCHECK_MAX_CHARS", 12000
            )
        })

        # Parse JSON response
        response_clean = response.strip()
        if response_clean.startswith("```json"):
            response_clean = response_clean[7:]  # Remove ```json
        if response_clean.startswith("```"):
            response_clean = response_clean[3:]  # Remove ```
        if response_clean.endswith("```"):
            response_clean = response_clean[:-3]  # Remove trailing ```
            
        result = _parse_json_response(response_clean)

        return {
            "Update_or_Not": str(_as_bool(result.get("Update_or_Not", False))),
            "post_check_reason": str(result.get("post_check_reason", ""))
        }