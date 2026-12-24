"""Evaluate the C48-trained principles on v10, with/without experience."""
import argparse
import csv
import hashlib
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import tiktoken
from openai import OpenAI

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'harness-evaluation'))
import preprocess_cases as prep

DATA = HERE.parent / 'HarnessSilenceNeed-download/Dataset/Dataset-v10/dataset/cases'
OUT = HERE / 'v10-192-stage3'
TRAIN = HERE / 'c48-deepseek-training/stage2'
MODEL = 'deepseek/deepseek-v4.1-flash'


def case_paths():
    paths = []
    for folder, dirs, files in os.walk('\\\\?\\' + str(DATA.resolve())):
        if 'case.json' in files:
            paths.append(Path(folder) / 'case.json')
            dirs[:] = []
    return sorted(paths)


def prepare(path, enc):
    case = prep.prepare(path)
    old, new, harness = (case[k] for k in ('old_product', 'new_product', 'old_test'))
    hunks = case['production_hunks_data']
    fallback = False
    if not hunks:
        fallback = True
        diff = (path.parent / 'input/change.diff').read_text(encoding='utf-8', errors='replace')
        hunks = [{'path': h['path'], 'header': h['header'], 'old': '\n'.join(h['old']),
                  'new': '\n'.join(h['new'])} for h in prep.parse_diff(diff)]
        old = new = ''
    def size(s):
        return len(enc.encode(s, disallowed_special=()))
    def render(indices):
        return tuple('\n\n'.join(f"// {hunks[i]['path']} {hunks[i]['header']}\n" + hunks[i][side]
                                  for i in sorted(indices)) for side in ('old', 'new'))
    selected = list(range(len(hunks)))
    if fallback or size(old) + size(new) + size(harness) > 24000:
        if size(harness) >= 23000:
            raise ValueError('Harness exceeds input budget')
        terms = set(re.findall(r'[A-Za-z_][A-Za-z_0-9]{2,}', harness.lower()))
        def rank(i):
            words = set(re.findall(r'[A-Za-z_][A-Za-z_0-9]{2,}',
                                   (hunks[i]['old'] + hunks[i]['new']).lower()))
            return (-len(terms & words), i)
        selected = []
        used = size(harness)
        for i in sorted(range(len(hunks)), key=rank):
            a, b = render([i])
            cost = size(a) + size(b) + 8
            if used + cost <= 24000:
                selected.append(i)
                used += cost
        old, new = render(selected)
    digest = hashlib.sha256((old + '\0' + new + '\0' + harness).encode()).hexdigest()
    return case['case_id'], old, new, harness, dict(sha256=digest, total_hunks=len(hunks),
        selected_hunks=len(selected), fallback_all_paths=fallback)


def principles(name):
    with (TRAIN / f'final_{name}_experiences.csv').open(encoding='utf-8-sig', newline='') as f:
        return '\n'.join(row['Final Experience'].strip() for row in csv.DictReader(f))


def system_prompt(positive, negative, answer_first=False):
    parts = [
        'You are an expert software testing engineer specializing in analyzing production code changes and updating corresponding test cases.',
        'You will be given the old and new versions of production code along with the test code.',
        'Your task is to determine if the test code needs updates based on the changes in the production code.']
    if positive:
        parts += ["Here's what I learned from examples where tests DID need updating (Positive Experiences):", positive]
    if negative:
        parts += ["Here's what I learned from examples where tests did NOT need updating (Negative Experiences):", negative]
    if positive or negative:
        parts.append('Use these principles to help you judge better.')
    if answer_first:
        parts += ['Carefully analyze the provided code snippets.',
                  'On the first line output exactly yes or no. Use yes if the harness needs updating and no otherwise.',
                  'Then explain your reasoning on the following lines.']
        return '\n'.join(parts)
    parts += ['Carefully analyze the provided code snippets.',
              'Provide your reasoning first, explaining why the test code does or does not need updates based on the production code changes and the learned principles.',
              "Finally, conclude with a single word on a new line: 'yes' if the test code needs updating, or 'no' if it does not.",
              "Mandatory: Ensure your final answer is just 'yes' or 'no' on its own line after your reasoning."]
    return '\n'.join(parts)


def parse(text):
    m = re.search(r'\b(yes|no)\b', text, re.I)
    first = (int(m[1].lower() == 'yes') if m else None)
    if first is None:
        low = text.lower()
        if 'test code needs updating' in low or 'needs to be updated' in low:
            first = 1
        elif 'test code does not need updating' in low or 'no updates required' in low:
            first = 0
    matches = list(re.finditer(r'(?im)^\s*(yes|no)[.!]?\s*$', text))
    return first, int(matches[-1][1].lower() == 'yes') if matches else None


def metrics(rows, field):
    valid = [r for r in rows if r.get(field) in (0, 1)]
    tp = sum(r['label'] == 1 and r[field] == 1 for r in valid)
    fp = sum(r['label'] == 0 and r[field] == 1 for r in valid)
    fn = sum(r['label'] == 1 and r[field] == 0 for r in valid)
    tn = sum(r['label'] == 0 and r[field] == 0 for r in valid)
    div = lambda a, b: a / b if b else 0.0
    return dict(valid=len(valid), total=len(rows), TP=tp, FP=fp, FN=fn, TN=tn,
                Accuracy=div(tp+tn, len(valid)), Precision=div(tp, tp+fp),
                Recall=div(tp, tp+fn), F1=div(2*tp, 2*tp+fp+fn))


def report():
    trace = OUT / 'predictions.jsonl'
    rows = [json.loads(s) for s in trace.read_text(encoding='utf-8').splitlines()] if trace.exists() else []
    results = {}
    for mode in ('no_experience', 'with_experience'):
        group = [r for r in rows if r['mode'] == mode]
        fields = ('first', 'final_line', 'first_line') if OUT.name.endswith('answer-first') else ('first', 'final_line')
        results[mode] = {f: metrics(group, f) for f in fields}
    (OUT / 'metrics.json').write_text(json.dumps(results, indent=2), encoding='utf-8')


def main():
    global OUT
    ap = argparse.ArgumentParser()
    ap.add_argument('--preflight', action='store_true')
    ap.add_argument('--report', action='store_true')
    ap.add_argument('--workers', type=int, default=4)
    ap.add_argument('--answer-first', action='store_true')
    args = ap.parse_args()
    if args.answer_first:
        OUT = HERE / 'v10-192-stage3-answer-first'
    OUT.mkdir(exist_ok=True)
    if args.report:
        report()
        return
    os.environ.setdefault('TIKTOKEN_CACHE_DIR', str(Path.home() / 'AppData/Local/Temp/data-gym-cache'))
    enc = tiktoken.get_encoding('cl100k_base')
    paths = case_paths()
    assert len(paths) == 192, len(paths)
    pos, neg = principles('positive'), principles('negative')
    prompts = {'no_experience': system_prompt('', '', args.answer_first),
               'with_experience': system_prompt(pos, neg, args.answer_first)}
    trace = OUT / 'predictions.jsonl'
    done = {}
    if trace.exists():
        for line in trace.read_text(encoding='utf-8').splitlines():
            r = json.loads(line)
            if r.get('first') is not None:
                done[(r['id'], r['mode'])] = r
    client = None if args.preflight else OpenAI(api_key=os.environ['SMARTBRAIN_API_KEY'],
                                                base_url='https://api.360.cn/v1', timeout=300, max_retries=3)
    audits = []
    jobs = []
    for path in paths:
        cid, old, new, harness, audit = prepare(path, enc)
        audits.append(dict(id=cid, **audit))
        if args.preflight:
            continue
        label = {'positive': 1, 'negative': 0}[json.loads((path.parent / 'label.json').read_text(encoding='utf-8-sig'))['label']]
        user = (f'Below are the old and new versions of the production code and the old test code. '
                f'Please analyze them carefully based on the instructions and principles provided.\n\n'
                f'<old_prod>\n{old}\n</old_prod>\n\n<new_prod>\n{new}\n</new_prod>\n\n'
                f'<old_test>\n{harness}\n</old_test>\n\nRemember to provide reasoning and end with \'yes\' or \'no\'.')
        if args.answer_first:
            user = user.replace("Remember to provide reasoning and end with 'yes' or 'no'.",
                                "Answer yes or no on the first line, then explain your reasoning.")
        for mode, prompt in prompts.items():
            if (cid, mode) in done:
                continue
            jobs.append((cid, mode, label, prompt, user, audit))
    if not args.preflight:
        def predict(job):
            cid, mode, label, prompt, user, audit = job
            for attempt in range(3):
                response = client.chat.completions.create(model=MODEL, temperature=0,
                    max_tokens=8192 if attempt == 0 else 16384,
                    messages=[{'role': 'system', 'content': prompt}, {'role': 'user', 'content': user}])
                choice = response.choices[0]
                raw = choice.message.content or ''
                first, final = parse(raw)
                if choice.finish_reason == 'stop' and first is not None:
                    break
            else:
                first = final = None
            first_line = re.match(r'\s*(yes|no)[.!]?(?:\r?\n|$)', raw, re.I)
            return dict(id=cid, mode=mode, label=label, first=first, final_line=final,
                        first_line=int(first_line[1].lower() == 'yes') if first_line and first is not None else None,
                        finish_reason=choice.finish_reason, output=raw, **audit)
        failures = 0
        with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
            futures = {pool.submit(predict, job): (job[0], job[1]) for job in jobs}
            for n, future in enumerate(as_completed(futures), 1):
                try:
                    row = future.result()
                except Exception as exc:
                    failures += 1
                    print('ERROR', *futures[future], type(exc).__name__, flush=True)
                    continue
                with trace.open('a', encoding='utf-8') as f:
                    f.write(json.dumps(row, ensure_ascii=False) + '\n')
                if row['first'] is None:
                    failures += 1
                print('Saved', row['id'], row['mode'], f'{n}/{len(jobs)}', flush=True)
                if n % 10 == 0:
                    report()
        report()
        if failures:
            raise RuntimeError(f'{failures} predictions failed; rerun to resume')
    (OUT / 'input_audit.json').write_text(json.dumps(audits, indent=2), encoding='utf-8')
    print('Preflight complete' if args.preflight else 'Stage 3 complete', flush=True)
    if not args.preflight:
        report()


if __name__ == '__main__':
    main()
