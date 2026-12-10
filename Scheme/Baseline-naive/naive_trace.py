"""朴素基线 · 可追溯版（naive + 强制输出判定过程）。

与 naive_ask.py 的唯一区别：
  1. 提示词强制模型输出"可追溯的判定过程"——每一步必须点明
     依据来自 diff 还是 harness、具体文件的哪一处代码、读出了什么、
     由此推出什么，最后把各步串成最终 needs_update 结论。
  2. 不再用 scheme_v9 后端的严格 json_schema 校验（网关对 claude 不强校验，
     会被打回）。改为直接用 openai SDK + response_format=json_object，
     容错解析（去 ``` 围栏 / 提取最外层 {...}）。

刻意与朴素基线保持一致（这样可比）：
  - 输入只有 change.diff + input/harness 全部文件 + 靶标名（无项目源码）。
  - 同样的 DIFF_CAP / HARNESS_CAP。
  - 同一个 226 字节 system prompt、reasoning_effort=high、同一网关/SDK 传输层。
  - 不允许弃权（二元判断），这是对基线最有利的设定。

模型默认 anthropic-ccmax/claude-opus-5-5（走 OpenAI 兼容端点路由）。
"""
from __future__ import annotations
import argparse, json, os, re, sys, time, traceback
from pathlib import Path

import openai

DIFF_CAP = 200 * 1024
HARNESS_CAP = 100 * 1024

SYSTEM = ('You are a static code reviewer for software maintenance: you decide whether a fuzz-testing '
          'harness must be updated after a library change. All evidence is in the user messages. '
          'Answer only with the requested structured output.')

# 与 naive_ask.py 的问题同源，但追加"可追溯判定过程"的硬性输出要求。
QUESTION = """Below is a change to a library, followed by the source of a fuzz-testing harness for that library.

Does the harness need to be updated as a result of this change?

Think like an auditor and SHOW YOUR WORK so another engineer can retrace every step from the raw evidence to your verdict. Return a single JSON object with exactly these keys:

- "needs_update": boolean. true if the OLD harness shown below must be changed because of this diff; false if it does not.
- "operational_surface": string. One or two sentences: what this harness actually exercises (the entry point, the calls it makes, where its fuzz bytes/flags come from). Ground it in specific lines of the harness source.
- "trace": an array of ordered steps. Each step is an object with:
    - "source": either "diff" or "harness" (which body of evidence this step reads).
    - "location": the exact place you are relying on — the file path plus the function name and/or the specific lines or a short verbatim code snippet. Be precise enough that someone could open that file and point at it.
    - "reads": what that code actually does / says (describe the evidence, do not yet conclude).
    - "infers": what that observation means for the question (the inference you draw from this specific evidence).
- "chain": string. Tie the steps together into the final argument: start from what the diff changes, cross to how the harness uses (or does not use) exactly that, and end at the needs_update value. This must read as one continuous line of reasoning, each link resting on a step above.

Rules for the trace:
- Cite real locations from the material below. Do not invent line numbers you cannot see; if a location has no line number, name the file and function or quote the snippet.
- The decisive link is almost always the join between a specific changed symbol/behavior in the diff and the specific way the harness touches (or ignores) it — make that join an explicit step.
- Base every inference only on the diff and harness shown; do not assume harness code that is not present."""


def clip(text, cap):
    raw = text.encode('utf-8', 'replace')
    if len(raw) <= cap:
        return text, False
    return raw[:cap].decode('utf-8', 'ignore') + '\n\n[... truncated ...]\n', True


def build_prompt(case_dir: Path):
    case = json.loads((case_dir / 'case.json').read_text())
    diff, diff_cut = clip((case_dir / 'input' / 'change.diff').read_text(errors='replace'), DIFF_CAP)
    parts, used, h_cut = [], 0, False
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


def extract_json(text: str):
    """容错解析：去掉 ```json 围栏，再退而提取最外层 {...}。"""
    t = text.strip()
    m = re.search(r'```(?:json)?\s*(.*?)\s*```', t, re.DOTALL)
    if m:
        t = m.group(1).strip()
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        i, j = t.find('{'), t.rfind('}')
        if i != -1 and j != -1 and j > i:
            return json.loads(t[i:j + 1])
        raise


def render_md(rec: dict) -> str:
    lines = [f"# {rec['project']} / {rec['target']}  ({rec['sample_id']})", '',
             f"**needs_update = {rec.get('needs_update')}**  "
             f"(真值：不用改 / needs_update=false)", '']
    data = rec.get('answer') or {}
    if data.get('operational_surface'):
        lines += ['**操作面 (operational surface):**', data['operational_surface'], '']
    tr = data.get('trace') or []
    if tr:
        lines += ['## 判定过程 (trace)', '']
        for k, step in enumerate(tr, 1):
            if not isinstance(step, dict):
                lines += [f'{k}. {step}', '']
                continue
            lines += [f"**步骤 {k} — 依据：{step.get('source','?')}**",
                      f"- 位置：`{step.get('location','')}`",
                      f"- 读到：{step.get('reads','')}",
                      f"- 推出：{step.get('infers','')}", '']
    if data.get('chain'):
        lines += ['## 串联到结论 (chain)', data['chain'], '']
    u = rec.get('usage') or {}
    lines += ['---', f"输入 token：{u.get('prompt_tokens')} ｜ 输出：{u.get('completion_tokens')} "
              f"(其中推理 {u.get('reasoning_tokens')}) ｜ 用时：{rec.get('seconds')}s",
              f"prompt 字节：{rec.get('prompt_bytes')} ｜ diff_truncated={rec.get('diff_truncated')} "
              f"harness_truncated={rec.get('harness_truncated')}"]
    return '\n'.join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--inputs', required=True, help='含若干 case.json 子目录的目录')
    ap.add_argument('--out', required=True)
    ap.add_argument('--model', default='anthropic-ccmax/claude-opus-5-5')
    ap.add_argument('--only', default='', help='逗号分隔的 sample_id 白名单；空=全部')
    ap.add_argument('--max-output-tokens', type=int, default=20000)
    args = ap.parse_args()

    client = openai.OpenAI(api_key=os.environ['OPENAI_API_KEY'],
                           base_url=os.environ['OPENAI_BASE_URL'], max_retries=0)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    only = {s for s in args.only.split(',') if s}
    cases = sorted(p for p in Path(args.inputs).iterdir() if (p / 'case.json').exists())
    if only:
        cases = [c for c in cases if c.name in only]

    records = []
    started = time.monotonic()
    for case_dir in cases:
        sid = case_dir.name
        folder = out / 'samples' / sid
        folder.mkdir(parents=True, exist_ok=True)
        prompt, case, flags = build_prompt(case_dir)
        (folder / 'prompt.txt').write_text(prompt)
        rec = {'sample_id': sid, 'project': case['project'], 'target': case['harness_target'],
               'prompt_bytes': len(prompt.encode()), **flags, 'model': args.model}
        t0 = time.monotonic()
        try:
            r = client.chat.completions.create(
                model=args.model,
                messages=[{'role': 'system', 'content': SYSTEM},
                          {'role': 'user', 'content': prompt}],
                max_completion_tokens=args.max_output_tokens,
                reasoning_effort='high',
                response_format={'type': 'json_object'},
                timeout=1200)
            txt = r.choices[0].message.content or ''
            (folder / 'response_raw.txt').write_text(txt)
            (folder / 'response_full.json').write_text(
                json.dumps(r.model_dump(), ensure_ascii=False, indent=2))
            data = extract_json(txt)
            rec['answer'] = data
            rec['needs_update'] = bool(data.get('needs_update'))
            u = r.usage
            ctd = getattr(u, 'completion_tokens_details', None)
            rec['usage'] = {'prompt_tokens': u.prompt_tokens, 'completion_tokens': u.completion_tokens,
                            'reasoning_tokens': getattr(ctd, 'reasoning_tokens', None),
                            'cached_tokens': getattr(getattr(u, 'prompt_tokens_details', None),
                                                     'cached_tokens', None)}
            rec['finish_reason'] = r.choices[0].finish_reason
            rec['error'] = None
        except Exception as exc:
            rec['needs_update'] = None
            rec['error'] = f'{type(exc).__name__}: {exc}'
            (folder / 'error.txt').write_text(traceback.format_exc())
        rec['seconds'] = round(time.monotonic() - t0, 2)
        (folder / 'record.json').write_text(json.dumps(rec, ensure_ascii=False, indent=2))
        if rec.get('error') is None:
            (folder / 'process.md').write_text(render_md(rec))
        records.append(rec)
        v = rec.get('needs_update')
        print(f"{len(records)}/{len(cases)} {sid} [{case['project']}]: "
              f"{'needs_update' if v else ('no_update' if v is False else 'ERROR')}"
              f" ({rec.get('seconds')}s)" + (f"  !! {rec['error']}" if rec.get('error') else ''),
              flush=True)

    records.sort(key=lambda r: r['sample_id'])
    (out / 'records.json').write_text(json.dumps(records, ensure_ascii=False, indent=2))
    (out / 'runtime.json').write_text(json.dumps({
        'wall_seconds': round(time.monotonic() - started, 3), 'model': args.model,
        'method': 'naive_single_question_with_traceable_process',
        'inputs': 'change.diff + harness only (no project source)',
        'diff_cap_bytes': DIFF_CAP, 'harness_cap_bytes': HARNESS_CAP,
        'response_format': 'json_object', 'reasoning_effort': 'high',
        'dropped': ['obligation_ledger', 'obligation_packets', 'evidence_store', 'citation_verification',
                    'scope_closure', 'five_premise_gate', 'multi_turn_cascade', 'project_source'],
    }, ensure_ascii=False, indent=2))
    print('done ->', out)


if __name__ == '__main__':
    main()
