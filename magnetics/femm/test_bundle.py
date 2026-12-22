"""Tests for the FEMM bundle, without FEMM: a stand-in records the commands, checks the drawing and returns known impedances.

    uv run --with pytest python -m pytest femm -q        (from magnetics/)
"""
import json, os, shutil, sys, types
import numpy as np, pytest
sys.path.insert(0, os.path.dirname(__file__))
import bundle
C = os.path.join(bundle.MAG, 'coils')


def test_drawing_is_closed_and_labels_are_inside_their_own_region():
    job = bundle.job_of(f'{C}/template-2kW-hob.json', f'{C}/utensils.json', 27e3)
    for c in job['cases']:
        segs = {tuple(s) for s in c['segments']}; nodes = set(c['nodes'])
        for a, b in segs:                                       # no corner may sit in the middle of a segment
            assert not [n for n in nodes if n not in (a, b) and a[0] <= n[0] <= b[0] and a[1] <= n[1] <= b[1]]
        for i, (r, p) in enumerate(zip(c['regions'], c['labels'])):
            r0, r1, z0, z1 = r['rect']
            assert r0 < p[0] < r1 and z0 < p[1] < z1
            for q in c['regions'][i + 1:]:
                a, b, d, e = q['rect']; assert not (a <= p[0] <= b and d <= p[1] <= e)
            per = sum(abs(a[0] - b[0]) + abs(a[1] - b[1]) for a, b in segs
                      if all(r0 <= n[0] <= r1 and z0 <= n[1] <= z1 for n in (a, b)) and ((a[0] == b[0] and a[0] in (r0, r1)) or (a[1] == b[1] and a[1] in (z0, z1))))
            assert per == pytest.approx(2 * (r1 - r0 + z1 - z0), abs=1e-4)
        assert sum(r['turn'] for r in c['regions']) in (5, 26)


def run_job(tmp_path, monkeypatch, scale_check=1.0, scale=1.0):
    coils = tmp_path / 'coils'; shutil.copytree(C, coils)
    p = bundle.make(str(coils / 'template-2kW-hob.json'), str(coils / 'utensils.json'), 27e3, str(tmp_path / 'job'))
    job = bundle.job_of(str(coils / 'template-2kW-hob.json'), str(coils / 'utensils.json'), 27e3)
    own = {u['name']: u for u in json.load(open(coils / 'template-2kW-hob.result.json'))['utensils']}
    w = 2 * np.pi * 27e3; Z = [complex(job['cases'][0]['exact_R_ohm'] * scale_check, 1)]
    Z += [complex(own[c['name']]['Rwork_ohm'], w * own[c['name']]['L_uH'] * 1e-6) * scale for c in job['cases'][1:]]
    calls = []; fake = types.ModuleType('femm')
    for n in ('openfemm newdocument mi_probdef mi_addnode mi_addsegment mi_addboundprop mi_selectsegment mi_setsegmentprop mi_clearselected mi_addcircprop '
              'mi_addmaterial mi_addblocklabel mi_selectlabel mi_setblockprop mi_saveas mi_analyze mi_loadsolution mo_close mi_close').split():
        setattr(fake, n, lambda *a, _n=n: calls.append((_n, a)))
    it = iter(Z); fake.mo_getcircuitproperties = lambda name: (1, next(it), 0)
    monkeypatch.setitem(sys.modules, 'femm', fake); monkeypatch.chdir(tmp_path / 'job')
    exec(compile(open(p).read(), p, 'exec'), {'__name__': '__main__'})
    return str(tmp_path / 'job' / 'femm_result.json'), str(coils), calls


def test_round_trip(tmp_path, monkeypatch):
    res, coils, calls = run_job(tmp_path, monkeypatch)
    p, out = bundle.read(res, coils)
    assert out['agree'] and out['coil_status'].startswith('TEMPLATE') and len(out['utensils']) == 7
    assert sum(1 for n, a in calls if n == 'mi_setblockprop' and a[3] == 'coil') == 5 + 7 * 26


def test_disagreement_is_reported(tmp_path, monkeypatch):
    res, coils, _ = run_job(tmp_path, monkeypatch, scale=1.2)
    assert not bundle.read(res, coils)[1]['agree']


def test_missed_exact_answer_is_refused(tmp_path, monkeypatch):
    res, coils, _ = run_job(tmp_path, monkeypatch, scale_check=1.05)
    with pytest.raises(SystemExit, match='exact answer'):
        bundle.read(res, coils)


def test_stale_result_is_refused(tmp_path, monkeypatch):
    res, coils, _ = run_job(tmp_path, monkeypatch)
    f = os.path.join(coils, 'template-2kW-hob.json'); s = json.load(open(f)); s['coil']['turns'] = 25; json.dump(s, open(f, 'w'))
    with pytest.raises(SystemExit, match='different coil'):
        bundle.read(res, coils)
