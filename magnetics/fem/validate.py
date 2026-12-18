"""Validates the axisymmetric FEM against closed-form results. Run: uv run python fem/validate.py  (from magnetics/)

Case 1  Air-core coil, 5 turns of rectangular section: FEM inductance against the Maxwell/Grover filament sum.
Case 2  The same coil 5 mm below a thick aluminium plate (non-magnetic, 27 kHz, skin depth 0.5 mm): change in impedance
        (resistance and inductance) against Dodd and Deeds for a half-space.
Case 3  The same with magnetic steel (mu_r 100, 3 MS/m, skin depth 0.18 mm): the case that matters for pans, where the
        inductance rises from permeability and falls from eddy currents at once.
Case 4  Energy balance: the resistance from the coil's flux linkage must equal the resistance from the eddy-current losses.
Each case is repeated on a finer mesh to show the result has converged. Writes validation.json next to this file.
"""
import json, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from axifem import Body, Problem, solve, results
from analytic import air_inductance, dodd_deeds_dZ

F = 27e3
TURNS = [(0.030 + i * 0.0025, 0.030 + i * 0.0025 + 0.002, 0.0, 0.003) for i in range(5)]
GAP = 0.005                      # coil top to plate
Z_SURF = 0.003 + GAP


def coil_bodies(h):
    return [Body(f'turn{i}', *t, turn=i, h_edge=h, h_max=h) for i, t in enumerate(TURNS)]


def run(plate=None, fine=False):
    h = 0.25e-3 if fine else 0.5e-3
    bodies = [Body('near', 0.0, 0.08, -0.02, 0.03, h_edge=2 * h, h_max=4 * h)] + coil_bodies(h)
    if plate:
        mu, sig, thick = plate
        delta = np.sqrt(2 / (2 * np.pi * F * 4e-7 * np.pi * mu * sig))
        bodies.append(Body('plate', 0.0, 0.4, Z_SURF, Z_SURF + thick, mu_r=mu, sigma=sig,
                           h_edge=delta / (20 if fine else 10), h_max=(1.5e-3 if fine else 3e-3)))
    prob = Problem(F, bodies, r_max=0.6, z_min=-0.6, z_max=0.6, growth=0.15 if fine else 0.25)
    t = time.time(); sol = solve(prob); res = results(sol); res['seconds'] = time.time() - t
    return res


def pct(a, b):
    return 100 * (a - b) / abs(b)


def main():
    out = {'frequency_Hz': F, 'cases': []}
    L_an = air_inductance(TURNS, n=10)
    air = [run(), run(fine=True)]
    out['cases'].append({'case': 'Air-core inductance', 'analytic_uH': L_an * 1e6,
                         'fem_uH': [a['L'] * 1e6 for a in air], 'error_pct': [pct(a['L'], L_an) for a in air],
                         'mesh_nodes': [a['mesh']['nodes'] for a in air]})
    for label, plate in [('Aluminium plate (half-space), 35 MS/m', (1.0, 3.5e7, 0.02)),
                         ('Steel plate (half-space), mu_r 100, 3 MS/m', (100.0, 3e6, 0.006))]:
        dd = dodd_deeds_dZ(TURNS, F, plate[0], plate[1], Z_SURF, n=8)
        rows = []
        for k, fine in enumerate((False, True)):
            r = run(plate, fine)
            dZ_R = r['R_eddy']; dZ_L = r['L'] - air[k]['L']
            rows.append({'dR_ohm': dZ_R, 'dL_uH': dZ_L * 1e6, 'R_from_losses_ohm': r['R_from_losses'],
                         'err_dR_pct': pct(dZ_R, dd.real), 'err_dL_pct': pct(dZ_L, dd.imag / (2 * np.pi * F)),
                         'energy_balance_pct': pct(r['R_from_losses'], dZ_R), 'nodes': r['mesh']['nodes'], 'seconds': r['seconds']})
        out['cases'].append({'case': label, 'analytic_dR_ohm': dd.real, 'analytic_dL_uH': dd.imag / (2 * np.pi * F) * 1e6, 'fem': rows})
    with open(os.path.join(os.path.dirname(__file__), 'validation.json'), 'w') as fh:
        json.dump(out, fh, indent=1)
    # report
    c = out['cases'][0]
    print(f"Case 1  air-core L: analytic {c['analytic_uH']:.4f} uH; FEM {c['fem_uH'][0]:.4f} / {c['fem_uH'][1]:.4f} uH "
          f"(error {c['error_pct'][0]:+.2f}% / {c['error_pct'][1]:+.2f}%, coarse / fine)")
    for i, c in enumerate(out['cases'][1:], start=2):
        print(f"Case {i}  {c['case']}: Dodd-Deeds dR {c['analytic_dR_ohm']*1e3:.4f} mohm, dL {c['analytic_dL_uH']:+.4f} uH")
        for r, name in zip(c['fem'], ('coarse', 'fine')):
            print(f"        FEM {name}: dR {r['dR_ohm']*1e3:.4f} mohm ({r['err_dR_pct']:+.2f}%), dL {r['dL_uH']:+.4f} uH ({r['err_dL_pct']:+.2f}%), "
                  f"energy balance {r['energy_balance_pct']:+.3f}%, {r['nodes']} nodes, {r['seconds']:.1f} s")


if __name__ == '__main__':
    main()
