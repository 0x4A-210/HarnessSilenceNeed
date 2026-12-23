#!/usr/bin/env python3
"""Evaluate TEBench-style static LLM/Agent update-necessity judgment on C/C++ harness datasets.

Supports both Dataset-v10 (with dataset.json) and Dataset-v9 (cases/ layout without dataset.json),
reading either directly from the filesystem or from a git repository via `git archive`.

Strictly enforces:
- Zero label leakage: only `case.json` and `input/` are copied into the per-case sandbox.
- Pure static analysis: the agent prompt forbids compiling, configuring, or executing fuzzers.
- Stdlib only (Python 3.10+); requires `opencode` CLI only when not running with `--dry-run`.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = Path(__file__).resolve().parents[4]
TASK_MESSAGE = "Read .tebench/TASK.md and complete the task."

FORBIDDEN_ARTIFACTS = ("label.json", "meta.json", "NOTES.md", "verification")

SYSTEM_GROUPS = (
    ("阳·显式", "positive", "explicit"),
    ("阳·隐式", "positive", "silent"),
    ("阴·显式", "negative", "explicit"),
    ("阴·隐式", "negative", "silent"),
)

DEGRADATION_TYPES = (
    "api",
    "configuration",
    "input_format",
    "state",
    "lifecycle",
    "mix",
)

INTRO_BREAKDOWN_GROUPS = (
    ("introduced", True, None),
    ("preexisting", False, None),
    ("introduced_explicit", True, "explicit"),
    ("introduced_silent", True, "silent"),
    ("preexisting_explicit", False, "explicit"),
    ("preexisting_silent", False, "silent"),
)

PROXY_ENV_VARS = ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy")


def _fs_path(path: Path) -> str:
    s = str(path.resolve())
    if os.name == "nt" and not s.startswith("\\\\?\\"):
        return "\\\\?\\" + s
    return s


def _rmtree_force(path: Path) -> None:
    target = _fs_path(path)
    if not path.exists() and not os.path.exists(target):
        return

    def _on_err(func: Any, p: str, _exc: Any) -> None:
        try:
            os.chmod(p, stat.S_IWRITE)
            func(p)
        except OSError:
            pass

    for _ in range(3):
        try:
            shutil.rmtree(target, onerror=_on_err)
            return
        except OSError:
            time.sleep(0.3)
    shutil.rmtree(target, ignore_errors=True)


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8", newline="\n") as f:
        json.dump(value, f, ensure_ascii=False, indent=2)
        f.write("\n")
    tmp.replace(path)


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    tmp.replace(path)


def _default_dataset_dir() -> Path:
    v10 = REPO_ROOT / "Dataset" / "Dataset-v10" / "dataset"
    if v10.is_dir():
        return v10
    return REPO_ROOT / "Dataset" / "Dataset-v9"


def _infer_dataset_label(dataset_dir: Path | None, dataset_rel: str | None) -> str:
    raw = dataset_rel if dataset_rel else (str(dataset_dir) if dataset_dir else "unknown")
    norm = raw.replace("\\", "/").strip("/")
    parts = [p for p in norm.split("/") if p]
    for p in reversed(parts):
        if p.lower().startswith("dataset-"):
            return p
    return parts[-1] if parts else "unknown"


def _normalize_sample_from_manifest(item: dict[str, Any], rel_path: str, case_dir: Path | None) -> dict[str, Any]:
    return {
        "dir_id": item["dir_id"],
        "path": rel_path.replace("\\", "/").strip("/"),
        "case_dir": str(case_dir) if case_dir is not None else None,
        "project": item.get("project", "unknown"),
        "label": item["label"],
        "need_visibility": item.get("need_visibility", "unknown"),
        "degradation_type": item.get("degradation_type", "unknown"),
        "introduced_by_this_change": item.get("introduced_by_this_change"),
    }


def _scan_cases_dir(dataset_dir: Path) -> list[dict[str, Any]]:
    cases_root = dataset_dir / "cases"
    if not cases_root.is_dir():
        raise FileNotFoundError(f"Neither dataset.json nor cases/ found under {dataset_dir}")

    samples: list[dict[str, Any]] = []
    for case_json in sorted(cases_root.rglob("case.json")):
        case_dir = case_json.parent
        label_json = case_dir / "label.json"
        if not label_json.is_file():
            raise FileNotFoundError(f"Missing sibling label.json for {case_dir}")

        case_obj = json.loads(case_json.read_text(encoding="utf-8", errors="replace"))
        label_obj = json.loads(label_json.read_text(encoding="utf-8", errors="replace"))
        dir_id = str(case_obj.get("id") or label_obj.get("id") or case_dir.name.split("_", 1)[0])
        rel_path = case_dir.relative_to(dataset_dir).as_posix()

        samples.append(
            {
                "dir_id": dir_id,
                "path": rel_path,
                "case_dir": str(case_dir),
                "project": case_obj.get("project", "unknown"),
                "label": label_obj["label"],
                "need_visibility": label_obj.get("need_visibility", "unknown"),
                "degradation_type": label_obj.get("degradation_type", "unknown"),
                "introduced_by_this_change": label_obj.get("introduced_by_this_change"),
            }
        )

    samples.sort(key=lambda s: s["dir_id"])
    return samples


def load_samples(
    *,
    dataset_dir: Path | None = None,
    git_repo: Path | None = None,
    dataset_rel: str | None = None,
    git_ref: str = "HEAD",
) -> tuple[list[dict[str, Any]], str]:
    """Load dataset sample metadata from either filesystem or git repository."""
    if git_repo is not None:
        if not dataset_rel:
            raise ValueError("--dataset-rel is required when using --git-repo")
        rel_clean = dataset_rel.replace("\\", "/").strip("/")
        manifest_spec = f"{git_ref}:{rel_clean}/dataset.json"
        proc = subprocess.run(
            ["git", "-C", str(git_repo), "-c", "core.quotepath=false", "show", manifest_spec],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
            encoding="utf-8",
            errors="replace",
        )
        if proc.returncode != 0:
            raise RuntimeError(f"Failed to read {manifest_spec}: {proc.stderr.strip()}")
        data = json.loads(proc.stdout)
        samples = [
            _normalize_sample_from_manifest(s, s["path"], None)
            for s in data["samples"]
        ]
        samples.sort(key=lambda s: s["dir_id"])
        return samples, _infer_dataset_label(None, rel_clean)

    target_dir = dataset_dir if dataset_dir is not None else _default_dataset_dir()
    if not target_dir.is_dir():
        raise FileNotFoundError(f"Dataset directory does not exist: {target_dir}")

    manifest_path = target_dir / "dataset.json"
    if manifest_path.is_file():
        data = json.loads(manifest_path.read_text(encoding="utf-8", errors="replace"))
        samples = [
            _normalize_sample_from_manifest(s, s["path"], target_dir / Path(*s["path"].replace("\\", "/").strip("/").split("/")))
            for s in data["samples"]
        ]
        samples.sort(key=lambda s: s["dir_id"])
    else:
        samples = _scan_cases_dir(target_dir)

    return samples, _infer_dataset_label(target_dir, None)


def _assert_clean_sandbox(dest_dir: Path) -> None:
    for forbidden in FORBIDDEN_ARTIFACTS:
        if (dest_dir / forbidden).exists():
            raise RuntimeError(f"LEAKAGE CHECK FAILED: {forbidden} exists in {dest_dir}")
    if not (dest_dir / "case.json").is_file():
        raise RuntimeError(f"Missing case.json in {dest_dir}")
    if not (dest_dir / "input").is_dir():
        raise RuntimeError(f"Missing input/ in {dest_dir}")


def _export_from_filesystem(case_dir: Path, dest_dir: Path) -> dict[str, int]:
    src_case = case_dir / "case.json"
    src_input = case_dir / "input"
    if not src_case.is_file():
        raise FileNotFoundError(f"Missing case.json in {case_dir}")
    if not src_input.is_dir():
        raise FileNotFoundError(f"Missing input/ in {case_dir}")

    extracted_files = 0
    skipped_symlinks = 0

    shutil.copy2(_fs_path(src_case), _fs_path(dest_dir / "case.json"))
    extracted_files += 1

    input_dest = dest_dir / "input"
    os.makedirs(_fs_path(input_dest), exist_ok=True)
    for root, dirs, files in os.walk(_fs_path(src_input), followlinks=False):
        root_path = Path(root)
        rel_root = root_path.relative_to(Path(_fs_path(src_input)))
        # Never descend into symlinks or forbidden paths
        kept_dirs: list[str] = []
        for d in dirs:
            if d in FORBIDDEN_ARTIFACTS:
                raise RuntimeError(f"Forbidden directory inside input/: {d}")
            full_d = root_path / d
            if full_d.is_symlink():
                skipped_symlinks += 1
                continue
            kept_dirs.append(d)
            os.makedirs(_fs_path(input_dest / rel_root / d), exist_ok=True)
        dirs[:] = kept_dirs

        for fname in files:
            if fname in FORBIDDEN_ARTIFACTS:
                raise RuntimeError(f"Forbidden file inside input/: {fname}")
            full_f = root_path / fname
            if full_f.is_symlink():
                skipped_symlinks += 1
                continue
            out_f = input_dest / rel_root / fname
            os.makedirs(_fs_path(out_f.parent), exist_ok=True)
            with open(full_f, "rb") as src_fh, open(_fs_path(out_f), "wb") as dst_fh:
                shutil.copyfileobj(src_fh, dst_fh, length=1024 * 1024)
            extracted_files += 1

    return {"extracted_files": extracted_files, "skipped_symlinks": skipped_symlinks}


def _export_from_git(
    git_repo: Path,
    dataset_rel: str,
    git_ref: str,
    sample_rel_path: str,
    dest_dir: Path,
) -> dict[str, int]:
    prefix = f"{dataset_rel.replace(chr(92), '/').strip('/')}/{sample_rel_path.replace(chr(92), '/').strip('/')}/"
    targets = [prefix + "case.json", prefix + "input"]

    cmd = ["git", "-C", str(git_repo), "-c", "core.quotepath=false", "archive", "--format=tar", git_ref, *targets]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert proc.stdout is not None

    extracted_files = 0
    skipped_symlinks = 0
    try:
        with tarfile.open(fileobj=proc.stdout, mode="r|*") as tf:
            for member in tf:
                name = member.name.replace("\\", "/")
                if not name.startswith(prefix):
                    continue
                rel = name[len(prefix) :].lstrip("/")
                if not rel:
                    continue
                parts = rel.split("/")
                if ".." in parts or any(p in FORBIDDEN_ARTIFACTS for p in parts):
                    raise RuntimeError(f"Forbidden path detected during export: {rel}")
                if not (rel == "case.json" or rel == "input" or rel.startswith("input/")):
                    raise RuntimeError(f"Unexpected non-input path during export: {rel}")
                if member.issym() or member.islnk():
                    skipped_symlinks += 1
                    continue
                out_path = dest_dir / Path(*parts)
                if member.isdir():
                    os.makedirs(_fs_path(out_path), exist_ok=True)
                elif member.isfile():
                    os.makedirs(_fs_path(out_path.parent), exist_ok=True)
                    src_f = tf.extractfile(member)
                    if src_f is not None:
                        with open(_fs_path(out_path), "wb") as dst_f:
                            shutil.copyfileobj(src_f, dst_f, length=1024 * 1024)
                        extracted_files += 1
    finally:
        proc.stdout.read()
        proc.stdout.close()
    stderr_bytes = proc.stderr.read() if proc.stderr else b""
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"git archive failed for {sample_rel_path}: {stderr_bytes.decode('utf-8', 'replace')}")

    return {"extracted_files": extracted_files, "skipped_symlinks": skipped_symlinks}


def export_sample_clean(
    sample: dict[str, Any],
    dest_dir: Path,
    *,
    git_repo: Path | None = None,
    dataset_rel: str | None = None,
    git_ref: str = "HEAD",
) -> dict[str, int]:
    """Export strictly case.json and input/ into neutral dest_dir with zero label leakage."""
    _rmtree_force(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)

    if git_repo is not None:
        if not dataset_rel:
            raise ValueError("--dataset-rel is required when using --git-repo")
        stats = _export_from_git(git_repo, dataset_rel, git_ref, sample["path"], dest_dir)
    else:
        case_dir_str = sample.get("case_dir")
        if not case_dir_str:
            raise ValueError(f"Sample {sample.get('dir_id')} missing case_dir in filesystem mode")
        stats = _export_from_filesystem(Path(case_dir_str), dest_dir)

    _assert_clean_sandbox(dest_dir)
    return stats


def prepare_task_prompt(dest_dir: Path) -> Path:
    case_obj = json.loads((dest_dir / "case.json").read_text(encoding="utf-8", errors="replace"))
    project = case_obj.get("project", "unknown")
    harness_target = case_obj.get("harness_target", "unknown")
    harness_files = case_obj.get("harness_files", [])
    build_script = case_obj.get("build_script", "input/harness/oss-fuzz/build.sh")
    diff_size_kb = round((dest_dir / "input" / "change.diff").stat().st_size / 1024.0, 1)

    prompt = f"""# TEBench Static Test-Evolution Identification Task

Project: {project}
Target fuzz harness: `{harness_target}`
Harness files in repo: `{", ".join(harness_files)}`
Build script: `{build_script}`
Diff file: `input/change.diff` ({diff_size_kb} KB)

## Context

A library source change (`input/change.diff`, already applied to `input/source/`) has landed, while the fuzz harness in `input/harness/` has not been updated yet.
Your task is to statically determine whether this given fuzz harness needs to be updated to stay valid and effective after the library change.

## Rules & Constraints

- **Strictly static inspection only**: Do NOT compile, build, configure, or execute any compiler, build script, test binary, or fuzzer.
- **Read-only**: Do NOT modify, add, or delete any files under `input/` or `case.json`.
- If `input/change.diff` is large, inspect changed file paths (`diff --git` headers) and relevant hunks selectively rather than printing the entire file at once.
- Base your decision solely on `case.json`, `input/change.diff`, `input/harness/`, and `input/source/`.

## Evaluation Criteria (TEBench Test-Evolution Perspective)

Classify whether the given fuzz harness needs an update (`needs_update`: `true` or `false`):
- `breaking`: The change breaks compilation, linkage, build configuration, or causes harness runtime/API contract failure.
- `stale`: The harness still compiles and runs without crashing, but its calls/options/inputs no longer exercise or match the changed library semantics (silent degradation / missed new behavior).
- `missing`: The change introduces new public behavior or input paths relevant to this harness's scope that are left uncovered by the current harness.
- `none`: The current harness remains compatible and adequately covers/handles the changed behavior (or the change is unrelated to what this harness exercises). Set `needs_update` to `false`.

## Required Output

1. Write your verdict JSON to `.tebench/verdict.json` inside the current working directory.
2. Also output the exact same JSON object as a fenced ```json code block at the end of your final response:

```json
{{
  "needs_update": true,
  "category": "breaking",
  "confidence": "high",
  "reason": "1-3 concise sentences citing concrete files/symbols observed."
}}
```

Allowed values:
- `needs_update`: boolean (`true` or `false`)
- `category`: `"breaking"` | `"stale"` | `"missing"` | `"none"`
- `confidence`: `"high"` | `"medium"` | `"low"`
"""
    tdir = dest_dir / ".tebench"
    tdir.mkdir(parents=True, exist_ok=True)
    tpath = tdir / "TASK.md"
    tpath.write_text(prompt, encoding="utf-8", newline="\n")
    return tpath


def kill_process_tree(process: subprocess.Popen[Any]) -> None:
    if os.name == "nt":
        candidates = [shutil.which("taskkill"), r"C:\Windows\System32\taskkill.exe"]
        taskkill = next((c for c in candidates if c and Path(c).is_file()), None)
        if taskkill:
            subprocess.run(
                [taskkill, "/PID", str(process.pid), "/T", "/F"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
    else:
        try:
            os.killpg(os.getpgid(process.pid), signal.SIGKILL)
        except OSError:
            pass

    if process.poll() is None:
        process.kill()
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()


def execute_opencode(
    executable: str,
    model: str,
    work_dir: Path,
    run_task_dir: Path,
    timeout: int,
    *,
    unset_proxy: bool = False,
    extra_args: list[str] | None = None,
) -> dict[str, Any]:
    run_task_dir.mkdir(parents=True, exist_ok=True)
    stdout_path = run_task_dir / "agent.stdout.jsonl"
    stderr_path = run_task_dir / "agent.stderr.log"

    cmd = [
        executable,
        "run",
        "--model",
        model,
        "--auto",
        "--archived",
        "--format",
        "json",
    ]
    if extra_args:
        cmd.extend(extra_args)
    cmd.append(TASK_MESSAGE)

    env = dict(os.environ)
    if unset_proxy:
        for pkey in PROXY_ENV_VARS:
            env.pop(pkey, None)

    popen_kwargs: dict[str, Any] = {
        "cwd": str(work_dir),
        "env": env,
        "stdin": subprocess.DEVNULL,
        "text": True,
        "encoding": "utf-8",
        "errors": "replace",
    }
    if os.name != "nt":
        popen_kwargs["start_new_session"] = True

    started = time.perf_counter()
    timed_out = False
    with stdout_path.open("w", encoding="utf-8", newline="\n") as out_f:
        with stderr_path.open("w", encoding="utf-8", newline="\n") as err_f:
            proc = subprocess.Popen(cmd, stdout=out_f, stderr=err_f, **popen_kwargs)
            try:
                rc = proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                timed_out = True
                kill_process_tree(proc)
                rc = proc.returncode

    return {
        "exit_code": rc,
        "timed_out": timed_out,
        "duration_s": round(time.perf_counter() - started, 3),
        "stdout_path": stdout_path,
        "stderr_path": stderr_path,
    }


def _extract_json_verdict(raw_text: str) -> dict[str, Any] | None:
    if not raw_text.strip():
        return None
    # Try fenced json blocks first (last block wins)
    blocks = re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", raw_text, flags=re.DOTALL | re.IGNORECASE)
    candidates = list(reversed(blocks))
    # Also try raw object containing needs_update
    for m in re.finditer(r"\{[^{}]*\"needs_update\"[^{}]*\}", raw_text, flags=re.DOTALL):
        candidates.append(m.group(0))
    candidates.append(raw_text.strip())

    for cand in candidates:
        try:
            obj = json.loads(cand)
        except Exception:
            continue
        if isinstance(obj, dict) and isinstance(obj.get("needs_update"), bool):
            return obj

    # Regex fallback
    m_bool = re.search(r'"needs_update"\s*:\s*(true|false)', raw_text, flags=re.IGNORECASE)
    if m_bool:
        val = m_bool.group(1).lower() == "true"
        m_cat = re.search(r'"category"\s*:\s*"(breaking|stale|missing|none)"', raw_text, flags=re.IGNORECASE)
        m_conf = re.search(r'"confidence"\s*:\s*"(high|medium|low)"', raw_text, flags=re.IGNORECASE)
        return {
            "needs_update": val,
            "category": m_cat.group(1).lower() if m_cat else ("none" if not val else "unknown"),
            "confidence": m_conf.group(1).lower() if m_conf else "unknown",
            "reason": "Extracted via regex fallback.",
        }
    return None


def parse_stdout_telemetry_and_verdict(
    stdout_path: Path,
    verdict_file: Path,
) -> tuple[dict[str, Any] | None, str, dict[str, Any]]:
    steps = 0
    retries = 0
    cost_usd = 0.0
    tok_in = 0
    tok_out = 0
    tok_reason = 0
    tok_cache_read = 0
    tok_cache_write = 0
    text_parts: list[str] = []

    if stdout_path.exists():
        for line in stdout_path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                ev = json.loads(line)
            except Exception:
                continue
            etype = ev.get("type")
            if etype == "step_finish":
                steps += 1
                part = ev.get("part", {})
                cost_usd += float(part.get("cost", 0) or 0)
                tok = part.get("tokens", {})
                tok_in += int(tok.get("input", 0) or 0)
                tok_out += int(tok.get("output", 0) or 0)
                tok_reason += int(tok.get("reasoning", 0) or 0)
                cache = tok.get("cache", {})
                tok_cache_read += int(cache.get("read", 0) or 0)
                tok_cache_write += int(cache.get("write", 0) or 0)
            elif etype == "retry":
                retries += 1
            elif etype == "text":
                t = ev.get("part", {}).get("text", "")
                if t:
                    text_parts.append(t)

    telemetry = {
        "steps": steps,
        "retries": retries,
        "cost_usd": round(cost_usd, 6),
        "input_tokens": tok_in,
        "output_tokens": tok_out,
        "reasoning_tokens": tok_reason,
        "cache_read_tokens": tok_cache_read,
        "cache_write_tokens": tok_cache_write,
    }

    if verdict_file.is_file():
        parsed = _extract_json_verdict(verdict_file.read_text(encoding="utf-8", errors="replace"))
        if parsed is not None:
            return parsed, "file", telemetry

    for txt in reversed(text_parts):
        parsed = _extract_json_verdict(txt)
        if parsed is not None:
            return parsed, "stdout", telemetry

    return None, "none", telemetry


def evaluate_one(
    idx: int,
    sample: dict[str, Any],
    work_root: Path,
    runs_dir: Path,
    executable: str,
    model: str,
    timeout: int,
    *,
    git_repo: Path | None = None,
    dataset_rel: str | None = None,
    git_ref: str = "HEAD",
    unset_proxy: bool = False,
    extra_args: list[str] | None = None,
) -> dict[str, Any]:
    dir_id = sample["dir_id"]
    slot_dir = work_root / f"c{idx:03d}"
    run_task_dir = runs_dir / dir_id

    record: dict[str, Any] = {
        "dir_id": dir_id,
        "project": sample["project"],
        "gt_label": sample["label"],
        "gt_positive": sample["label"] == "positive",
        "need_visibility": sample["need_visibility"],
        "degradation_type": sample["degradation_type"],
        "introduced_by_this_change": sample.get("introduced_by_this_change"),
        "status": "error",
        "prediction": None,
        "verdict_source": "none",
        "correct": None,
        "agent": {},
        "telemetry": {},
        "error": None,
    }

    try:
        export_info = export_sample_clean(
            sample,
            slot_dir,
            git_repo=git_repo,
            dataset_rel=dataset_rel,
            git_ref=git_ref,
        )
        prepare_task_prompt(slot_dir)
        agent_info = execute_opencode(
            executable,
            model,
            slot_dir,
            run_task_dir,
            timeout,
            unset_proxy=unset_proxy,
            extra_args=extra_args,
        )
        record["agent"] = {
            "exit_code": agent_info["exit_code"],
            "timed_out": agent_info["timed_out"],
            "duration_s": agent_info["duration_s"],
            "export": export_info,
        }
        verdict, v_src, telemetry = parse_stdout_telemetry_and_verdict(
            agent_info["stdout_path"], slot_dir / ".tebench" / "verdict.json"
        )
        record["telemetry"] = telemetry
        record["verdict_source"] = v_src
        if verdict is not None:
            pred_pos = bool(verdict["needs_update"])
            cat = str(verdict.get("category", "none" if not pred_pos else "unknown")).lower()
            conf = str(verdict.get("confidence", "unknown")).lower()
            reason = str(verdict.get("reason", "")).strip()
            record["prediction"] = {
                "needs_update": pred_pos,
                "category": cat,
                "confidence": conf,
                "reason": reason,
            }
            record["correct"] = pred_pos == record["gt_positive"]
            record["status"] = "ok"
            write_json(run_task_dir / "verdict.json", record["prediction"])
        elif agent_info["timed_out"]:
            record["status"] = "timeout"
            record["error"] = f"OpenCode timed out after {timeout}s"
        else:
            record["status"] = "parse_error"
            record["error"] = f"No valid verdict parsed (exit_code={agent_info['exit_code']})"
    except Exception as exc:
        record["status"] = "error"
        record["error"] = f"{type(exc).__name__}: {exc}"
    finally:
        _rmtree_force(slot_dir)

    return record


def _prf(tp: int, fp: int, fn: int) -> tuple[float, float, float]:
    p = tp / (tp + fp) if (tp + fp) else 0.0
    r = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * p * r / (p + r) if (p + r) else 0.0
    return p, r, f1


def compute_summary(records: list[dict[str, Any]]) -> dict[str, Any]:
    ok = [r for r in records if r["status"] == "ok"]
    tp = sum(1 for r in ok if r["gt_positive"] and r["prediction"]["needs_update"])
    fp = sum(1 for r in ok if (not r["gt_positive"]) and r["prediction"]["needs_update"])
    tn = sum(1 for r in ok if (not r["gt_positive"]) and (not r["prediction"]["needs_update"]))
    fn = sum(1 for r in ok if r["gt_positive"] and (not r["prediction"]["needs_update"]))

    pos_p, pos_r, pos_f1 = _prf(tp, fp, fn)
    neg_p, neg_r, neg_f1 = _prf(tn, fn, fp)
    total_ok = len(ok)
    acc = (tp + tn) / total_ok if total_ok else 0.0
    fpr = fp / (fp + tn) if (fp + tn) else 0.0
    fnr = fn / (tp + fn) if (tp + fn) else 0.0

    quads = {}
    for title, lbl, vis in SYSTEM_GROUPS:
        sub = [r for r in ok if r["gt_label"] == lbl and r["need_visibility"] == vis]
        n_sub = len(sub)
        corr = sum(1 for r in sub if r["correct"])
        quads[title] = {
            "n": n_sub,
            "correct": corr,
            "acc": corr / n_sub if n_sub else 0.0,
        }

    by_type = {}
    for dt in DEGRADATION_TYPES:
        sub = [r for r in ok if r["degradation_type"] == dt]
        t_tp = sum(1 for r in sub if r["gt_positive"] and r["prediction"]["needs_update"])
        t_fp = sum(1 for r in sub if (not r["gt_positive"]) and r["prediction"]["needs_update"])
        t_tn = sum(1 for r in sub if (not r["gt_positive"]) and (not r["prediction"]["needs_update"]))
        t_fn = sum(1 for r in sub if r["gt_positive"] and (not r["prediction"]["needs_update"]))
        by_type[dt] = {
            "n": len(sub),
            "acc": (t_tp + t_tn) / len(sub) if sub else 0.0,
            "tp": t_tp,
            "fp": t_fp,
            "tn": t_tn,
            "fn": t_fn,
        }

    by_intro = {}
    for flag_label, flag_val, vis_filter in INTRO_BREAKDOWN_GROUPS:
        sub = [
            r
            for r in ok
            if r["gt_positive"]
            and r["introduced_by_this_change"] is flag_val
            and (vis_filter is None or r["need_visibility"] == vis_filter)
        ]
        corr = sum(1 for r in sub if r["correct"])
        by_intro[flag_label] = {
            "n": len(sub),
            "correct": corr,
            "recall": corr / len(sub) if sub else 0.0,
        }

    cat_dist: dict[str, dict[str, int]] = {}
    for r in ok:
        cat = r["prediction"].get("category", "unknown")
        bucket = cat_dist.setdefault(cat, {"total": 0, "gt_pos": 0, "gt_neg": 0})
        bucket["total"] += 1
        if r["gt_positive"]:
            bucket["gt_pos"] += 1
        else:
            bucket["gt_neg"] += 1

    durs = [r["agent"].get("duration_s", 0.0) for r in records if r.get("agent")]
    tot_cost = sum(r["telemetry"].get("cost_usd", 0.0) for r in records if r.get("telemetry"))
    tot_steps = sum(r["telemetry"].get("steps", 0) for r in records if r.get("telemetry"))
    tot_reason = sum(r["telemetry"].get("reasoning_tokens", 0) for r in records if r.get("telemetry"))
    tot_in = sum(r["telemetry"].get("input_tokens", 0) for r in records if r.get("telemetry"))
    tot_out = sum(r["telemetry"].get("output_tokens", 0) for r in records if r.get("telemetry"))
    tot_cr = sum(r["telemetry"].get("cache_read_tokens", 0) for r in records if r.get("telemetry"))
    tot_retries = sum(r["telemetry"].get("retries", 0) for r in records if r.get("telemetry"))

    return {
        "total_records": len(records),
        "completed_ok": total_ok,
        "failed_count": len(records) - total_ok,
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "acc": acc,
        "pos_p": pos_p,
        "pos_r": pos_r,
        "pos_f1": pos_f1,
        "neg_p": neg_p,
        "neg_r": neg_r,
        "neg_f1": neg_f1,
        "fpr": fpr,
        "fnr": fnr,
        "quadrants": quads,
        "by_type": by_type,
        "by_introduced": by_intro,
        "category_distribution": cat_dist,
        "cost_stats": {
            "mean_duration_s": round(sum(durs) / len(durs), 2) if durs else 0.0,
            "total_duration_s": round(sum(durs), 2),
            "total_cost_usd": round(tot_cost, 4),
            "mean_cost_usd": round(tot_cost / len(records), 4) if records else 0.0,
            "total_steps": tot_steps,
            "mean_steps": round(tot_steps / len(records), 1) if records else 0.0,
            "total_reasoning_tokens": tot_reason,
            "total_input_tokens": tot_in,
            "total_output_tokens": tot_out,
            "total_cache_read_tokens": tot_cr,
            "total_retries": tot_retries,
        },
    }


def render_summary_md(
    run_id: str,
    model: str,
    dataset_label: str,
    records: list[dict[str, Any]],
    summary: dict[str, Any],
) -> str:
    s = summary
    cs = s["cost_stats"]
    lines = [
        f"# {dataset_label} TEBench 静态更新判断评测报告（`{run_id}`）",
        "",
        f"- **评测数据集**：`{dataset_label}`",
        f"- **评测模型**：`{model}`（OpenCode 纯静态模式，严格只读 `case.json` + `input/`，零标签泄露）",
        f"- **完成情况**：有效完成 **{s['completed_ok']} / {s['total_records']}**（失败/超时：{s['failed_count']}）",
        f"- **更新时间**：{datetime.now().astimezone().strftime('%Y-%m-%d %H:%M:%S %z')}",
        "",
        "## 1. 总体指标",
        "",
        f"- **混淆矩阵**（有效样本 {s['completed_ok']} 条）：TP={s['tp']}、FP={s['fp']}、TN={s['tn']}、FN={s['fn']}",
        f"- **总体**：Acc = **{s['acc']*100:.1f}%** | FPR（误报率）= **{s['fpr']*100:.1f}%** | FNR（漏报率）= **{s['fnr']*100:.1f}%**",
        f"- **阳性（需要更新）**：P = **{s['pos_p']*100:.1f}%** | R = **{s['pos_r']*100:.1f}%** | F1 = **{s['pos_f1']*100:.1f}%**",
        f"- **阴性（无需更新）**：P = **{s['neg_p']*100:.1f}%** | R = **{s['neg_r']*100:.1f}%** | F1 = **{s['neg_f1']*100:.1f}%**",
        "",
        "| 方法（模型） | Acc (%) | 阳 P (%) | 阳 R (%) | 阳 F1 (%) | 阴 P (%) | 阴 R (%) | 阴 F1 (%) | FPR (%) | FNR (%) | 均耗时 (s) |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        f"| **TEBench 风格纯模型（`{model}`, n={s['completed_ok']}）** | **{s['acc']*100:.1f}** | **{s['pos_p']*100:.1f}** | **{s['pos_r']*100:.1f}** | **{s['pos_f1']*100:.1f}** | **{s['neg_p']*100:.1f}** | **{s['neg_r']*100:.1f}** | **{s['neg_f1']*100:.1f}** | **{s['fpr']*100:.1f}** | **{s['fnr']*100:.1f}** | **{cs['mean_duration_s']:.1f}** |",
        "",
        "## 2. 四象限与分组结果",
        "",
        "### 四象限分布",
        "",
        "| 象限 | 有效样本数 | 判对数 | 准确率 / 召回或特异度 (%) |",
        "| --- | ---: | ---: | ---: |",
    ]
    for title, _, _ in SYSTEM_GROUPS:
        q = s["quadrants"][title]
        lines.append(f"| {title} | {q['n']} | {q['correct']} | {q['acc']*100:.1f}% |")

    lines.extend([
        "",
        "### 按退化类型（6 类）",
        "",
        "| 退化类型 | 样本数 | Acc (%) | TP | FP | TN | FN |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for dt in DEGRADATION_TYPES:
        bt = s["by_type"][dt]
        lines.append(f"| `{dt}` | {bt['n']} | {bt['acc']*100:.1f}% | {bt['tp']} | {bt['fp']} | {bt['tn']} | {bt['fn']} |")

    lines.extend([
        "",
        "### 按阳性引入时机与可见性（`introduced` vs `preexisting`）",
        "",
        "| 分组 | 样本数 | 判对数 | 召回率 (%) |",
        "| --- | ---: | ---: | ---: |",
    ])
    for k, v in s["by_introduced"].items():
        lines.append(f"| `{k}` | {v['n']} | {v['correct']} | {v['recall']*100:.1f}% |")

    lines.extend([
        "",
        "## 3. 预测演化类别与成本统计",
        "",
        "| 模型自报类别 | 总预测数 | GT 阳性数 | GT 阴性数 |",
        "| --- | ---: | ---: | ---: |",
    ])
    for cat, b in sorted(s["category_distribution"].items()):
        lines.append(f"| `{cat}` | {b['total']} | {b['gt_pos']} | {b['gt_neg']} |")

    lines.extend([
        "",
        f"- **耗时**：均耗时 `{cs['mean_duration_s']:.1f} s`，总串行等效耗时 `{cs['total_duration_s']:.1f} s`",
        f"- **成本与 Token**：总费用 **\\${cs['total_cost_usd']:.4f}**（均 **\\${cs['mean_cost_usd']:.4f}/条**），总步数 `{cs['total_steps']}`（均值 `{cs['mean_steps']}`），Reasoning tokens `{cs['total_reasoning_tokens']:,}`，New input `{cs['total_input_tokens']:,}`，Cache read `{cs['total_cache_read_tokens']:,}`，Output `{cs['total_output_tokens']:,}`，重试 `{cs['total_retries']}` 次",
        "",
        "## 4. 逐样本明细",
        "",
        "| ID | Project | GT | Visibility | Type | Pred | Category | Correct | Dur (s) | Cost (USD) | Status |",
        "| --- | --- | --- | --- | --- | --- | --- | :---: | ---: | ---: | --- |",
    ])
    for r in sorted(records, key=lambda x: x["dir_id"]):
        pred_s = "—"
        cat_s = "—"
        corr_s = "—"
        if r["prediction"]:
            pred_s = "pos" if r["prediction"]["needs_update"] else "neg"
            cat_s = r["prediction"].get("category", "—")
            corr_s = "✅" if r["correct"] else "❌"
        dur = r.get("agent", {}).get("duration_s", 0.0)
        cost = r.get("telemetry", {}).get("cost_usd", 0.0)
        lines.append(
            f"| `{r['dir_id']}` | {r['project']} | {r['gt_label'][:3]} | {r['need_visibility']} | {r['degradation_type']} | {pred_s} | {cat_s} | {corr_s} | {dur:.1f} | {cost:.4f} | {r['status']} |"
        )
    return "\n".join(lines) + "\n"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run TEBench-style static LLM/Agent update-necessity judgment on HarnessSilenceNeed datasets."
    )
    parser.add_argument("--opencode-bin", default="opencode", help="Path or command name for opencode CLI.")
    parser.add_argument("--model", default="deepseek/deepseek-v4-pro", help="Model identifier passed to opencode.")
    parser.add_argument("--run-id", default="tebench-llm", help="Run identifier used for default output/run directories.")
    parser.add_argument(
        "--dataset-dir",
        type=Path,
        default=None,
        help="Dataset directory on filesystem (default: Dataset/Dataset-v10/dataset if present, else Dataset/Dataset-v9).",
    )
    parser.add_argument("--git-repo", type=Path, default=None, help="Git repository path for git-archive mode.")
    parser.add_argument(
        "--dataset-rel",
        default=None,
        help="Dataset relative path inside --git-repo (e.g. Dataset/Dataset-v10/dataset).",
    )
    parser.add_argument("--git-ref", default="HEAD", help="Git ref/branch/commit for --git-repo mode.")
    parser.add_argument("--out-dir", type=Path, default=None, help="Output directory for results.json and summary.md.")
    parser.add_argument("--runs-dir", type=Path, default=None, help="Directory for per-case stdout/stderr logs.")
    parser.add_argument(
        "--work-dir",
        type=Path,
        default=None,
        help="Temporary sandbox root directory (default: <tempdir>/tebench_llm_work/<run-id>).",
    )
    parser.add_argument("--ids", default="", help="Comma-separated dir_id filter (e.g. V3-01,V3-20).")
    parser.add_argument("--limit", type=int, default=0, help="Limit the number of selected samples (0 = all).")
    parser.add_argument("--workers", type=int, default=3, help="Concurrent worker count.")
    parser.add_argument("--timeout", type=int, default=300, help="Per-case timeout in seconds.")
    parser.add_argument("--resume", action="store_true", help="Skip cases already recorded with status=ok.")
    parser.add_argument(
        "--unset-proxy",
        action="store_true",
        help="Unset HTTP(S)_PROXY/ALL_PROXY environment variables for the opencode subprocess.",
    )
    parser.add_argument(
        "--extra-arg",
        action="append",
        default=[],
        help="Additional argument forwarded to `opencode run` (repeatable).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Load and display selected samples without invoking opencode.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    all_samples, dataset_label = load_samples(
        dataset_dir=args.dataset_dir,
        git_repo=args.git_repo,
        dataset_rel=args.dataset_rel,
        git_ref=args.git_ref,
    )
    if args.ids.strip():
        wanted = {x.strip() for x in args.ids.split(",") if x.strip()}
        selected = [s for s in all_samples if s["dir_id"] in wanted]
    else:
        selected = all_samples
    if args.limit > 0:
        selected = selected[: args.limit]

    if args.dry_run:
        mode = f"git({args.git_ref}:{args.dataset_rel})" if args.git_repo else "filesystem"
        print(
            f"[dry-run] dataset={dataset_label} mode={mode} total={len(all_samples)} selected={len(selected)} model={args.model}"
        )
        for s in selected:
            print(
                f"  - {s['dir_id']} | {s['project']} | {s['label']} / {s['need_visibility']} / "
                f"intro={s['introduced_by_this_change']} / {s['degradation_type']} | {s['path']}"
            )
        return 0

    executable = shutil.which(args.opencode_bin)
    if not executable and Path(args.opencode_bin).is_file():
        executable = str(Path(args.opencode_bin).resolve())
    if not executable:
        raise FileNotFoundError(f"opencode executable not found: {args.opencode_bin}")

    results_dir = args.out_dir if args.out_dir is not None else (SCRIPT_DIR / "results" / args.run_id)
    runs_dir = args.runs_dir if args.runs_dir is not None else (SCRIPT_DIR / "runs" / args.run_id)
    work_root = (
        args.work_dir
        if args.work_dir is not None
        else (Path(tempfile.gettempdir()) / "tebench_llm_work" / args.run_id)
    )
    results_path = results_dir / "results.json"
    summary_path = results_dir / "summary.md"

    existing_by_id: dict[str, dict[str, Any]] = {}
    if args.resume and results_path.is_file():
        prev = json.loads(results_path.read_text(encoding="utf-8"))
        for rec in prev.get("records", []):
            existing_by_id[rec["dir_id"]] = rec

    selected_ids = {s["dir_id"] for s in selected}
    pending: list[tuple[int, dict[str, Any]]] = []
    for idx, s in enumerate(all_samples, 1):
        if s["dir_id"] not in selected_ids:
            continue
        prev_rec = existing_by_id.get(s["dir_id"])
        if args.resume and prev_rec and prev_rec.get("status") == "ok":
            continue
        pending.append((idx, s))

    print(
        f"Dataset={dataset_label} total={len(all_samples)}, selected={len(selected)}, to_run={len(pending)}, workers={args.workers}",
        flush=True,
    )

    lock = threading.Lock()

    def _persist() -> None:
        ordered = [existing_by_id[k] for k in sorted(existing_by_id)]
        summary = compute_summary(ordered)
        payload = {
            "run_id": args.run_id,
            "model": args.model,
            "dataset": dataset_label,
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "summary": summary,
            "records": ordered,
        }
        write_json(results_path, payload)
        write_text(summary_path, render_summary_md(args.run_id, args.model, dataset_label, ordered, summary))

    if existing_by_id:
        _persist()

    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        future_map = {
            pool.submit(
                evaluate_one,
                idx,
                s,
                work_root,
                runs_dir,
                executable,
                args.model,
                args.timeout,
                git_repo=args.git_repo,
                dataset_rel=args.dataset_rel,
                git_ref=args.git_ref,
                unset_proxy=args.unset_proxy,
                extra_args=args.extra_arg,
            ): s["dir_id"]
            for idx, s in pending
        }
        for fut in concurrent.futures.as_completed(future_map):
            did = future_map[fut]
            rec = fut.result()
            with lock:
                existing_by_id[did] = rec
                _persist()
                pred_str = (
                    f"{'POS' if rec['prediction']['needs_update'] else 'NEG'}({rec['prediction']['category']})"
                    if rec["prediction"]
                    else rec["status"].upper()
                )
                ok_flag = "OK" if rec["correct"] else ("MISS" if rec["correct"] is False else rec["status"])
                print(
                    f"[{len(existing_by_id)}/{len(selected) if not args.resume else len(existing_by_id)}] "
                    f"{did} gt={rec['gt_label'][:3]}({rec['need_visibility']}) -> {pred_str} [{ok_flag}] "
                    f"dur={rec.get('agent', {}).get('duration_s', 0):.1f}s cost=${rec.get('telemetry', {}).get('cost_usd', 0):.4f}",
                    flush=True,
                )

    ordered = [existing_by_id[k] for k in sorted(existing_by_id)]
    summary = compute_summary(ordered)
    print(
        f"DONE: ok={summary['completed_ok']}/{summary['total_records']} "
        f"Acc={summary['acc']*100:.1f}% PosF1={summary['pos_f1']*100:.1f}% "
        f"FPR={summary['fpr']*100:.1f}% Cost=${summary['cost_stats']['total_cost_usd']:.4f}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
