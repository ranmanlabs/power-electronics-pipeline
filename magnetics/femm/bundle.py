"""Coil and vessel as a job for FEMM 5, and its results back again.

    uv run python femm/bundle.py make coils/<coil>.json coils/utensils.json --f 27000     (from magnetics/)
        writes femm/jobs/<coil>-27kHz/femm_job.py: one self-contained script that builds, solves and saves every case
    femm_headless -run femm_job.py        (or File > Open in FEMM 5, or plain Python with pyfemm)
        writes femm_result.json next to the script
    uv run python femm/bundle.py read femm/jobs/<coil>-27kHz/femm_result.json
        checks it and writes coils/<coil>.femm.json, which the evidence record reads

The geometry comes from the same bodies as our own solver (fem/coil_model.py), so the two answer the same question with
different meshers and solvers. The first case has an exact textbook answer (Dodd and Deeds): if FEMM misses it, nothing
else in the file is believed. Commands follow the FEMM 5 manual (femm-qt v5.0.20261206, manual/magnpy.tex).
"""
import argparse, hashlib, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); MAG = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(MAG, 'fem'))
import coil_model
from axifem import Body
from analytic import dodd_deeds_dZ

BOX = 0.6            # outer boundary (A = 0), the same as coil_model.evaluate
CHECK_TOL = 2.0      # % on the case with an exact answer
AGREE_TOL = 5.0      # % between FEMM and our own solver
CHECK = {'turns': [(0.030 + i * 0.0025, 0.032 + i * 0.0025, 0.0, 0.003) for i in range(5)], 'sigma': 3.0e7, 'gap': 0.005}


def mm(x):
    return round(x * 1e3, 6)


def regions(bodies, f):
    """Bodies as non-overlapping rectangles in mm with a material and a mesh size. The face of a vessel towards the coil gets
    its own layer, five skin depths deep and meshed at a third of one, because that is where the eddy currents flow."""
    out = []
    for b in bodies:
        r = dict(name=b.name, rect=[mm(b.r0), mm(b.r1), mm(b.z0), mm(b.z1)], mur=b.mu_rr or b.mu_r, muz=b.mu_rz or b.mu_r,
                 sigma=b.sigma / 1e6, turn=b.turn >= 0, mesh=mm(b.h_max or 2e-3))
        if b.sigma > 0:
            d = mm(b.skin_depth(f)); r0, r1, z0, z1 = r['rect']
            r['mesh'] = round(min(d / 2, (z1 - z0) / 3, (r1 - r0) / 3), 5)
            if 'wall' not in b.name and z1 - z0 > 6 * d:
                zc = round(z0 + 5 * d, 6)
                out.append(dict(r, name=b.name + ' skin', rect=[r0, r1, z0, zc], mesh=round(d / 3, 5)))
                r = dict(r, rect=[r0, r1, zc, z1], mesh=round(d, 5))
            elif 'wall' not in b.name:
                r['mesh'] = round(min(d / 3, (z1 - z0) / 3), 5)
        out.append(r)
    return out


def drawing(regs):
    """Nodes, segments (split wherever another corner lies on them, each once) and a label point inside each region."""
    B = mm(BOX); rects = [[0.0, B, -B, B]] + [r['rect'] for r in regs]
    nodes = sorted({(r, z) for a in rects for r in a[:2] for z in a[2:]})
    segs = set()
    for r0, r1, z0, z1 in rects:
        for (a, b) in (((r0, z0), (r1, z0)), ((r0, z1), (r1, z1)), ((r0, z0), (r0, z1)), ((r1, z0), (r1, z1))):
            on = [n for n in nodes if a[0] <= n[0] <= b[0] and a[1] <= n[1] <= b[1]]
            segs |= set(zip(on, on[1:]))
    outer = [s for s in segs if (s[0][0] == s[1][0] == B) or (s[0][1] == s[1][1] and abs(s[0][1]) == B)]
    labels = []
    for i, r in enumerate(regs):
        r0, r1, z0, z1 = r['rect']; inner = [q['rect'] for q in regs[i + 1:]]
        pt = next((p for p in ((r0 + (r1 - r0) * u, z0 + (z1 - z0) * v) for u in (.5, .97, .03, .8) for v in (.5, .03, .97, .2))
                   if not any(a <= p[0] <= b and c <= p[1] <= d for a, b, c, d in inner)), None)
        if pt is None:
            raise ValueError('no free point for a label in ' + r['name'])
        labels.append([round(pt[0], 6), round(pt[1], 6)])
    return nodes, sorted(segs), sorted(outer), labels


def cases(spec, ut_file, f):
    c = CHECK; z = c['turns'][0][3] + c['gap']
    exact = dodd_deeds_dZ(c['turns'], f, 1.0, c['sigma'], z, n=8)
    coil = [Body('near', 0.0, 0.08, -0.02, 0.03, h_max=2e-3)] + [Body(f'turn{i}', *t, turn=i, h_max=5e-4) for i, t in enumerate(c['turns'])]
    plate = Body('plate', 0.0, 0.4, z, z + 0.006, sigma=c['sigma'])
    out = [dict(name='CHECK: coil under thick aluminium', exact_R_ohm=float(exact.real), regions=regions(coil + [plate], f))]
    for ut in ut_file['utensils']:
        out.append(dict(name=ut['name'], regions=regions(coil_model.bodies_for(spec, ut, ut_file['materials']), f)))
    for k in out:
        k['nodes'], k['segments'], k['outer'], k['labels'] = drawing(k['regions'])
    return out


SCRIPT = '''# FEMM 5 job written by magnetics/femm/bundle.py. Do not edit: make it again from the coil file.
# Run:  femm_headless -run femm_job.py     (or open it in FEMM 5, or: python femm_job.py with pyfemm installed)
import json
JOB = json.loads(r"""@@JOB@@""")
try:
    mi_addnode                      # inside FEMM the commands are already there
except NameError:
    from femm import *              # outside, through pyfemm
    openfemm(1)

rows = []
for k, c in enumerate(JOB["cases"]):
    newdocument(0)
    mi_probdef(JOB["f"], "millimeters", "axi", 1e-8, 0, 30)
    for n in c["nodes"]:
        mi_addnode(n[0], n[1])
    for s in c["segments"]:
        mi_addsegment(s[0][0], s[0][1], s[1][0], s[1][1])
    mi_addboundprop("A0", 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)
    for s in c["outer"]:
        mi_selectsegment((s[0][0] + s[1][0]) / 2, (s[0][1] + s[1][1]) / 2)
    mi_setsegmentprop("A0", 0, 1, 0, 0)
    mi_clearselected()
    mi_addcircprop("coil", 1, 1)    # 1 A, turns in series
    mi_addmaterial("air", 1, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0)
    top = JOB["box"] - 1
    mi_addblocklabel(top, top)
    mi_selectlabel(top, top)
    mi_setblockprop("air", 0, 20, "<None>", 0, 0, 0)
    mi_clearselected()
    for i, r in enumerate(c["regions"]):
        m = "m%d" % i
        mi_addmaterial(m, r["mur"], r["muz"], 0, 0, r["sigma"], 0, 0, 1, 0, 0, 0, 0, 0)
        x, y = c["labels"][i]
        mi_addblocklabel(x, y)
        mi_selectlabel(x, y)
        mi_setblockprop(m, 0, r["mesh"], "coil" if r["turn"] else "<None>", 0, 0, 1 if r["turn"] else 0)
        mi_clearselected()
    mi_saveas("case%d.fem" % k)
    mi_analyze(1)
    mi_loadsolution()
    p = mo_getcircuitproperties("coil")
    z = complex(p[1]) / complex(p[0])   # the turns are non-conducting stranded regions, so this is the reflected impedance only
    rows.append({"name": c["name"], "Z_re": z.real, "Z_im": z.imag})
    print(c["name"], z)
    mo_close()
    mi_close()

out = open("femm_result.json", "w")
out.write(json.dumps({"kind": "femm-coil-result", "job": JOB["id"], "f": JOB["f"], "coil_file": JOB["coil_file"], "cases": rows}))
out.close()
print("wrote femm_result.json")
'''


def job_of(coil_path, ut_path, f):
    spec = json.load(open(coil_path)); ut = json.load(open(ut_path))
    cs = cases(spec, ut, f)
    ident = hashlib.sha256(json.dumps([f, cs], sort_keys=True).encode()).hexdigest()[:16]
    return dict(id=ident, f=f, box=mm(BOX), coil_file=os.path.basename(coil_path), cases=cs)


def make(coil_path, ut_path, f, out=None):
    job = job_of(coil_path, ut_path, f)
    d = out or os.path.join(HERE, 'jobs', f"{os.path.splitext(job['coil_file'])[0]}-{f / 1e3:g}kHz")
    os.makedirs(d, exist_ok=True)
    slim = dict(job, cases=[{k: v for k, v in c.items() if k != 'exact_R_ohm'} for c in job['cases']])
    p = os.path.join(d, 'femm_job.py')
    open(p, 'w', newline='\n').write(SCRIPT.replace('@@JOB@@', json.dumps(slim)))
    return p


def read(result_path, coils_dir=None):
    coils = coils_dir or os.path.join(MAG, 'coils')
    res = json.load(open(result_path))
    if res.get('kind') != 'femm-coil-result':
        sys.exit('Not a FEMM result from femm_job.py')
    coil_path = os.path.join(coils, res['coil_file']); ut_path = os.path.join(coils, 'utensils.json')
    f = res['f']; job = job_of(coil_path, ut_path, f)
    if job['id'] != res['job']:
        sys.exit('This result was made from a different coil, utensil file or script version: make the job and run it again.')
    w = 2 * np.pi * f; got = {c['name']: c for c in res['cases']}
    exact = job['cases'][0]['exact_R_ohm']; chk = got[job['cases'][0]['name']]['Z_re']; err = 100 * (chk - exact) / exact
    if abs(err) > CHECK_TOL:
        sys.exit(f'FEMM misses the exact answer by {err:+.2f}% (limit {CHECK_TOL}%): the result is not used.')
    spec = json.load(open(coil_path)); U = json.load(open(ut_path)); rows = []
    for ut in U['utensils']:
        o = coil_model.evaluate(spec, ut, U['materials'], f); g = got[ut['name']]; L = g['Z_im'] / w * 1e6
        row = dict(name=ut['name'], L_uH=L, Rwork_ohm=g['Z_re'], own_L_uH=o['L_uH'], own_Rwork_ohm=o['Rwork_ohm'], diff_L_pct=100 * (L - o['L_uH']) / o['L_uH'],
                   diff_R_pct=100 * (g['Z_re'] - o['Rwork_ohm']) / o['Rwork_ohm'] if o['Rwork_ohm'] > 1e-6 else None)
        row['agree'] = bool(abs(row['diff_L_pct']) <= AGREE_TOL and (row['diff_R_pct'] is None or abs(row['diff_R_pct']) <= AGREE_TOL))
        rows.append(row)
    out = dict(kind='femm-coil-check', solver='FEMM 5', coil_file=res['coil_file'], coil_status=spec.get('status', ''), frequency_Hz=f,
               exact_check_error_pct=err, agree=all(r['agree'] for r in rows), utensils=rows)
    p = coil_path.replace('.json', '.femm.json'); json.dump(out, open(p, 'w'), indent=1)
    return p, out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sp = ap.add_subparsers(dest='cmd', required=True)
    m = sp.add_parser('make'); m.add_argument('coil'); m.add_argument('utensils'); m.add_argument('--f', type=float, default=27e3); m.add_argument('--out')
    r = sp.add_parser('read'); r.add_argument('result')
    a = ap.parse_args()
    if a.cmd == 'make':
        p = make(a.coil, a.utensils, a.f, a.out)
        print(f'wrote {p}\nRun it in that folder:  femm_headless -run femm_job.py\nThen:  uv run python femm/bundle.py read {os.path.join(os.path.dirname(p), "femm_result.json")}')
    else:
        p, o = read(a.result)
        print(f"FEMM against the exact answer: {o['exact_check_error_pct']:+.2f}%")
        for u in o['utensils']:
            print(f"  {u['name'][:42]:42s} L {u['L_uH']:7.1f} uH ({u['diff_L_pct']:+.1f}%)  R {u['Rwork_ohm']:7.3f} ohm" + ('' if u['diff_R_pct'] is None else f" ({u['diff_R_pct']:+.1f}%)") + ('' if u['agree'] else '   DISAGREES'))
        print('wrote', p); sys.exit(0 if o['agree'] else 1)


if __name__ == '__main__':
    main()
