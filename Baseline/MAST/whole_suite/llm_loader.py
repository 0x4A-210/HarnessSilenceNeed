"""LLM loader.

MAST_LLM_MODE:
  openai - any OpenAI-compatible endpoint (OpenAI, DashScope, DeepSeek, vLLM, ...)
  codex  - the logged-in `codex` CLI account, via non-interactive `codex exec`
           (no API key needed; ChatGPT/Codex subscription credentials are used)
  mock   - deterministic offline heuristics (no network); the workflow still runs

When MAST_LLM_MODE is unset, pick `openai` if an API key is configured, else
`mock`.  This keeps the original "plug any LLM in here" contract while letting
the C/C++ dataset run end-to-end without an external service.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import time

from langchain_core.runnables import Runnable
from langchain_openai import ChatOpenAI

available_models = ["gpt-4-turbo", "gpt-4", "gpt-3.5-turbo"]


def _api_key() -> str:
    return (
        os.getenv("API_KEY")
        or os.getenv("DASHSCOPE_API_KEY")
        or os.getenv("OPENAI_API_KEY")
        or ""
    )


def _base_url() -> str:
    explicit = os.getenv("API_BASE_URL")
    if explicit:
        return explicit
    if os.getenv("DASHSCOPE_API_KEY"):
        return "https://dashscope.aliyuncs.com/compatible-mode/v1"
    return "https://api.openai.com/v1"


MODE = os.getenv("MAST_LLM_MODE", "").lower() or ("openai" if _api_key() else "mock")


# ---------------------------------------------------------------------------
# Offline fallback: same JSON contracts as the prompts, C/C++ aware.
# ---------------------------------------------------------------------------
_C_KEYWORDS = {
    "if", "for", "while", "do", "switch", "case", "return", "else", "break",
    "continue", "sizeof", "typedef", "struct", "union", "enum", "static",
    "const", "unsigned", "signed", "int", "long", "short", "char", "float",
    "double", "void", "size_t", "uint8_t", "uint32_t", "uint64_t", "NULL",
    "assert", "printf", "memcpy", "memset", "free", "malloc", "calloc",
}
_GENERIC = {
    "value", "values", "result", "results", "string", "strings", "data",
    "size", "len", "length", "buffer", "buf", "ptr", "pointer", "tmp", "temp",
    "test", "tests", "true", "false", "err", "error", "ret", "status",
}


def _prompt_text(prompt_value) -> str:
    if hasattr(prompt_value, "to_string"):
        return prompt_value.to_string()
    return str(prompt_value)


def _between(text: str, start: str, end: str) -> str:
    i = text.find(start)
    if i < 0:
        return ""
    i += len(start)
    j = text.find(end, i)
    return text[i:] if j < 0 else text[i:j]


def _diff_identifiers(diff: str) -> set[str]:
    ids: set[str] = set()
    for line in diff.splitlines():
        if line.startswith(("+++", "---", "@@")):
            continue
        if not line[:1] in ("+", "-", " "):
            continue
        body = line[1:]
        if body.strip().startswith(("//", "/*", "*")):
            continue
        for tok in re.findall(r"[A-Za-z_]\w*", body):
            low = tok.lower()
            if low not in _C_KEYWORDS and low not in _GENERIC and len(tok) >= 3:
                ids.add(low)
    return ids


_BAD_NAMES = {
    "test", "tests", "test_name", "test_names", "test_name1", "test_method",
    "test_methods", "fuzz", "fuzzing", "fuzzer", "fuzzers", "testcase",
    "testcases", "tested", "testing", "tested", "fuzzed",
}


def _test_names(text: str) -> list[str]:
    names: list[str] = []
    for pat in (
        r"//\s*MAST_TEST_NAME:\s*(\S+)",
        r"Test name:\s*([A-Za-z_]\w*)",
        r'"test_name"\s*:\s*"([^"]+)"',
        r"\b(LLVMFuzzer[A-Za-z0-9_]+)\b",
    ):
        for m in re.finditer(pat, text):
            name = m.group(1).strip().rstrip("()")
            if name:
                names.append(name)
    for m in re.finditer(r"\bTEST(?:_F|_P)?\s*\(\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*\)", text):
        names.append(f"{m.group(1)}_{m.group(2)}")
    for m in re.finditer(r"\b(test[A-Za-z0-9_]+|[A-Za-z0-9_]*fuzz[A-Za-z0-9_]*)\b", text):
        name = m.group(1)
        low = name.lower()
        if low in _BAD_NAMES or low in _C_KEYWORDS or len(name) < 5:
            continue
        names.append(name)
    return list(dict.fromkeys(names))


def _summarize(text: str) -> str:
    code = _between(text, "Make a short description of this test case:",
                    "\n\nDescribe this C/C++ test function")
    if not code:
        code = text
    marker = re.search(r"//\s*MAST_TEST_NAME:\s*(\S+)", code)
    name = marker.group(1) if marker else ""
    if not name:
        m = re.search(r"\b[A-Za-z_][\w\s\*]*?\b([A-Za-z_]\w*)\s*\([^;]*\)\s*\{", code)
        name = m.group(1) if m else "unknown_test"
    calls = [c for c in dict.fromkeys(re.findall(r"\b([A-Za-z_]\w*)\s*\(", code))
             if c not in _C_KEYWORDS and c != name]
    return (
        f"Summary: C/C++ test/harness {name}.\n"
        f"Test name: {name}\n"
        f"Called functions: {', '.join(calls[:20]) if calls else 'none'}"
    )


class HeuristicLLM(Runnable):
    """Offline, deterministic stand-in that speaks each prompt's JSON contract."""

    def invoke(self, prompt_value, config=None, **kwargs):
        return self._respond(_prompt_text(prompt_value))

    def _respond(self, text: str) -> str:
        if "pre-analysis agent" in text or "planning agent" in text:
            return json.dumps({"decision": "test_maintenance",
                               "changed_source_class": [], "changed_source_method": []})
        if "test maintenance agent" in text:
            diff = _between(text, "git diff chunk format:", "\n\nExisting tests")
            ids = _diff_identifiers(diff)
            meaningful = any(
                line.strip() and not line.strip().startswith(("//", "/*", "*", "#"))
                for line in diff.splitlines() if line[:1] in "+-" and not line.startswith(("+++", "---"))
            )
            return json.dumps({
                "needs_update": bool(meaningful),
                "maintenance_reason": (
                    "The C/C++ change touches production symbols/declarations that "
                    "existing tests or fuzz harnesses may compile against."
                    if meaningful else "Only comments/formatting changed."
                ),
                "code_summary": "C/C++ change touching: " + ", ".join(sorted(ids)[:12]),
            })
        if "test localization agent" in text:
            rag = _between(text, "Based on RAG results:", ", return the relevant")
            names = _test_names(rag)
            tests = [{"test_name": n, "file": "unknown",
                      "reason": "Retrieved by semantic similarity.", "category": "Semantic"}
                     for n in names]
            return json.dumps({"relevant_tests": tests,
                               "summary": f"{len(tests)} candidate(s).",
                               "needs_action": bool(tests)})
        if "fusion agent" in text:
            s1 = _between(text, "test summaries):", "\nSource 2")
            s2 = _between(text, "function-level call graph):", "\nSource 3")
            s3 = _between(text, "BM25 lexical retrieval):", "\n\nRules")
            merged = _test_names("\n".join([s1, s2, s3]))
            return json.dumps({"llm_fusion_changed_methods": merged,
                               "reasoning": "Union of the three retrieval sources."})
        if "post check agent" in text or "post-check agent" in text:
            diff = _between(text, "git diff message:", "\nA C/C++ test function")
            content = _between(text, "might relate to the git diff message:",
                               "\nDecide whether")
            overlap = sorted(_diff_identifiers(diff) & {
                t.lower() for t in re.findall(r"[A-Za-z_]\w*", content)})
            hit = [x for x in overlap if len(x) >= 4]
            return json.dumps({"Update_or_Not": bool(hit),
                               "post_check_reason": (
                                   "References changed identifiers: " + ", ".join(hit[:5])
                                   if hit else "No overlap with the changed identifiers.")})
        if "finalizing agent" in text:
            return json.dumps({"finalized_changed_methods": _test_names(text)})
        if "short description of this test case" in text:
            return _summarize(text)
        return "{}"


# ---------------------------------------------------------------------------
# Codex CLI backend: uses the logged-in `codex` account instead of an API key.
# Each call runs `codex exec` non-interactively in a throwaway read-only
# workspace and reads only the final message (`-o`).  A JSON Schema matching
# the agent's expected output is passed via --output-schema when applicable.
# ---------------------------------------------------------------------------
_CODEX_SCHEMAS = {
    "maintenance": {
        "type": "object",
        "properties": {
            "needs_update": {"type": "boolean"},
            "maintenance_reason": {"type": "string"},
            "code_summary": {"type": "string"},
        },
        "required": ["needs_update", "maintenance_reason", "code_summary"],
        "additionalProperties": False,
    },
    "localization": {
        "type": "object",
        "properties": {
            "relevant_tests": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "test_name": {"type": "string"},
                        "file": {"type": "string"},
                        "reason": {"type": "string"},
                        "category": {"type": "string"},
                    },
                    "required": ["test_name", "file", "reason", "category"],
                    "additionalProperties": False,
                },
            },
            "summary": {"type": "string"},
            "needs_action": {"type": "boolean"},
        },
        "required": ["relevant_tests", "summary", "needs_action"],
        "additionalProperties": False,
    },
    "fusion": {
        "type": "object",
        "properties": {
            "llm_fusion_changed_methods": {
                "type": "array",
                "items": {"type": "string"},
            },
            "reasoning": {"type": "string"},
        },
        "required": ["llm_fusion_changed_methods", "reasoning"],
        "additionalProperties": False,
    },
    "postcheck": {
        "type": "object",
        "properties": {
            "Update_or_Not": {"type": "boolean"},
            "post_check_reason": {"type": "string"},
        },
        "required": ["Update_or_Not", "post_check_reason"],
        "additionalProperties": False,
    },
    "preanalysis": {
        "type": "object",
        "properties": {
            "decision": {"type": "string"},
            "changed_source_class": {"type": "array", "items": {"type": "string"}},
            "changed_source_method": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["decision", "changed_source_class", "changed_source_method"],
        "additionalProperties": False,
    },
}


def _codex_kind(text: str) -> str:
    """Map a rendered MAST prompt to the agent it belongs to.

    Match on the role sentence ("You are a fusion agent ..."), not on bare
    agent words: the fusion prompt embeds the RAG result, which starts with
    "Test Localization Agent: ...", and matching that substring would apply
    the localization schema instead of the fusion schema.
    """
    low = text.lower()
    if "you are a fusion agent" in low:
        return "fusion"
    if "you are a post-check agent" in low:
        return "postcheck"
    if "you are a test maintenance agent" in low:
        return "maintenance"
    if "you are a test localization agent" in low:
        return "localization"
    if "you are a pre-analysis agent" in low or "you are a planning agent" in low:
        return "preanalysis"
    if ("describe this c/c++ test function" in low
            or "short description of this test case" in low):
        return "summary"
    return ""


class CodexLLM(Runnable):
    """Runnable that shells out to `codex exec` (Codex login, no API key)."""

    def __init__(self):
        self.bin = os.getenv("MAST_CODEX_BIN") or shutil.which("codex") or "codex"
        self.model = os.getenv("MAST_CODEX_MODEL", "gpt-6-sol")
        self.effort = os.getenv("MAST_CODEX_REASONING", "medium")
        self.timeout = float(os.getenv("MAST_CODEX_TIMEOUT", "600"))
        self.retries = int(os.getenv("MAST_CODEX_RETRIES", "2"))
        # The built-in provider prefers WebSocket and, on networks where WS is
        # blocked, wastes ~2 minutes per call retrying before HTTPS fallback.
        # A explicit provider with supports_websockets=false goes straight to
        # HTTPS (measured: 123s -> 15s per call) while still using the logged-in
        # ChatGPT account (requires_openai_auth=true).
        self.force_https = os.getenv("MAST_CODEX_FORCE_HTTPS", "1") != "0"
        self.ignore_config = os.getenv("MAST_CODEX_IGNORE_CONFIG", "1") != "0"
        self.provider = os.getenv("MAST_CODEX_PROVIDER", "mast_https")
        self.base_url = os.getenv(
            "MAST_CODEX_BASE_URL", "https://chatgpt.com/backend-api/codex"
        )
        self.usage_log = os.getenv(
            "MAST_CODEX_USAGE_LOG", os.path.join("logs", "codex_usage.jsonl")
        )
        try:
            os.makedirs(os.path.dirname(self.usage_log) or ".", exist_ok=True)
        except OSError:
            pass
        self.workdir = tempfile.mkdtemp(prefix="mast_codex_")
        self.preamble = os.getenv(
            "MAST_CODEX_PREAMBLE",
            "You are a pure text-completion backend for an automated pipeline. "
            "Do not use tools, do not inspect or modify files. "
            "Answer the request below directly.\n\n",
        )

    def _log_usage(self, kind, tokens, session_id, elapsed, rc):
        try:
            rec = {
                "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
                "kind": kind,
                "tokens": tokens,
                "session_id": session_id,
                "elapsed_s": round(elapsed, 1),
                "rc": rc,
                "model": self.model,
            }
            with open(self.usage_log, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        except OSError:
            pass

    def invoke(self, prompt_value, config=None, **kwargs):
        text = _prompt_text(prompt_value)
        kind = _codex_kind(text)
        schema_path = None
        if kind in _CODEX_SCHEMAS:
            fd, schema_path = tempfile.mkstemp(suffix=".json", dir=self.workdir)
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(_CODEX_SCHEMAS[kind], f)
        last_err = ""
        try:
            for attempt in range(self.retries + 1):
                out_fd, out_path = tempfile.mkstemp(suffix=".txt", dir=self.workdir)
                os.close(out_fd)
                cmd = [self.bin, "exec"]
                if self.ignore_config:
                    cmd.append("--ignore-user-config")
                cmd += [
                    "--ephemeral", "--skip-git-repo-check",
                    "--sandbox", "read-only", "--color", "never",
                    "-m", self.model,
                    "-c", f'model_reasoning_effort="{self.effort}"',
                ]
                if self.force_https:
                    p = self.provider
                    cmd += [
                        "-c", f'model_provider="{p}"',
                        "-c", f'model_providers.{p}.name="Codex HTTPS"',
                        "-c", f'model_providers.{p}.base_url="{self.base_url}"',
                        "-c", f'model_providers.{p}.wire_api="responses"',
                        "-c", f'model_providers.{p}.requires_openai_auth=true',
                        "-c", f'model_providers.{p}.supports_websockets=false',
                    ]
                cmd += ["-C", self.workdir, "-o", out_path]
                if schema_path:
                    cmd += ["--output-schema", schema_path]
                cmd.append("-")
                t0 = time.time()
                try:
                    proc = subprocess.run(
                        cmd,
                        input=self.preamble + text,
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                        timeout=self.timeout,
                    )
                    elapsed = time.time() - t0
                    stdout = proc.stdout or ""
                    combined = stdout + "\n" + (proc.stderr or "")
                    m = re.search(r"tokens used\s*\n\s*([\d,]+)", combined)
                    tokens = int(m.group(1).replace(",", "")) if m else None
                    sm = re.search(r"session id:\s*(\S+)", combined)
                    self._log_usage(kind, tokens, sm.group(1) if sm else None,
                                    elapsed, proc.returncode)
                    if proc.returncode == 0:
                        content = ""
                        try:
                            with open(out_path, "r", encoding="utf-8") as f:
                                content = f.read().strip()
                        except OSError:
                            pass
                        if content:
                            return content
                        last_err = "codex returned an empty final message"
                    else:
                        last_err = (proc.stderr or stdout or "").strip()[-2000:]
                except subprocess.TimeoutExpired:
                    self._log_usage(kind, None, None,
                                    time.time() - t0, "timeout")
                    last_err = f"codex timed out after {self.timeout:.0f}s"
                finally:
                    try:
                        os.unlink(out_path)
                    except OSError:
                        pass
                if attempt < self.retries:
                    print(f"[codex] retry {attempt + 1}/{self.retries} "
                          f"kind={kind or 'text'}: {last_err[:200]}", flush=True)
                    time.sleep(2 * (attempt + 1))
        finally:
            if schema_path:
                try:
                    os.unlink(schema_path)
                except OSError:
                    pass
        raise RuntimeError(f"CodexLLM failed (kind={kind or 'text'}): {last_err}")


# ---------------------------------------------------------------------------
# Selected implementation
# ---------------------------------------------------------------------------
if MODE == "openai":
    _default_model = os.getenv("MAST_LLM_MODEL") or (
        "qwen3-coder-flash" if os.getenv("DASHSCOPE_API_KEY") else available_models[0]
    )
    llm = ChatOpenAI(
        model=_default_model,
        temperature=0,
        max_tokens=int(os.getenv("MAST_LLM_MAX_TOKENS", "1024")),
        timeout=float(os.getenv("MAST_LLM_TIMEOUT", "120")),
        max_retries=2,
        api_key=_api_key() or "your-api-key-here",
        base_url=_base_url(),
    )
elif MODE == "codex":
    llm = CodexLLM()
else:
    llm = HeuristicLLM()
