"""用与 v8/v9 完全相同的指标口径评测朴素基线。

直接复用 scheme_v9.evaluation.metrics._binary，保证公式一字不差。
真值标签从任一 v9 跑次的 three_rows.json 读取（同一数据集，同一 sample_id）。
"""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'Scheme-v9' / 'src'))
from scheme_v9.evaluation.metrics import _binary

ap = argparse.ArgumentParser()
ap.add_argument('--run', required=True, help='朴素基线输出目录')
ap.add_argument('--labels', required=True, help='任一 v9 跑次的 three_rows.json')
args = ap.parse_args()

run = Path(args.run)
labels = {r['sample_id']: r for r in json.loads(Path(args.labels).read_text())}
records = json.loads((run / 'records.json').read_text())

rows, errors, truncated = [], [], []
for rec in records:
    sid = rec['sample_id']
    lab = labels.get(sid)
    if lab is None:
        print(f'!! 无标签: {sid}', file=sys.stderr)
        continue
    if rec.get('error'):
        errors.append(sid)
    if rec.get('diff_truncated') or rec.get('harness_truncated'):
        truncated.append(sid)
    rows.append({
        'sample_id': sid, 'truth': lab['truth'],
        'degradation_type': lab['degradation_type'], 'need_visibility': lab['need_visibility'],
        'truth_introduced_by_this_change': lab['truth_introduced_by_this_change'],
        # 调用失败视为未报警，与 v8/v9 对 unknown 的处理一致
        'maintenance_alarm': bool(rec.get('needs_update')),
        'answered': rec.get('needs_update') is not None,
    })

def matrix(subset):
    pos = [r for r in subset if r['truth'] == 'positive']
    neg = [r for r in subset if r['truth'] == 'negative']
    return _binary(sum(r['maintenance_alarm'] for r in pos), sum(r['maintenance_alarm'] for r in neg),
                   sum(not r['maintenance_alarm'] for r in neg), sum(not r['maintenance_alarm'] for r in pos))

out = {
    'method': 'naive_single_question',
    'samples': len(rows),
    'call_errors': errors,
    'truncated_inputs': truncated,
    'maintenance': matrix(rows),
    'maintenance_untruncated_only': matrix([r for r in rows if r['sample_id'] not in truncated]),
}

# 分层：退化类型 × 可见性
strata = {}
for key in ('degradation_type', 'need_visibility'):
    strata[key] = {}
    for val in sorted({r[key] for r in rows if r[key]}):
        grp = [r for r in rows if r[key] == val]
        p = [r for r in grp if r['truth'] == 'positive']
        n = [r for r in grp if r['truth'] == 'negative']
        strata[key][val] = {
            'positives': len(p), 'detected': sum(r['maintenance_alarm'] for r in p),
            'negatives': len(n), 'false_alarms': sum(r['maintenance_alarm'] for r in n),
        }
out['strata'] = strata

(run / 'evaluation.json').write_text(json.dumps(out, ensure_ascii=False, indent=2))
m = out['maintenance']
print(f"样本 {out['samples']}  调用失败 {len(errors)}  输入被截断 {len(truncated)}")
print(f"TP {m['tp']}  FP {m['fp']}  TN {m['tn']}  FN {m['fn']}")
print(f"ACC {m['accuracy']:.2%}  P {m['precision']:.1%}  R {m['recall']:.2%}  F1 {m['f1']:.2%}")
mu = out['maintenance_untruncated_only']
print(f"\n仅未截断子集: ACC {mu['accuracy']:.2%}  P {mu['precision']:.1%}  R {mu['recall']:.2%}  F1 {mu['f1']:.2%}")
print('\n按可见性:')
for k, v in strata['need_visibility'].items():
    print(f"  {k:10} 阳性 {v['detected']}/{v['positives']} 命中   阴性误报 {v['false_alarms']}/{v['negatives']}")
print('按退化类型:')
for k, v in strata['degradation_type'].items():
    print(f"  {k:16} 阳性 {v['detected']}/{v['positives']} 命中   阴性误报 {v['false_alarms']}/{v['negatives']}")
print('\n-> ' + str(run / 'evaluation.json'))
