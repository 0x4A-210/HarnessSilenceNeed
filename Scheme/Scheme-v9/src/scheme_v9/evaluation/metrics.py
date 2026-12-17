from __future__ import annotations
from scheme_v9.evaluation.dimensions import CELLS
from scheme_v9.evaluation.dimensions import TYPES

def _rate(n, d):
    return n / d if d else None

def _binary(tp, fp, tn, fn):
    return {'tp': tp, 'fp': fp, 'tn': tn, 'fn': fn, 'accuracy': _rate(tp + tn, tp + fp + tn + fn), 'recall': _rate(tp, tp + fn), 'false_positive_rate': _rate(fp, fp + tn), 'false_negative_rate': _rate(fn, tp + fn), 'precision': _rate(tp, tp + fp), 'f1': _rate(2 * tp, 2 * tp + fp + fn)}

def maintenance_metrics(rows):
    pos = [r for r in rows if r['truth'] == 'positive']
    neg = [r for r in rows if r['truth'] == 'negative']
    maintenance = _binary(sum((r['maintenance_alarm'] for r in pos)), sum((r['maintenance_alarm'] for r in neg)), sum((not r['maintenance_alarm'] for r in neg)), sum((not r['maintenance_alarm'] for r in pos)))
    return {'maintenance': maintenance, 'maintenance_resolution': maintenance_resolution(rows)}


def maintenance_matrix(rows):
    result = {}
    for kind in (*TYPES, '合计'):
        result[kind] = {}
        for title, category, visibility in CELLS:
            group = [r for r in rows if (kind == '合计' or r['degradation_type'] == kind)
                     and r['truth'] == category and r['need_visibility'] == visibility]
            alarms = sum(r['maintenance_alarm'] for r in group)
            if category == 'positive':
                counts = {'detected': alarms}
            else:
                counts = {'false_alarms': alarms, 'no_alarm': len(group) - alarms}
            result[kind][title] = {'total': len(group), **counts}
    return result


def maintenance_resolution(rows):
    """Keep affirmative negatives separate from abstentions in alarm metrics."""
    counts = {truth: {status: sum((r['truth'] == truth and r['maintenance_verdict'] == status for r in rows)) for status in ('needs_update', 'satisfied_in_scope', 'unknown')} for truth in ('positive', 'negative')}
    positive, negative = (counts['positive'], counts['negative'])
    decided = sum((v for group in counts.values() for k, v in group.items() if k != 'unknown'))
    correct = positive['needs_update'] + negative['satisfied_in_scope']
    return {'counts': counts, 'negative_confirmation_rate': _rate(negative['satisfied_in_scope'], sum(negative.values())), 'satisfied_precision': _rate(negative['satisfied_in_scope'], negative['satisfied_in_scope'] + positive['satisfied_in_scope']), 'decided_rate': _rate(decided, len(rows)), 'strict_decision_accuracy': _rate(correct, len(rows)), 'decided_accuracy': _rate(correct, decided), 'policy': 'Unknown is abstention, not a confirmed negative; strict accuracy counts it as incorrect.'}
