"""Closed-form references for validating the FEM. Independent of the mesh and the solver.

1. Inductance of an air-core coil made of round turns of rectangular section: each turn is split into n x n circular
   filaments; distinct filaments couple by Maxwell's formula for coaxial loops (complete elliptic integrals), and each
   filament's self-inductance uses the geometric mean distance of a square (Grover). Converges as n grows.

2. Dodd and Deeds (J. Appl. Phys. 39, 1968): a set of coaxial filament loops above a conducting, permeable half-space.
   The change in coil impedance is
       dZ = j w mu0 pi sum_i sum_j w_i w_j r_i r_j Int_0^inf J1(a r_i) J1(a r_j) exp(-a (h_i + h_j)) R(a) da
   with the reflection coefficient R(a) = (mu_r a - a1) / (mu_r a + a1), a1 = sqrt(a^2 + j w mu0 mu_r sigma).
   Limits: sigma -> inf gives R = -1 (perfect image); sigma = 0 gives (mu_r - 1)/(mu_r + 1).
"""
import numpy as np
from scipy.special import ellipk, ellipe, j1

MU0 = 4e-7 * np.pi


def mutual_loops(a, b, d):
    """Mutual inductance of two coaxial circular filaments of radii a, b, axial separation d (Maxwell)."""
    k2 = 4 * a * b / ((a + b) ** 2 + d ** 2)
    k = np.sqrt(k2)
    return MU0 * np.sqrt(a * b) * ((2 / k - k) * ellipk(k2) - 2 / k * ellipe(k2))


def self_loop_square(R, s):
    """Self-inductance of a circular loop of radius R with a square section of side s (s << R), via the GMD of a square."""
    gmd = 0.44705 * s
    return MU0 * R * (np.log(8 * R / gmd) - 2)


def filaments(turns, n):
    """Split each turn (r0, r1, z0, z1) into n x n filaments. Returns arrays r, z and the side of each sub-square."""
    rs, zs, ss, tid = [], [], [], []
    for t, (r0, r1, z0, z1) in enumerate(turns):
        dr, dz = (r1 - r0) / n, (z1 - z0) / n
        for i in range(n):
            for k in range(n):
                rs.append(r0 + (i + 0.5) * dr); zs.append(z0 + (k + 0.5) * dz); ss.append(np.sqrt(dr * dz)); tid.append(t)
    return np.array(rs), np.array(zs), np.array(ss), np.array(tid)


def air_inductance(turns, n=6):
    """Inductance of series-connected turns, each carrying the same current spread uniformly over its section."""
    r, z, s, _ = filaments(turns, n)
    m = len(r)
    w = 1.0 / (n * n)                       # each filament carries 1/n^2 of the turn current
    L = 0.0
    for i in range(m):
        others = np.arange(m) != i
        L += w * w * (self_loop_square(r[i], s[i]) + mutual_loops(r[i], r[others], z[i] - z[others]).sum())
    return L


def dodd_deeds_dZ(turns, f, mu_r, sigma, z_surface, n=3, a_max=None, npts=40000):
    """Impedance change of the coil when a half-space (z >= z_surface) of the given material is added.
    Turns lie below the surface. Returns complex ohms."""
    r, z, _, _ = filaments(turns, n)
    h = z_surface - z                       # distance of each filament below the surface
    w_ = 2 * np.pi * f
    if a_max is None:
        a_max = 60.0 / (2 * h.min())        # exp(-120) beyond this
    a = np.linspace(1e-3, a_max, npts)
    a1 = np.sqrt(a ** 2 + 1j * w_ * MU0 * mu_r * sigma)
    Rr = (mu_r * a - a1) / (mu_r * a + a1)
    wt = 1.0 / (n * n)
    J = j1(np.outer(r, a))                  # filaments x a
    E = np.exp(-np.outer(h, a))
    G = (J * E) * r[:, None] * wt           # each filament's kernel
    S = G.sum(axis=0)                       # sum over i (and identically over j)
    integrand = S * S * Rr
    I = np.trapezoid(integrand, a)
    return 1j * w_ * MU0 * np.pi * I
