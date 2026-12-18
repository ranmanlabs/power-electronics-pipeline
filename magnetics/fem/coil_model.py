"""Induction-heating coil and vessel: builds the FEM bodies from a coil file and a utensil, solves, and returns what the
workbench needs: L with the vessel, the resistance the vessel reflects (Rwork) and the coil's own resistance (Rcoil = DC with
temperature and Litz lay, plus Litz proximity loss in the field actually present).

Usage (from magnetics/):
    uv run python fem/coil_model.py coils/template-2kW-hob.json coils/utensils.json --f 27000 --out coils/template-2kW-hob.result.json
"""
import argparse, json, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from axifem import Body, Problem, solve, results

RHO_CU_20, ALPHA_CU = 1.724e-8, 0.00393


def turns_of(c):
    out = []
    for i in range(c['turns']):
        r0 = c['r_inner_m'] + i * c['pitch_m']
        out.append((r0, r0 + c['width_m'], c['z_bottom_m'], c['z_bottom_m'] + c['height_m']))
    return out


def bodies_for(spec, ut=None, mats=None, mu_override=None):
    c = spec['coil']; turns = turns_of(c)
    top = c['z_bottom_m'] + c['height_m']
    r_out = turns[-1][1]
    b = [Body('near', 0.0, r_out + 0.04, -0.03, top + spec['gap_to_vessel_m'] + 0.03, h_edge=1e-3, h_max=2e-3)]
    fe = spec.get('ferrite')
    if fe:
        f_, mu = fe['fill'], fe['mu_r']
        b.append(Body('ferrite', fe['r0_m'], fe['r1_m'], fe['z0_m'], fe['z1_m'], mu_r=f_ * mu + 1 - f_,
                      mu_rr=f_ * mu + 1 - f_, mu_rz=1 / (f_ / mu + 1 - f_), h_edge=0.5e-3, h_max=1e-3))
    hc = min(c['width_m'], c['height_m']) / 4
    for i, t in enumerate(turns):
        b.append(Body(f'turn{i}', *t, turn=i, h_edge=hc, h_max=hc))
    if ut and ut.get('material'):
        m = dict(mats[ut['material']])
        if mu_override and m['mu_r'] > 1:
            m['mu_r'] = mu_override
        z0 = top + spec['gap_to_vessel_m']
        b.append(Body('vessel bottom', 0.0, ut['radius_m'], z0, z0 + ut['bottom_m'], mu_r=m['mu_r'], sigma=m['sigma'], h_max=1e-3))
        if ut.get('wall_height_m', 0) > 0:
            b.append(Body('vessel wall', ut['radius_m'] - ut['wall_m'], ut['radius_m'], z0 + ut['bottom_m'], z0 + ut['wall_height_m'],
                          mu_r=m['mu_r'], sigma=m['sigma'], h_max=2e-3))
    return b


def coil_dc(spec):
    c = spec['coil']; lz = c['litz']
    rho = RHO_CU_20 * (1 + ALPHA_CU * (c['temperature_C'] - 20))
    length = sum(2 * np.pi * (t[0] + t[1]) / 2 for t in turns_of(c)) * lz.get('lay_factor', 1.0)
    area = lz['strands'] * np.pi * lz['strand_d_m'] ** 2 / 4
    return rho * length / area, rho, length


def evaluate(spec, ut, mats, f, mu_override=None):
    Rdc, rho, length = coil_dc(spec)
    lz = spec['coil']['litz']
    prob = Problem(f, bodies_for(spec, ut, mats, mu_override), r_max=0.6, z_min=-0.6, z_max=0.6)
    t = time.time(); sol = solve(prob)
    r = results(sol, strands={'n': lz['strands'], 'd': lz['strand_d_m'], 'rho': rho})
    Rprox = r['R_proximity'] * lz.get('lay_factor', 1.0)
    return {'L_uH': r['L'] * 1e6, 'Rwork_ohm': r['R_eddy'], 'Rcoil_ohm': Rdc + Rprox, 'Rcoil_dc_ohm': Rdc, 'Rcoil_prox_ohm': Rprox,
            'energy_balance_pct': 100 * (r['R_from_losses'] - r['R_eddy']) / max(abs(r['R_eddy']), 1e-12) if r['R_eddy'] > 1e-9 else 0.0,
            'losses_share': {k: v / max(sum(r['losses_W_per_A2pk'].values()), 1e-30) for k, v in r['losses_W_per_A2pk'].items()},
            'nodes': r['mesh']['nodes'], 'seconds': round(time.time() - t, 2)}


def run(spec_file, ut_file, f, freqs=(20e3, 27e3, 35e3, 45e3, 60e3), mus=(50, 100, 200, 400)):
    spec = json.load(open(spec_file)); U = json.load(open(ut_file)); mats = U['materials']
    rows = []
    for ut in U['utensils']:
        e = evaluate(spec, ut, mats, f)
        rows.append({'name': ut['name'], 'allowed': ut['allowed'], 'material': ut.get('material'), 'proxy': ut.get('proxy'), **e})
    ref = rows[0]
    for r in rows:
        r['Rwork_x_ref'] = r['Rwork_ohm'] / ref['Rwork_ohm']; r['L_x_ref'] = r['L_uH'] / ref['L_uH']
    sweep_f = [{'f_Hz': fq, **{k: v for k, v in evaluate(spec, U['utensils'][0], mats, fq).items() if k in ('L_uH', 'Rwork_ohm', 'Rcoil_ohm')}} for fq in freqs]
    sweep_mu = [{'mu_r': m, **{k: v for k, v in evaluate(spec, U['utensils'][0], mats, f, mu_override=m).items() if k in ('L_uH', 'Rwork_ohm', 'Rcoil_ohm')}} for m in mus]
    return {'kind': 'workbench-coil-fem-result', 'version': 1, 'solver': 'magnetics/fem/axifem.py (axisymmetric, validated: fem/validation.json)',
            'coil_file': os.path.basename(spec_file), 'coil_status': spec.get('status', ''), 'coil': spec, 'frequency_Hz': f,
            'materials_note': U['note'], 'utensils': rows, 'frequency_sweep_reference_pan': sweep_f, 'mu_sweep_reference_pan': sweep_mu}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('coil'); ap.add_argument('utensils'); ap.add_argument('--f', type=float, default=27e3); ap.add_argument('--out')
    a = ap.parse_args()
    res = run(a.coil, a.utensils, a.f)
    out = a.out or a.coil.replace('.json', '.result.json')
    json.dump(res, open(out, 'w'), indent=1)
    print(f"{res['coil_file']} at {a.f/1e3:g} kHz  ({res['coil_status'][:60]}...)")
    print(f"{'Utensil':42s} {'L uH':>7s} {'Rwork':>8s} {'Rcoil':>7s} {'R x ref':>8s} {'L x ref':>8s}")
    for r in res['utensils']:
        print(f"{r['name'][:42]:42s} {r['L_uH']:7.1f} {r['Rwork_ohm']:8.3f} {r['Rcoil_ohm']:7.3f} {r['Rwork_x_ref']:8.3f} {r['L_x_ref']:8.3f}")
    print('Frequency sweep, reference pan:', ', '.join(f"{s['f_Hz']/1e3:g} kHz: {s['L_uH']:.1f} uH / {s['Rwork_ohm']:.2f} ohm" for s in res['frequency_sweep_reference_pan']))
    print('Permeability sweep, reference pan:', ', '.join(f"mu {s['mu_r']}: {s['L_uH']:.1f} uH / {s['Rwork_ohm']:.2f} ohm" for s in res['mu_sweep_reference_pan']))
    print('Wrote', out)


if __name__ == '__main__':
    main()
