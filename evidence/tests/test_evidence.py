"""The golden rules, tested.   uv run --no-project --with pytest python -m pytest evidence/tests -q"""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('evidence', ROOT / 'evidence/evidence.py')
E = importlib.util.module_from_spec(spec); spec.loader.exec_module(E)
CTX = {'in': {'x': 100.0, 'y': 103.0}, 'checks': {'good': {'level': 'ok', 'msg': 'm'}, 'bad': {'level': 'bad', 'msg': 'm'}, 'warn': {'level': 'warn', 'msg': 'm'}}}
CALC = dict(kind='calculation', basis='ran', check='good', says='s')
REF = dict(kind='reference_design', basis='read', says='s', source='S', where='p1', relation='equals', value={'is': 98}, tol_pct=5)
FIELD = dict(kind='field', basis='ran', says='s', relation='equals', value={'from': 'in.y'}, tol_pct=5)


def verdict(evs, **k):
    return E.assess(dict(dict(id='i', step='s', title='t', argument='a', owner='o', needs=[], value={'from': 'in.x'}, evidence=evs), **k), CTX)['verdict']


def test_two_different_kinds_are_needed():
    assert verdict([CALC, REF]) == 'ACCEPTED'
    assert verdict([CALC, CALC]) == 'OPEN'
    assert verdict([CALC]) == 'OPEN'


def test_field_evidence_when_needed():
    assert verdict([CALC, REF], needs=['field']) == 'OPEN'
    assert verdict([CALC, FIELD], needs=['field']) == 'ACCEPTED'


def test_memory_and_templates_never_support():
    assert verdict([CALC, dict(REF, basis='recalled')]) == 'OPEN'
    assert verdict([CALC, dict(FIELD, basis='template')]) == 'OPEN'
    assert verdict([CALC, REF], placeholder='guess') == 'OPEN'


def test_anything_against_is_a_conflict_that_only_a_person_resolves():
    against = dict(REF, value={'is': 50})
    assert verdict([CALC, REF, against]) == 'CONFLICT'
    assert verdict([CALC, REF, dict(against, basis='recalled')]) == 'CONFLICT'
    assert verdict([CALC, REF, dict(CALC, check='bad')]) == 'CONFLICT'
    assert verdict([CALC, REF, against], resolved={'by': '', 'why': 'w'}) == 'CONFLICT'
    assert verdict([CALC, REF, against], resolved={'by': 'Name', 'why': 'w'}) == 'ACCEPTED'
    assert verdict([CALC], resolved={'by': 'Name', 'why': 'w'}) == 'OPEN'


def test_warnings_carry_no_weight():
    assert verdict([dict(CALC, check='warn'), REF]) == 'OPEN'


def test_our_own_numbers_may_not_be_typed_in():
    with pytest.raises(E.RecordError, match='typed in'):
        verdict([dict(FIELD, value={'is': 100})])


def test_read_needs_a_place_and_equals_needs_a_tolerance():
    with pytest.raises(E.RecordError, match='where in it'):
        verdict([{k: v for k, v in REF.items() if k != 'where'}])
    with pytest.raises(E.RecordError, match='tol_pct'):
        verdict([{k: v for k, v in REF.items() if k != 'tol_pct'}])


def test_heater_record_loads_and_does_not_overclaim():
    rec, res = E.load(ROOT / 'evidence/induction-heater-2026-12-18.json')
    v = {r['item']['id']: r['verdict'] for r in res}
    assert v['coil.L'] == v['coil.R'] == v['inv.cres'] == 'OPEN'      # stand-in coil
    for r in res:                                                     # people fill these in
        assert not r['item']['confirmed_by'] and 'resolved' not in r['item']
    for n in range(1, len(rec['steps']) + 1):
        assert E.step_text(rec, res, n).startswith(f'## Step {n} of ')
