"""朴素基线（"许愿式"提问）——用于消融 v8/v9 的义务抽取流水线。

刻意丢掉的东西：义务台账、义务包切分、证据库、引用校验、范围闭合、
五前提门禁、多轮 cascade、项目整体源码。

刻意保持与 v9-gpt-1 一致的东西（这样唯一变量是"方法"）：
模型、网关、SDK 传输层（直接复用 scheme_v9 的 OpenAIAPI 后端）、
reasoning_effort、以及那 226 字节的 system prompt。

输入只有：change.diff + input/harness 下的全部文件 + 靶标名。
输出是二元判断，不允许弃答——这是对基线最有利的设定。
"""
from __future__ import annotations
import argparse, json, os, sys, time, traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'Scheme-v9' / 'src'))
from scheme_v9.budget import Budget
from scheme_v9.llm.backends import make_client

DIFF_CAP = 200 * 1024
HARNESS_CAP = 100 * 1024

SCHEMA = {
    'type': 'object', 'additionalProperties': False,
    'required': ['needs_update', 'reason'],
    'properties': {
        'needs_update': {'type': 'boolean'},
        'reason': {'type': 'string'},
    },
}

QUESTION = """Below is a change to a library, followed by the source of a fuzz-testing harness for that library.

Does the harness need to be updated as a result of this change?

Answer with needs_update (true or false) and a brief reason."""


def clip(text, cap):
    raw = text.encode('utf-8', 'replace')
    if len(raw) <= cap:
        return text, False
    return raw[:cap].decode('utf-8', 'ignore') + '\n\n[... truncated ...]\n', True


def build_prompt(case_dir: Path):
    case = json.loads((case_dir / 'case.json').read_text())
    diff, diff_cut = clip((case_dir / 'input' / 'change.diff').read_text(errors='replace'), DIFF_CAP)
    parts, used = [], 0
    h_cut = False
    for f in sorted((case_dir / 'input' / 'harness').rglob('*')):
        if not f.is_file():
            continue
        body = f.read_text(errors='replace')
        rel = f.relative_to(case_dir / 'input')
        if used + len(body.encode()) > HARNESS_CAP:
            h_cut = True
            break
        used += len(body.encode())
        parts.append(f'--- {rel} ---\n{body}')
    prompt = '\n'.join([
        QUESTION, '',
        f'Harness target: {case["harness_target"]}',
        f'Project: {case["project"]}', '',
        '=== LIBRARY CHANGE (diff) ===', diff, '',
        '=== HARNESS SOURCE ===', '\n\n'.join(parts),
    ])
    return prompt, case, {'diff_truncated': diff_cut, 'harness_truncated': h_cut}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--inputs', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--model', default='codex-ccmax/gpt-6.1-sol')
    ap.add_argument('--workers', type=int, default=6)
    args = ap.parse_args()

    llm = {
        'provider': 'openai_api',
        'model': args.model,
        'reasoning_effort': 'high',
        'timeout_seconds': 1200,
        'max_output_tokens': 32000,
        'structured_output_retries': 2,
        'structured_output_mode': 'json_schema',
        'transient_retries': 3,
        # 凭据沿用后端默认解析：OPENAI_API_KEY / OPENAI_BASE_URL（env.sh 已导出），
        # 与 v9-gpt-1 完全一致。
        # 与 v8 ClaudeCLI.SYSTEM 逐字节相同
        'system_prompt': ('You are a static code reviewer for software maintenance: you decide whether a fuzz-testing '
                          'harness must be updated after a library change. All evidence is in the user messages. '
                          'Answer only with the requested structured output.'),
    }
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    cases = sorted(p for p in Path(args.inputs).iterdir() if (p / 'case.json').exists())

    from concurrent.futures import ThreadPoolExecutor, as_completed

    def run_one(case_dir: Path):
        sid = case_dir.name
        folder = out / 'samples' / sid
        prompt, case, flags = build_prompt(case_dir)
        # 每个样本独立预算，避免全局时钟压缩超时
        budget = Budget({'seconds': 3600, 'max_llm_calls': 10, 'max_llm_input_tokens': 20_000_000})
        client = make_client(llm, budget)
        rec = {'sample_id': sid, 'project': case['project'], 'target': case['harness_target'],
               'prompt_bytes': len(prompt.encode()), **flags}
        try:
            data = client.infer(prompt, SCHEMA, folder / 'llm')
            rec['needs_update'] = bool(data['needs_update'])
            rec['reason'] = data['reason']
            rec['error'] = None
        except Exception as exc:
            rec['needs_update'] = None
            rec['reason'] = None
            rec['error'] = f'{type(exc).__name__}: {exc}'
            (folder / 'error.txt').parent.mkdir(parents=True, exist_ok=True)
            (folder / 'error.txt').write_text(traceback.format_exc())
        finally:
            rec['calls'] = [{k: c.get(k) for k in ('usage', 'seconds', 'error')} for c in client.calls]
            client.close()
        folder.mkdir(parents=True, exist_ok=True)
        (folder / 'record.json').write_text(json.dumps(rec, ensure_ascii=False, indent=2))
        return rec

    started = time.monotonic()
    records = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = {pool.submit(run_one, c): c.name for c in cases}
        for f in as_completed(futs):
            try:
                rec = f.result()
            except Exception as exc:
                rec = {'sample_id': futs[f], 'needs_update': None, 'error': f'{type(exc).__name__}: {exc}'}
            records.append(rec)
            v = rec.get('needs_update')
            print(f"{len(records)}/{len(cases)} {rec['sample_id']}: "
                  f"{'needs_update' if v else ('no_update' if v is False else 'ERROR')}", flush=True)
    records.sort(key=lambda r: r['sample_id'])
    (out / 'records.json').write_text(json.dumps(records, ensure_ascii=False, indent=2))
    (out / 'runtime.json').write_text(json.dumps({
        'wall_seconds': round(time.monotonic() - started, 3), 'concurrency': args.workers,
        'model': args.model, 'method': 'naive_single_question',
        'inputs': 'change.diff + harness only (no project source)',
        'diff_cap_bytes': DIFF_CAP, 'harness_cap_bytes': HARNESS_CAP,
        'dropped': ['obligation_ledger', 'obligation_packets', 'evidence_store', 'citation_verification',
                    'scope_closure', 'five_premise_gate', 'multi_turn_cascade', 'project_source'],
    }, ensure_ascii=False, indent=2))
    print('done ->', out)


if __name__ == '__main__':
    main()
