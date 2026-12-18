"""Cross-checks the in-house axisymmetric FEM (fem/axifem.py) against Elmer FEM on the same geometry.

Elmer is independent in mesh (Gmsh, unstructured, with a layered transfinite mesh through the skin depth of each plate),
assembly and solver (MagnetoDynamics2DHarmonic, axisymmetric). Both are read the same way: the coil impedance comes from the
flux linkage of the turns, Z = j w lambda / I, which depends only on the field in the coil.

Cases:
  halfspace  5 turns 5 mm below a thick magnetic-steel plate (also checked against Dodd-Deeds in fem/validate.py)
  hob        the template hob coil over a flat steel pan bottom with isotropic ferrite under it (walls left out of both models)

Run from magnetics/:  uv run python elmer/cross_check.py   (needs Docker and the workbench-elmer image, see elmer/Dockerfile)
"""
import json, os, subprocess, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'fem'))
from axifem import Body, Problem, solve, results, MU0
from analytic import dodd_deeds_dZ
import coil_model

IMAGE = 'workbench-elmer:latest'


def case_halfspace():
    from validate import TURNS, F, Z_SURF
    turns = TURNS
    plate = dict(name='plate', r0=0.0, r1=0.4, z0=Z_SURF, z1=Z_SURF + 0.006, mu_r=100.0, sigma=3e6)
    return dict(name='halfspace', f=F, turns=turns, plates=[plate], ferrite=None, r_max=0.6, z=(-0.6, 0.6),
                analytic=dodd_deeds_dZ(turns, F, 100.0, 3e6, Z_SURF, n=8))


def case_hob():
    spec = json.load(open(os.path.join(HERE, '..', 'coils', 'template-2kW-hob.json')))
    mats = json.load(open(os.path.join(HERE, '..', 'coils', 'utensils.json')))['materials']
    c = spec['coil']; turns = coil_model.turns_of(c); top = c['z_bottom_m'] + c['height_m']; z0 = top + spec['gap_to_vessel_m']
    m = mats['carbon_steel']; fe = spec['ferrite']
    plate = dict(name='pan bottom', r0=0.0, r1=0.11, z0=z0, z1=z0 + 0.003, mu_r=m['mu_r'], sigma=m['sigma'])
    ferr = dict(r0=fe['r0_m'], r1=fe['r1_m'], z0=fe['z0_m'], z1=fe['z1_m'], mu_r=20.0)   # isotropic in both codes for this check
    return dict(name='hob', f=27e3, turns=turns, plates=[plate], ferrite=ferr, r_max=0.6, z=(-0.6, 0.6), analytic=None)


def ours(cs):
    b = [Body('near', 0.0, max(t[1] for t in cs['turns']) + 0.04, -0.03, max(p['z1'] for p in cs['plates']) + 0.03, h_edge=1e-3, h_max=2e-3)]
    if cs['ferrite']:
        fe = cs['ferrite']; b.append(Body('ferrite', fe['r0'], fe['r1'], fe['z0'], fe['z1'], mu_r=fe['mu_r'], h_edge=0.5e-3, h_max=1e-3))
    for i, t in enumerate(cs['turns']):
        h = min(t[1] - t[0], t[3] - t[2]) / 4
        b.append(Body(f'turn{i}', *t, turn=i, h_edge=h, h_max=h))
    for p in cs['plates']:
        b.append(Body(p['name'], p['r0'], p['r1'], p['z0'], p['z1'], mu_r=p['mu_r'], sigma=p['sigma'], h_max=1e-3))
    t = time.time(); r = results(solve(Problem(cs['f'], b, cs['r_max'], cs['z'][0], cs['z'][1])))
    return {'L_uH': r['L'] * 1e6, 'R_ohm': r['R_eddy'], 'nodes': r['mesh']['nodes'], 'seconds': round(time.time() - t, 1)}


def geo(cs, fine):
    """Gmsh .geo: OpenCASCADE rectangles fragmented together; plates meshed transfinite with uniform layers of a tenth (fine: a sixteenth) of a skin depth."""
    w = 2 * np.pi * cs['f']; L = ['SetFactory("OpenCASCADE");', 'Mesh.MeshSizeExtendFromBoundary = 0;', 'Mesh.MeshSizeFromPoints = 0;', 'Mesh.MeshSizeFromCurvature = 0;']
    rects = []                       # (tag, kind, (r0, r1, z0, z1), extra)
    zlo, zhi = cs['z']
    L.append(f'Rectangle(1) = {{0, {zlo}, 0, {cs["r_max"]}, {zhi - zlo}}};')
    tag = 2
    if cs['ferrite']:
        fe = cs['ferrite']; L.append(f'Rectangle({tag}) = {{{fe["r0"]}, {fe["z0"]}, 0, {fe["r1"] - fe["r0"]}, {fe["z1"] - fe["z0"]}}};'); rects.append((tag, 'ferrite', fe)); tag += 1
    for i, t in enumerate(cs['turns']):
        L.append(f'Rectangle({tag}) = {{{t[0]}, {t[2]}, 0, {t[1] - t[0]}, {t[3] - t[2]}}};'); rects.append((tag, 'turn', i)); tag += 1
    for p in cs['plates']:
        L.append(f'Rectangle({tag}) = {{{p["r0"]}, {p["z0"]}, 0, {p["r1"] - p["r0"]}, {p["z1"] - p["z0"]}}};'); rects.append((tag, 'plate', p)); tag += 1
    inner = ', '.join(str(r[0]) for r in rects)
    L.append(f'BooleanFragments{{ Surface{{1}}; Delete; }}{{ Surface{{{inner}}}; Delete; }}')
    L.append(f'all() = Surface{{:}}; air() = all(); air() -= {{{inner}}};')
    # physical groups: 1 air, 2 ferrite, 3.. plates, then turns (contiguous ids for ElmerGrid)
    phys = [('air', 'air()')]
    if cs['ferrite']:
        phys.append(('ferrite', str(rects[0][0])))
    for r in rects:
        if r[1] == 'plate':
            phys.append((r[2]['name'], str(r[0])))
    for r in rects:
        if r[1] == 'turn':
            phys.append((f'turn{r[2]}', str(r[0])))
    for k, (nm, s) in enumerate(phys, start=1):
        L.append(f'Physical Surface("{nm}", {k}) = {{{s}}};')
    e = 1e-6
    L.append(f'bnd() = Curve In BoundingBox{{-{e}, {zlo}-{e}, -1, {e}, {zhi}+{e}, 1}};')
    L.append(f'bnd() += Curve In BoundingBox{{{cs["r_max"]}-{e}, {zlo}-{e}, -1, {cs["r_max"]}+{e}, {zhi}+{e}, 1}};')
    L.append(f'bnd() += Curve In BoundingBox{{-{e}, {zlo}-{e}, -1, {cs["r_max"]}+{e}, {zlo}+{e}, 1}};')
    L.append(f'bnd() += Curve In BoundingBox{{-{e}, {zhi}-{e}, -1, {cs["r_max"]}+{e}, {zhi}+{e}, 1}};')
    L.append('Physical Curve("outer", 1) = {bnd()};')
    # sizes: coil and near region via a box, plates transfinite
    hc = min(t[1] - t[0] for t in cs['turns']) / (6 if fine else 4)
    rmax_coil = max(t[1] for t in cs['turns']) + 0.01
    zmax_near = max(p['z1'] for p in cs['plates']) + 0.01
    L += ['Field[1] = Box;', f'Field[1].VIn = {hc};', f'Field[1].VOut = 0.02;', f'Field[1].XMin = 0; Field[1].XMax = {rmax_coil + 0.12};',
          f'Field[1].YMin = -0.02; Field[1].YMax = {zmax_near + 0.01};', 'Field[1].ZMin = -1; Field[1].ZMax = 1;', 'Field[1].Thickness = 0.1;',
          ]
    L.append('allvert() = {};')
    for r in rects:
        if r[1] != 'plate':
            continue
        p = r[2]; d = np.sqrt(2 / (w * MU0 * p['mu_r'] * p['sigma'])); th = p['z1'] - p['z0']
        nz = int(np.ceil((16 if fine else 10) * th / d)) + 1; nz = min(nz, 400)
        nr = int((p['r1'] - p['r0']) / (0.5e-3 if fine else 1e-3)) + 1
        L.append(f'pc() = Abs(Boundary{{ Surface{{{r[0]}}}; }});')
        L.append(f'vert() = Curve In BoundingBox{{{p["r0"]}-1e-6, {p["z0"]}-1e-6, -1, {p["r0"]}+1e-6, {p["z1"]}+1e-6, 1}};')
        L.append(f'vert() += Curve In BoundingBox{{{p["r1"]}-1e-6, {p["z0"]}-1e-6, -1, {p["r1"]}+1e-6, {p["z1"]}+1e-6, 1}};')
        L.append(f'hor() = pc(); hor() -= vert();')
        L.append(f'Transfinite Curve{{vert()}} = {nz};')
        L.append(f'Transfinite Curve{{hor()}} = {nr};')
        L.append(f'Transfinite Surface{{{r[0]}}};')
        L.append('allvert() += vert();')
        hmin = th / (nz - 1)
    # grade the air away from the plates' vertical edges, where the layered mesh is finest
    if any(r[1] == 'plate' for r in rects):
        L += ['Field[2] = Distance;', 'Field[2].CurvesList = {allvert()};', 'Field[2].NumPointsPerCurve = 400;',
              'Field[3] = Threshold;', 'Field[3].InField = 2;', f'Field[3].SizeMin = {hmin};', 'Field[3].SizeMax = 0.02;',
              'Field[3].DistMin = 0;', 'Field[3].DistMax = 0.02;',
              'Field[4] = Min;', 'Field[4].FieldsList = {1, 3};', 'Background Field = 4;']
    else:
        L.append('Background Field = 1;')
    L.append('Mesh.Algorithm = 1;')
    return '\n'.join(L) + '\n', phys


def sif(cs, phys):
    w = 2 * np.pi * cs['f']
    S = ['Header', '  CHECK KEYWORDS Warn', '  Mesh DB "." "mesh"', 'End', 'Simulation', '  Max Output Level = 4', '  Coordinate System = "Axi Symmetric"',
         '  Simulation Type = Steady', '  Steady State Max Iterations = 1', f'  Angular Frequency = {w!r}', 'End',
         'Constants', f'  Permeability Of Vacuum = {MU0!r}', 'End',
         'Equation 1', '  Active Solvers(1) = 1', 'End',
         'Solver 1', '  Equation = MgDyn2DHarmonic', '  Procedure = "MagnetoDynamics2D" "MagnetoDynamics2DHarmonic"',
         '  Variable = Potential[Potential re:1 Potential im:1]', '  Linear System Solver = Direct', '  Linear System Direct Method = Umfpack', 'End',
         'Solver 2', '  Exec Solver = After Simulation', '  Equation = ResultOutput', '  Procedure = "ResultOutputSolve" "ResultOutputSolver"',
         '  Output File Name = result', '  Output Format = gmsh', '  Scalar Field 1 = Potential re', '  Scalar Field 2 = Potential im', 'End']
    mats = []; plates = {p['name']: p for p in cs['plates']}
    for k, (nm, _) in enumerate(phys, start=1):
        if nm == 'air' or nm.startswith('turn'):
            mu, sg = 1.0, 0.0
        elif nm == 'ferrite':
            mu, sg = cs['ferrite']['mu_r'], 0.0
        else:
            mu, sg = plates[nm]['mu_r'], plates[nm]['sigma']
        S += [f'Material {k}', f'  Relative Permeability = {mu!r}', f'  Electric Conductivity = {sg!r}', 'End']
        bf = ''
        if nm.startswith('turn'):
            t = cs['turns'][int(nm[4:])]; J = 1.0 / ((t[1] - t[0]) * (t[3] - t[2]))
            S += [f'Body Force {k}', f'  Current Density = {J!r}', 'End']; bf = f'  Body Force = {k}'
        S += [f'Body {k}', f'  Name = "{nm}"', '  Equation = 1', f'  Material = {k}'] + ([bf] if bf else []) + ['End']
    S += ['Boundary Condition 1', '  Target Boundaries(1) = 1', '  Potential re = 0', '  Potential im = 0', 'End']
    return '\n'.join(S) + '\n'


def read_gmsh_result(path):
    txt = open(path).read().split('$')
    nodes, tris, fields = None, None, {}
    for blk in txt:
        lines = blk.strip().split('\n')
        if lines[0] == 'Nodes':
            n = int(lines[1]); a = np.array([l.split() for l in lines[2:2 + n]], float); nodes = {int(i): j for j, i in enumerate(a[:, 0])}; xy = a[:, 1:3]
        elif lines[0] == 'Elements':
            n = int(lines[1]); T = []
            for l in lines[2:2 + n]:
                p = l.split()
                if p[1] == '2':
                    nt = int(p[2]); T.append([nodes[int(x)] for x in p[3 + nt:6 + nt]])
            tris = np.array(T)
        elif lines[0] == 'NodeData':
            name = lines[2].strip('"'); k = 3 + int(lines[3]) + int(lines[4 + int(lines[3])]) + 2
            nn = int(lines[k - 1]); vals = np.zeros(len(nodes))
            for l in lines[k:k + nn]:
                p = l.split(); vals[nodes[int(p[0])]] = float(p[1])
            fields[name] = vals
    return xy, tris, fields


def flux_impedance(xy, tris, A, turns, f):
    """Z = j w lambda / I for 1 A, lambda = sum over turns of (2 pi / area) Int r A dA, on Elmer's own mesh (6-point rule)."""
    from axifem import QP, QW
    P = xy[tris]; area = 0.5 * np.abs((P[:, 1, 0] - P[:, 0, 0]) * (P[:, 2, 1] - P[:, 0, 1]) - (P[:, 2, 0] - P[:, 0, 0]) * (P[:, 1, 1] - P[:, 0, 1]))
    cen = P.mean(1); lam = 0j
    for t in turns:
        m = (cen[:, 0] > t[0]) & (cen[:, 0] < t[1]) & (cen[:, 1] > t[2]) & (cen[:, 1] < t[3])
        At = A[tris[m]]; s = 0j
        for q, wq in zip(QP, QW):
            s += np.sum(wq * area[m] * (q @ P[m, :, 0].T) * (At @ q))
        lam += 2 * np.pi * s / ((t[1] - t[0]) * (t[3] - t[2]))
    return 1j * 2 * np.pi * f * lam


def elmer(cs, fine=False):
    d = os.path.join(HERE, 'runs', cs['name'] + ('-fine' if fine else ''))
    os.makedirs(d, exist_ok=True)
    g, phys = geo(cs, fine)
    open(os.path.join(d, 'case.geo'), 'w').write(g)
    open(os.path.join(d, 'case.sif'), 'w').write(sif(cs, phys))
    open(os.path.join(d, 'ELMERSOLVER_STARTINFO'), 'w').write('case.sif\n1\n')
    cmd = ('gmsh -2 -format msh2 case.geo -o case.msh > gmsh.log 2>&1 && ElmerGrid 14 2 case.msh -autoclean -out mesh > grid.log 2>&1 '
           '&& ElmerSolver case.sif > solver.log 2>&1')
    t = time.time()
    p = subprocess.run(['docker', 'run', '--rm', '--platform', 'linux/amd64', '-v', f'{d}:/work', IMAGE, 'bash', '-c', cmd], capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f'Elmer run failed in {d}: see gmsh.log, grid.log, solver.log')
    res = os.path.join(d, 'mesh', 'result.msh')
    if not os.path.exists(res):
        res = os.path.join(d, 'result.msh')
    xy, tris, fl = read_gmsh_result(res)
    A = fl['potential re'] + 1j * fl['potential im'] if 'potential re' in fl else fl['Potential re'] + 1j * fl['Potential im']
    Z = flux_impedance(xy, tris, A, cs['turns'], cs['f'])
    return {'L_uH': Z.imag / (2 * np.pi * cs['f']) * 1e6, 'R_ohm': Z.real, 'nodes': len(xy), 'triangles': len(tris), 'seconds': round(time.time() - t, 1)}


def main():
    out = []
    for cs in (case_halfspace(), case_hob()):
        o = ours(cs); e = [elmer(cs, False), elmer(cs, True)]
        row = {'case': cs['name'], 'frequency_Hz': cs['f'], 'axifem': o, 'elmer': e,
               'diff_L_pct': [100 * (o['L_uH'] - x['L_uH']) / x['L_uH'] for x in e], 'diff_R_pct': [100 * (o['R_ohm'] - x['R_ohm']) / x['R_ohm'] for x in e]}
        out.append(row)
        print(f"{cs['name']}: axifem L {o['L_uH']:.4f} uH R {o['R_ohm']*1e3:.3f} mohm ({o['nodes']} nodes, {o['seconds']} s)")
        for x, nm in zip(e, ('coarse', 'fine')):
            print(f"   Elmer {nm}: L {x['L_uH']:.4f} uH R {x['R_ohm']*1e3:.3f} mohm ({x['nodes']} nodes, {x['seconds']} s)  "
                  f"diff L {100*(o['L_uH']-x['L_uH'])/x['L_uH']:+.2f}%  R {100*(o['R_ohm']-x['R_ohm'])/x['R_ohm']:+.2f}%")
    json.dump(out, open(os.path.join(HERE, 'cross_check.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
