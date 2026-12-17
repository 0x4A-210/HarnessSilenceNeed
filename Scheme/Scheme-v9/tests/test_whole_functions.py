from scheme_v9.budget import Budget
from scheme_v9.context.reader import Reader, load_case
from scheme_v9.llm.whole_functions import WholeFunctionBuilder, unit_errors

def builder(root, limit=200000):
    b = WholeFunctionBuilder(Reader(load_case(root), Budget({'max_lines': 10000})), {})
    b.limit = limit
    return b

def test_full_function_keeps_middle_and_reuses_overlapping_requests(make_input):
    code = 'int feature() {\n' + '  int x=0;\n' * 750 + '  MIDDLE_CONDITION();\n' + '  x++;\n' * 750 + '  return x;\n}\n'
    b = builder(make_input('int feature(){return 0;}\n', code))
    b.symbol('feature', 'return_contract', 'check whole function')
    records = list(b.units.values())
    assert len(records) == 1 and records[0]['complete']
    assert records[0]['end'] > 1500
    evidence_count = len(b.blocks)
    b.snippet('input/source/lib.c', 700, 800, 'overlapping call-site request')
    assert len(b.blocks) == evidence_count
    p = b.enrich_packet({})
    assert not unit_errors(p)
    assert 'MIDDLE_CONDITION();' in ''.join((e['text'] for e in p['evidence']))
    p['evidence'] = p['evidence'][:-1]
    assert unit_errors(p)

def test_unit_that_does_not_fit_is_pending_without_head_tail_partial(make_input):
    code = 'int feature() {\n' + '  do_something();\n' * 1000 + '}\n'
    b = builder(make_input('', code), 1000)
    b.symbol('feature', 'return_contract', 'read body')
    assert not b.blocks
    assert any((not u['complete'] for u in b.units.values()))
    assert unit_errors(b.enrich_packet({}))
    b.limit = 100000
    b.symbol('feature', 'return_contract', 'retry complete body')
    assert not unit_errors(b.enrich_packet({}))

def test_qualified_operator_returns_whole_body(make_input):
    code = 'struct Value {\n bool operator==(const Value &x) const {\n' + '  check();\n' * 700 + '  return value == x.value;\n }\n};\n'
    b = builder(make_input('', code, filename='lib.hpp'))
    b.symbol('Value::operator==', 'return_contract', 'check actual equality')
    assert any((u['unit_kind'] == 'function' and u['end'] - u['start'] > 700 and u['complete'] for u in b.units.values()))
    assert not unit_errors(b.enrich_packet({}))
