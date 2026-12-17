from copy import deepcopy
import pytest
from scheme_v9.llm.evidence_locations import EvidenceStore, location_schema
from scheme_v9.llm.obligation_packets import plan_packets, encode_prompt, intervals_complete
from scheme_v9.llm.attribution.head import Head, aggregate
from scheme_v9.llm.schema import QUOTES, validate_schema
from scheme_v9.util import digest

def page(text, part=0, start=1, kind='harness', uid='file', **extra):
    return {'evidence_id': f'{kind}-{uid}-{part}', 'kind': kind, 'path': 'input/harness/fuzz.c' if kind == 'harness' else 'input/source/lib.c', 'text': text, 'unit_id': uid, 'part': part, 'start': start, 'end': start + len(text.splitlines()) - 1, 'sha256': digest(text.encode()), **extra}

def loc(uid, a=1, b=1, **extra):
    return {'unit_id': uid, 'start_line': a, 'end_line': b, 'role': 'primary', 'dependency_reason': '', **extra}

def test_cross_page_citation_extracts_original_text_and_hash():
    store = EvidenceStore({'evidence': [page('if (success()) {\n', start=250), page('  release();\n  goto cleanup;\n}\n', part=1, start=251)]})
    uid = next(iter(store.units))
    views = [store.view(uid, 250, 250), store.view(uid, 251, 253)]
    quote, block = store.resolve(loc(uid, 250, 253), views)
    assert quote['quote'] == 'if (success()) {\n  release();\n  goto cleanup;\n}\n'
    assert block['location']['quote_sha256'] == digest(quote['quote'].encode())
    with pytest.raises(ValueError, match='unprovided_lines'):
        store.resolve(loc(uid, 250, 253), views[:1])

@pytest.mark.parametrize('bad', [loc('missing'), loc('placeholder', 0), loc('placeholder', True), loc('placeholder', 2, 1)])
def test_invalid_addresses_are_rejected(bad):
    store = EvidenceStore({'evidence': [page('target_call();\n')]})
    uid = next(iter(store.units))
    if bad['unit_id'] == 'placeholder':
        bad['unit_id'] = uid
    with pytest.raises(ValueError):
        store.resolve(bad, [store.view(uid)])

def test_modified_content_cannot_reuse_old_hash():
    store = EvidenceStore({'evidence': [page('target_call();\n')]})
    uid = next(iter(store.units))
    view = store.view(uid)
    store.units[uid]['text'] = 'different_call();\n'
    with pytest.raises(ValueError, match='hash_mismatch'):
        store.resolve(loc(uid), [view])

def test_source_cannot_be_cited_as_harness():
    store = EvidenceStore({'evidence': [page('contract_call();\n', kind='source')]})
    uid = next(iter(store.units))
    raw = {'blockers': [{'harness_evidence': [loc(uid)]}]}
    result, _, errors, _ = store.materialize(raw, [store.view(uid)])
    assert errors[0]['pointer'] == '/blockers/0/harness_evidence/0'
    assert 'expected=harness:actual=source' in errors[0]['reason']
    assert result['blockers'][0]['harness_evidence'][0]['evidence_id'].startswith('INVALID:')

def test_wrong_id_relocation_is_unique_and_side_specific():
    store = EvidenceStore({'evidence': [page('unrelated_function();\n', uid='wrong', kind='source'), page('scrub_message(pkt, env);\n', uid='right', kind='source'), page('scrub_message(pkt, env);\n', uid='right', kind='harness')]})
    found = store.locate_legacy({'evidence_id': 'source-wrong-0', 'quote': 'scrub_message(pkt, env);'}, 'source')
    assert store.units[found['unit_id']]['original_unit_id'] == 'right'
    assert store.units[found['unit_id']]['kind'] == 'source'

def test_lossless_large_unit_partition_respects_serialized_cap():
    code = 'int body() {\n' + '    meaningful_call(12345);\n' * 9000 + '}\n'
    store = EvidenceStore({'evidence': [page(code, kind='source', change_ids=['g1']), page(code.replace('12345', '54321'), uid='other', kind='source', change_ids=['g1']), page('harness_entry();\n')]})
    instructions = 'Only the supplied evidence.' * 20
    batches = plan_packets(store, {'target': 'test', 'selected_change_ids': ['g1']}, instructions, max_chars=15000)
    assert len(batches) > 2
    assert all((len(encode_prompt(instructions, b)) <= 15000 for b in batches))
    views = [v for b in batches for v in b['evidence']]
    assert all((intervals_complete(views, u) for u in store.units.values()))

def test_no_truncation_when_seventeen_units_are_scheduled():
    store = EvidenceStore({'evidence': [page('contract_%d();\n' % i, uid=str(i), kind='source', change_ids=[f'g{i}']) for i in range(17)]})
    batches = plan_packets(store, {'selected_change_ids': [f'g{i}' for i in range(17)]}, 'review', max_chars=10000)
    assert {v['unit_id'] for b in batches for v in b['evidence']} == set(store.units)

def test_dependency_explanation_and_integer_types_are_enforced():
    store = EvidenceStore({'evidence': [page('contract_call();\n')]})
    uid = next(iter(store.units))
    with pytest.raises(ValueError, match='missing_dependency'):
        store.resolve(loc(uid, role='dependency'), [store.view(uid)])
    with pytest.raises(ValueError, match='integer'):
        validate_schema([loc(uid, 1.5)], location_schema(QUOTES))

def test_established_obligation_suffices_even_with_an_unresolved_candidate():
    assert aggregate([{'status': 'unknown'}], True) == 'unknown'
    assert aggregate([{'status': 'needs_update'}, {'status': 'unknown'}], False) == 'needs_update'
    assert aggregate([], False) == 'unknown'
    assert aggregate([], True) == 'satisfied_in_scope'

def test_citation_repair_cannot_rewrite_valid_fields(tmp_path):
    store = EvidenceStore({'evidence': [page('contract_call();\n')]})
    uid = next(iter(store.units))
    raw = {'blockers': [{'id': 'frozen', 'harness_evidence': [loc('wrong'), loc(uid)]}]}
    original = deepcopy(raw)

    class Client:

        def __init__(self, *args):
            self.calls = []

        def infer(self, prompt, schema, output):
            return {'repairs': [{'pointer': '/blockers/0/harness_evidence/0', 'replacement': loc(uid)}]}
    h = Head(None, tmp_path / 'head', {'whole_budget': {}, 'llm': {}}, Client)
    repaired = h.repair(raw, store, {'evidence': [store.view(uid)]}, tmp_path / 'head/stage')
    assert raw == original
    assert repaired['blockers'][0]['id'] == 'frozen'
    assert repaired['blockers'][0]['harness_evidence'][1] == raw['blockers'][0]['harness_evidence'][1]
    assert not store.materialize(repaired, [store.view(uid)])[2]
