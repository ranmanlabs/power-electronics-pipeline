"""Axisymmetric time-harmonic eddy-current FEM for induction-heating coils and vessels.

Unknown: the azimuthal magnetic vector potential A(r, z) (phasor, peak values). Field: B_r = -dA/dz, B_z = (1/r) d(rA)/dr.
Equation: curl(nu curl A) + j w sigma A = J_s, with nu = 1/(mu0 mu_r) and an optional anisotropic reluctivity (nu_r acts on B_r,
nu_z on B_z) for laminated or bar ferrite. Weak form, per radian (the 2 pi cancels):

    Int nu_r r dA/dz dv/dz + nu_z (1/r) d(rA)/dr d(rv)/dr  +  j w sigma r A v  dr dz  =  Int J_s r v dr dz

Linear triangles on a tensor-product grid graded towards every material edge (cells of a tenth of a skin depth at conductor
surfaces; a quarter gave a 0.7% resistance error, a tenth about 0.1%), a 6-point degree-4 quadrature rule (interior points, so the 1/r term never meets the axis), A = 0 on the axis and on
the outer boundary. Coil turns are stranded (Litz): uniform current density, no eddy currents inside them.

Everything is SI. Validated against closed-form results in validate.py: air-core inductance (Maxwell/Grover filament sum) and a
coil over a conducting half-space (Dodd and Deeds), magnetic and non-magnetic.
"""
from dataclasses import dataclass, field
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla

MU0 = 4e-7 * np.pi

# 6-point degree-4 rule on the reference triangle (Dunavant): barycentric points and weights (sum 1)
_A, _B = 0.445948490915965, 0.091576213509771
QP = np.array([[1 - 2 * _A, _A, _A], [_A, 1 - 2 * _A, _A], [_A, _A, 1 - 2 * _A],
               [1 - 2 * _B, _B, _B], [_B, 1 - 2 * _B, _B], [_B, _B, 1 - 2 * _B]])
QW = np.array([0.223381589678011] * 3 + [0.109951743655322] * 3)


@dataclass
class Body:
    """A rectangle in the (r, z) half-plane. Later bodies override earlier ones where they overlap."""
    name: str
    r0: float
    r1: float
    z0: float
    z1: float
    mu_r: float = 1.0
    mu_rr: float = None          # radial relative permeability (anisotropic), defaults to mu_r
    mu_rz: float = None          # axial relative permeability, defaults to mu_r
    sigma: float = 0.0           # S/m; zero for stranded coil turns and ferrite
    turn: int = -1               # index of the coil turn this rectangle is, or -1
    h_edge: float = None         # mesh spacing at the body's edges (default: a quarter skin depth for conductors)
    h_max: float = None          # largest mesh spacing inside the body

    def skin_depth(self, f):
        if self.sigma <= 0:
            return np.inf
        return np.sqrt(2.0 / (2 * np.pi * f * MU0 * self.mu_r * self.sigma))


@dataclass
class Problem:
    f: float
    bodies: list
    r_max: float
    z_min: float
    z_max: float
    h_far: float = 0.02          # largest cell in the far air
    growth: float = 0.25         # spacing grows by this fraction per cell away from an edge
    h_air_edge: float = 1e-3     # spacing at edges of bodies that set none


def _spacing(b, f, default_edge):
    d = b.skin_depth(f)
    edge = b.h_edge if b.h_edge is not None else (min(d / 10, (b.z1 - b.z0) / 4, (b.r1 - b.r0) / 4) if np.isfinite(d) else default_edge)
    hmax = b.h_max if b.h_max is not None else (max(edge, min((b.z1 - b.z0), (b.r1 - b.r0)) / 3) if np.isfinite(d) else default_edge)
    return edge, hmax


def grid_1d(lo, hi, bodies, axis, f, prob):
    """Graded 1-D grid: breakpoints at every body edge, spacing h_edge there, growing linearly to the local maximum."""
    edges = {lo: prob.h_far, hi: prob.h_far}
    spans = []
    for b in bodies:
        a0, a1 = (b.r0, b.r1) if axis == 'r' else (b.z0, b.z1)
        a0, a1 = max(a0, lo), min(a1, hi)
        e, hm = _spacing(b, f, prob.h_air_edge)
        for x in (a0, a1):
            edges[x] = min(edges.get(x, np.inf), e)
        spans.append((a0, a1, hm))
    xs = sorted(edges)
    pts = [xs[0]]
    for a, c in zip(xs[:-1], xs[1:]):
        if c - a < 1e-12:
            continue
        hmax = min([hm for (s0, s1, hm) in spans if s0 <= a + 1e-12 and c <= s1 + 1e-12] + [prob.h_far])
        ha, hc = min(edges[a], hmax), min(edges[c], hmax)
        g = prob.growth
        h = lambda x: min(hmax, ha + g * (x - a), hc + g * (c - x))
        seg = [a]
        while seg[-1] < c:
            seg.append(seg[-1] + h(seg[-1]))
        seg = np.array(seg)
        if len(seg) > 2 and (seg[-1] - c) > 0.5 * (seg[-1] - seg[-2]):
            seg = seg[:-1]                              # drop the overshoot, then stretch to land on c
        seg = a + (seg - a) * (c - a) / (seg[-1] - a)
        pts.extend(seg[1:])
    return np.array(pts)


@dataclass
class Solution:
    prob: Problem
    nodes: np.ndarray            # (n, 2) r, z
    tris: np.ndarray             # (t, 3)
    A: np.ndarray                # complex nodal potential for 1 A peak in every turn
    tri_body: np.ndarray         # body index per triangle, -1 = air
    info: dict = field(default_factory=dict)


def solve(prob: Problem, current=1.0):
    f, w = prob.f, 2 * np.pi * prob.f
    rg = grid_1d(0.0, prob.r_max, prob.bodies, 'r', f, prob)
    zg = grid_1d(prob.z_min, prob.z_max, prob.bodies, 'z', f, prob)
    R, Z = np.meshgrid(rg, zg, indexing='ij')
    nodes = np.column_stack([R.ravel(), Z.ravel()])
    nr, nz = len(rg), len(zg)
    idx = np.arange(nr * nz).reshape(nr, nz)
    a, b, c, d = idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel(), idx[:-1, 1:].ravel()
    tris = np.vstack([np.column_stack([a, b, c]), np.column_stack([a, c, d])])

    # materials per triangle, by centroid
    P = nodes[tris]                                   # (t, 3, 2)
    cen = P.mean(axis=1)
    tb = np.full(len(tris), -1)
    for k, bd in enumerate(prob.bodies):
        inside = (cen[:, 0] > bd.r0) & (cen[:, 0] < bd.r1) & (cen[:, 1] > bd.z0) & (cen[:, 1] < bd.z1)
        tb[inside] = k
    nu_r = np.full(len(tris), 1 / MU0); nu_z = nu_r.copy(); sig = np.zeros(len(tris)); Js = np.zeros(len(tris))
    turn_area = {}
    for k, bd in enumerate(prob.bodies):
        m = tb == k
        nu_r[m] = 1 / (MU0 * (bd.mu_rr if bd.mu_rr is not None else bd.mu_r))
        nu_z[m] = 1 / (MU0 * (bd.mu_rz if bd.mu_rz is not None else bd.mu_r))
        sig[m] = bd.sigma
        if bd.turn >= 0:
            turn_area[bd.turn] = (bd.r1 - bd.r0) * (bd.z1 - bd.z0)
            Js[m] = current / turn_area[bd.turn]

    r1, z1 = P[:, 0, 0], P[:, 0, 1]; r2, z2 = P[:, 1, 0], P[:, 1, 1]; r3, z3 = P[:, 2, 0], P[:, 2, 1]
    det = (r2 - r1) * (z3 - z1) - (r3 - r1) * (z2 - z1)
    area = 0.5 * np.abs(det)
    dr = np.column_stack([z2 - z3, z3 - z1, z1 - z2]) / det[:, None]     # dN_i/dr
    dz = np.column_stack([r3 - r2, r1 - r3, r2 - r1]) / det[:, None]     # dN_i/dz
    K = np.zeros((len(tris), 3, 3)); M = np.zeros_like(K); F = np.zeros((len(tris), 3))
    for lam, wq in zip(QP, QW):
        rq = lam @ P[:, :, 0].T                                          # (t,)
        W = (wq * area)[:, None, None]
        L = lam[None, :, None] * np.ones((len(tris), 3, 1))
        Lt = np.transpose(L, (0, 2, 1))
        DR, DZ = dr[:, :, None], dz[:, :, None]
        DRt, DZt = dr[:, None, :], dz[:, None, :]
        K += W * (nu_r[:, None, None] * rq[:, None, None] * DZ * DZt
                  + nu_z[:, None, None] * (rq[:, None, None] * DR * DRt + L * DRt + DR * Lt + L * Lt / rq[:, None, None]))
        M += W * (sig * rq)[:, None, None] * L * Lt
        F += (wq * area * Js * rq)[:, None] * lam[None, :]
    rows = np.repeat(tris, 3, axis=1).ravel(); cols = np.tile(tris, (1, 3)).ravel()
    n = len(nodes)
    S = sp.coo_matrix(((K + 1j * w * M).ravel(), (rows, cols)), shape=(n, n)).tocsc()
    rhs = np.bincount(tris.ravel(), weights=F.ravel(), minlength=n).astype(complex)

    fixed = np.zeros(n, bool)
    fixed[idx[0, :]] = fixed[idx[-1, :]] = fixed[idx[:, 0]] = fixed[idx[:, -1]] = True
    free = ~fixed
    A = np.zeros(n, complex)
    A[free] = spla.spsolve(S[free][:, free], rhs[free])
    sol = Solution(prob, nodes, tris, A, tb, info={'nodes': n, 'triangles': len(tris), 'nr': nr, 'nz': nz})
    sol._cache = dict(P=P, area=area, dr=dr, dz=dz, sig=sig, turn_area=turn_area, current=current)
    return sol


def results(sol: Solution, strands=None):
    """Impedance and losses for 1 A peak in the coil.
    strands: optional dict {'n': strands per turn, 'd': strand diameter (m), 'rho': copper resistivity (ohm m)} for the
    Litz proximity loss (Sullivan's low-frequency formula, valid for strand diameter well below the copper skin depth)."""
    c = sol._cache; P, area, dr, dz, sig = c['P'], c['area'], c['dr'], c['dz'], c['sig']
    w = 2 * np.pi * sol.prob.f; I = c['current']
    At = sol.A[sol.tris]                                                # (t, 3)
    flux = 0j; loss = {}; prox = 0.0; Bsq_coil = 0.0
    tb = sol.tri_body
    turn_of = np.array([sol.prob.bodies[k].turn if k >= 0 else -1 for k in tb])
    dAdr = (At * dr).sum(1); dAdz = (At * dz).sum(1)
    for lam, wq in zip(QP, QW):
        rq = lam @ P[:, :, 0].T
        Aq = At @ lam
        wa = wq * area * 2 * np.pi * rq
        coil = turn_of >= 0
        if coil.any():
            ta = np.array([c['turn_area'][t] for t in turn_of[coil]])
            flux += np.sum(wa[coil] * Aq[coil] / ta)
            Br = -dAdz[coil]; Bz = Aq[coil] / rq[coil] + dAdr[coil]
            Bsq_coil += np.sum(wa[coil] * (np.abs(Br) ** 2 + np.abs(Bz) ** 2) / ta)    # sum over turns of section-averaged B^2 x length
        cond = sig > 0
        pl = 0.5 * w * w * sig[cond] * np.abs(Aq[cond]) ** 2 * wa[cond]
        for k in np.unique(tb[cond]):
            loss[sol.prob.bodies[k].name] = loss.get(sol.prob.bodies[k].name, 0.0) + pl[tb[cond] == k].sum()
    Z = 1j * w * flux / I
    out = {'f': sol.prob.f, 'L': Z.imag / w, 'R_eddy': Z.real, 'losses_W_per_A2pk': loss,
           'R_from_losses': 2 * sum(loss.values()) / I ** 2, 'mesh': sol.info}
    if strands:
        # P per unit length of one strand in a uniform field of peak B: pi w^2 B^2 d^4 / (128 rho). Strands per turn n.
        Pprox = strands['n'] * np.pi * w ** 2 * strands['d'] ** 4 / (128 * strands['rho']) * Bsq_coil
        out['R_proximity'] = 2 * Pprox / I ** 2
    return out
