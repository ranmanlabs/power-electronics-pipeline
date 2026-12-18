"""T1, the auxiliary flyback transformer: core, gap, turns, winding build, losses, leakage and temperature rise.

  python3 magnetics/flyback/t1.py [--study hardware/kicad/aux-flyback/study-aux.json]

Reads the workbench result (Lp, turns ratio, peak current, frequency, output) and writes
  magnetics/flyback/t1.json            the design, read by hardware/kicad/aux-flyback/design.py
  magnetics/flyback/T1-winding-spec.md the sheet for the transformer winder
and exits non-zero if any check fails. Standard library only.

Data sources (checked against the maker's documents, 18 December 2026):
  TDK E 20/10/6 (EF 20) datasheet, 10/22 (B66311 core, B66206 coil formers):
    Ae 32.1 mm², le 46.3 mm, Ve 1490 mm³; gapped AL for N87: 0.10 mm 345 nH, 0.15 250, 0.17 227, 0.25 171,
    0.50 103, 1.00 60 (set of one gapped and one ungapped core); N87 ungapped PV < 0.75 W/set at 200 mT, 100 kHz,
    100 °C. Coil former B66206B1110T001 (horizontal, 10 pins, 1 section): AN 34 mm², lN 41.2 mm, AR 42 µΩ;
    winding width 13.7 −0.25 mm between flanges; pins 0.45 mm square, 2 rows 15.24 mm apart, pitch 3.81 mm,
    PCB holes 1.0 +0.1 mm; GFR PBT, UL 94 V-0, class F (155 °C).
  TDK N87 material datasheet: Bs 490 mT at 25 °C, 390 mT at 100 °C (H = 1200 A/m, 10 kHz).
  TI UCC28C44 (SLUS458I): current-sense threshold 0.9 / 1.0 / 1.1 V, current-sense to output delay 70 ns max.
Assumed (stated in the output; replace when better data is in hand):
  N87 Steinmetz exponents alpha 1.4, beta 2.5 around 50-100 kHz and 50-200 mT (only one loss point is in the
  core datasheet); enamelled wire overall diameters are IEC 60317-0-1 grade 2 maxima; polyester tape 0.055 mm with
  adhesive; winding bulge 15 %; McLyman's surface-area rule for temperature rise.
"""
import argparse
import cmath
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
MU0 = 4e-7 * math.pi

CORE = dict(name="E 20/10/6 (EF 20)", maker="TDK", core_code="B66311", material="N87", Ae=32.1e-6, le=46.3e-3, Ve=1490e-9,
            mass_g=7.3, Bs_100=0.390, Bs_25=0.490, pv_ref=dict(P=0.75, B=0.200, f=100e3, T=100))
GAPS_N87 = {0.10: 345e-9, 0.15: 250e-9, 0.17: 227e-9, 0.25: 171e-9, 0.50: 103e-9, 1.00: 60e-9}  # mm: AL (TDK, approx.)
FORMER = dict(code="B66206B1110T001", maker="TDK", pins=10, AN=34e-6, lN=41.2e-3, bw_min=13.45e-3, bw_nom=13.7e-3,
              row_pitch=15.24e-3, pin_pitch=3.81e-3, hole=1.0e-3, body=(22.0e-3, 21.2e-3), height=16.8e-3, temp_class="F (155 °C)")
WIRE_G2 = {0.18: 0.217, 0.20: 0.239, 0.25: 0.297, 0.315: 0.367, 0.40: 0.459, 0.45: 0.513, 0.50: 0.566, 0.56: 0.630,
           0.60: 0.674, 0.63: 0.704}  # copper mm: max overall diameter mm, grade 2
UCC = dict(vcs_max=1.1, vcs_min=0.9, t_delay=70e-9)
R_SENSE = 1.8  # R11, design.py
ALPHA, BETA = 1.4, 2.5
TAPE = 0.055e-3
EDGE = 0.25e-3  # kept clear at each flange (lead-in, margin for the winder)
BULGE = 1.15
FILL_MAX = 0.85  # of the window height the former gives
B_LIMIT_FRAC = 0.80  # B at the worst-case current limit, as a fraction of Bs at 100 °C
J_MAX = 5.0e6  # A/m²
DT_MAX = 40.0  # K, temperature rise
T_AMB_INSIDE = 60.0  # °C, inside the appliance near the power stage (assumed)
RHO_CU_20, TC_CU = 1.724e-8, 0.00393


def rho_cu(T):
    return RHO_CU_20 * (1 + TC_CU * (T - 20))


def harmonics(shape, n_samples=4096, n_harm=40):
    """Fourier amplitudes (DC, then rms of each harmonic) of one period of shape(t/T)."""
    xs = [shape(k / n_samples) for k in range(n_samples)]
    out = [sum(xs) / n_samples]
    for h in range(1, n_harm + 1):
        c = sum(x * cmath.exp(-2j * math.pi * h * k / n_samples) for k, x in enumerate(xs)) * 2 / n_samples
        out.append(abs(c) / math.sqrt(2))
    return out


def dowell(delta, m):
    """Ratio Rac/Rdc of a winding of m layers (Dowell), delta = equivalent layer thickness / skin depth."""
    d = delta
    if d < 1e-6:
        return 1.0
    xi1 = (math.sinh(2 * d) + math.sin(2 * d)) / (math.cosh(2 * d) - math.cos(2 * d))
    xi2 = (math.sinh(d) - math.sin(d)) / (math.cosh(d) + math.cos(d))
    return d * (xi1 + (2 / 3) * (m * m - 1) * xi2)


def winding_loss(I_h, wire_d, n_strands, turns, layers, turns_per_layer, mlt, bw, f, T):
    """Copper loss with Dowell's factor at each harmonic; round wire as equivalent square layer."""
    rho = rho_cu(T)
    a = n_strands * math.pi * wire_d ** 2 / 4
    rdc = rho * turns * mlt / a
    skin = math.sqrt(rho / (math.pi * f * MU0))
    eta = min(0.99, turns_per_layer * n_strands * wire_d / bw)  # porosity
    p = I_h[0] ** 2 * rdc
    for h, Ih in enumerate(I_h[1:], start=1):
        delta = (math.sqrt(math.pi) / 2) * wire_d / (skin / math.sqrt(h)) * math.sqrt(eta)
        p += Ih ** 2 * rdc * dowell(delta, layers)
    irms = math.sqrt(sum(x * x for x in I_h))
    return dict(rdc=rdc, p=p, fr=p / (irms ** 2 * rdc) if irms else 1, irms=irms, J=irms / a, skin=skin)


def igse_loss(dB, t_rise, t_fall, f, k, alpha, beta, Ve):
    """Core loss per iGSE for a piecewise-linear flux: rise dB in t_rise, fall dB in t_fall, flat for the rest."""
    integ = sum(abs(math.cos(2 * math.pi * i / 2000)) ** alpha for i in range(2000)) * 2 * math.pi / 2000
    ki = k / ((2 * math.pi) ** (alpha - 1) * integ * 2 ** (beta - alpha))
    T = 1 / f
    pv = ki * dB ** (beta - alpha) / T * ((dB / t_rise) ** alpha * t_rise + (dB / t_fall) ** alpha * t_fall)
    return pv * Ve, pv


def leakage(sections, mlt, bw):
    """1-D leakage inductance referred to the primary, secondary shorted. sections: (kind, height, mmf_from, mmf_to)
    with mmf in primary turns per ampere."""
    integ = 0.0
    for _, h, a, b in sections:
        integ += h * (a * a + a * b + b * b) / 3
    return MU0 * mlt * integ / bw


def design(study):
    p, o = study["p"], study["outputs"]
    Lp, n_target, f = o["Lp"], o["n"], p["fsw"] * 1e3
    Vo, Vf, Iout = p["Vo"], p["Vf"], o["Iout"]
    Ipk = max(op["Ipk"] for op in o["ops"])
    vpre = study["p"].get("Vin_prePFC", 241.8)  # the bus before the PFC starts; the workbench now sizes from it
    vins = sorted({round(v, 1) for v in (vpre, *(op["Vin"] for op in o["ops"]))})
    I_lim = UCC["vcs_max"] / R_SENSE + max(vins) / Lp * UCC["t_delay"]
    checks = []

    def check(ok, what, detail):
        checks.append(dict(ok=bool(ok), what=what, detail=detail))

    # gap and turns: the smallest standard gap whose turn count keeps B below the limit at the worst current limit
    Ae, Bs = CORE["Ae"], CORE["Bs_100"]
    choice = None
    for g in sorted(GAPS_N87):
        AL = GAPS_N87[g]
        Np = round(math.sqrt(Lp / AL))
        Ns = max(1, round(Np / n_target))
        B_lim = Lp * I_lim / (Np * Ae)
        if B_lim <= B_LIMIT_FRAC * Bs:
            choice = (g, AL, Np, Ns, B_lim)
            break
    g, AL, Np, Ns, B_lim = choice
    L_actual = AL * Np ** 2
    n = Np / Ns
    Vr = n * (Vo + Vf)
    B_pk = Lp * Ipk / (Np * Ae)
    check(B_lim <= B_LIMIT_FRAC * Bs, "No saturation at the worst current limit",
          f"{I_lim:.3f} A (1.1 V / {R_SENSE} Ω + 70 ns delay at {max(vins):.0f} V) gives {B_lim * 1e3:.0f} mT; "
          f"limit {B_LIMIT_FRAC:.0%} of {Bs * 1e3:.0f} mT (N87, 100 °C) = {B_LIMIT_FRAC * Bs * 1e3:.0f} mT")
    check(abs(L_actual - Lp) / Lp < 0.03, "Inductance from AL and turns",
          f"{AL * 1e9:.0f} nH × {Np}² = {L_actual * 1e3:.3f} mH against {Lp * 1e3:.3f} mH from the study")
    check(abs(Vr - p["Vr"]) / p["Vr"] < 0.05, "Reflected voltage close to the study's",
          f"n = {Np}/{Ns} = {n:.3f}: Vr = {Vr:.1f} V against {p['Vr']:.0f} V; clamp {o['Vcl']:.0f} V = {o['Vcl'] / Vr:.2f} × Vr")

    # windings: P1 (one layer) | S | P2 (the rest), secondary sandwiched to cut leakage
    bw = FORMER["bw_min"]
    usable = bw - 2 * EDGE
    wp, wp_od = 0.20e-3, WIRE_G2[0.20] * 1e-3
    ws, ws_od, ws_n = 0.56e-3, WIRE_G2[0.56] * 1e-3, 1
    tpl_p = int(usable / wp_od)
    tpl_s = int(usable / (ws_od * ws_n))
    P1 = min(tpl_p, Np // 2)
    P1 = tpl_p if Np - tpl_p <= 2 * tpl_p else P1
    P2 = Np - P1
    lay_p1 = math.ceil(P1 / tpl_p)
    lay_p2 = math.ceil(P2 / tpl_p)
    lay_s = math.ceil(Ns / tpl_s)
    H_avail = FORMER["AN"] / FORMER["bw_nom"]
    stack = [("P1", lay_p1 * wp_od), ("tape", 2 * TAPE), ("S", lay_s * ws_od), ("tape", 2 * TAPE),
             ("P2", lay_p2 * wp_od + (lay_p2 - 1) * TAPE), ("tape", 2 * TAPE)]
    if lay_p1 > 1:
        stack[0] = ("P1", lay_p1 * wp_od + (lay_p1 - 1) * TAPE)
    H = sum(h for _, h in stack) * BULGE
    check(H <= FILL_MAX * H_avail, "Winding fits the former",
          f"build {H * 1e3:.2f} mm with {BULGE - 1:.0%} bulge, of {H_avail * 1e3:.2f} mm (AN {FORMER['AN'] * 1e6:.0f} mm² / "
          f"{FORMER['bw_nom'] * 1e3:.1f} mm): {H / H_avail:.0%}, limit {FILL_MAX:.0%}")
    check(lay_s == 1, "Secondary in one layer", f"{Ns} turns of {ws * 1e3:.2f} mm ({ws_od * 1e3:.3f} mm over enamel) "
          f"take {Ns * ws_od * 1e3:.1f} mm of {usable * 1e3:.2f} mm")

    # mean turn length of each section, growing with the build
    def mlt_at(h_mid):
        return FORMER["lN"] + 2 * math.pi * (h_mid - H_avail / 2)

    y, mlts = 0.0, {}
    for name, h in stack:
        mlts[name] = mlt_at(y + h / 2)
        y += h

    # currents at each input voltage, at the study's peak current (the controller limits it there)
    T_cu = T_AMB_INSIDE + DT_MAX  # copper temperature used for resistance (worst case)
    ops = []
    for Vin in vins:
        D = Lp * Ipk * f / Vin
        Is_pk = Ipk * n
        D2 = 2 * Iout / Is_pk  # delivers the output current
        prim = harmonics(lambda x: Ipk * x / D if x < D else 0.0)
        sec = harmonics(lambda x: Is_pk * (1 - x / D2) if x < D2 else 0.0)
        lp1 = winding_loss([c * 1 for c in prim], wp, 1, P1, lay_p1, min(P1, tpl_p), mlts["P1"], bw, f, T_cu)
        lp2 = winding_loss(prim, wp, 1, P2, lay_p2, min(P2, tpl_p), mlts["P2"], bw, f, T_cu)
        ls = winding_loss(sec, ws, ws_n, Ns, lay_s, Ns, mlts["S"], bw, f, T_cu)
        dB = Lp * Ipk / (Np * Ae)
        k = CORE["pv_ref"]["P"] / CORE["Ve"] / (CORE["pv_ref"]["f"] ** ALPHA * CORE["pv_ref"]["B"] ** BETA)
        pcore, pv = igse_loss(dB, D / f, D2 / f, f, k, ALPHA, BETA, CORE["Ve"])
        ops.append(dict(Vin=Vin, D=D, D2=D2, Ip_rms=lp1["irms"], Is_pk=Is_pk, Is_rms=ls["irms"], J_p=lp1["J"], J_s=ls["J"],
                        P_p=lp1["p"] + lp2["p"], P_s=ls["p"], Fr_p=lp2["fr"], Fr_s=ls["fr"], P_core=pcore, pv_kW_m3=pv / 1e3, dB=dB,
                        Rdc_p=lp1["rdc"] + lp2["rdc"], Rdc_s=ls["rdc"]))
    worst = max(ops, key=lambda x: x["P_p"] + x["P_s"] + x["P_core"])
    check(max(x["J_p"] for x in ops) <= J_MAX and max(x["J_s"] for x in ops) <= J_MAX, "Current density",
          f"primary {max(x['J_p'] for x in ops) / 1e6:.1f} A/mm², secondary {max(x['J_s'] for x in ops) / 1e6:.1f} A/mm² (limit {J_MAX / 1e6:.0f})")
    check(D2 + max(x["D"] for x in ops) < 0.95, "Stays in DCM at the lowest bus",
          f"D + D2 = {max(x['D'] for x in ops) + ops[0]['D2']:.2f} at {vins[0]:.0f} V")
    check(max(x["D"] for x in ops) <= 0.45, "Duty within the controller's maximum", f"D = {max(x['D'] for x in ops):.2f} at {vins[0]:.0f} V (UCC28C44 max 0.47)")
    P_tot = worst["P_p"] + worst["P_s"] + worst["P_core"]
    bx, by = FORMER["body"]
    A_surf = 2 * (bx * by) + 2 * (bx + by) * FORMER["height"] - bx * by  # without the face on the board
    dT = 450 * (P_tot / (A_surf * 1e4)) ** 0.826
    check(dT <= DT_MAX, "Temperature rise", f"{P_tot * 1e3:.0f} mW over {A_surf * 1e4:.1f} cm² gives about {dT:.0f} K "
          f"(limit {DT_MAX:.0f} K; hot spot {T_AMB_INSIDE + dT:.0f} °C against the former's class F 155 °C)")

    # leakage, 1-D, secondary shorted: MMF in primary turns per primary ampere
    h = dict(stack)
    secs = [("P1", h["P1"], 0, P1), ("tape", 2 * TAPE, P1, P1), ("S", h["S"], P1, -P2), ("tape", 2 * TAPE, -P2, -P2), ("P2", h["P2"], -P2, 0)]
    mlt_mean = sum(mlts[k] for k in ("P1", "S", "P2")) / 3
    Llk = leakage(secs, mlt_mean, bw)
    Llk_plain = leakage([("P", lay_p1 * wp_od + lay_p2 * wp_od + 2 * TAPE, 0, Np), ("tape", 2 * TAPE, Np, Np), ("S", h["S"], Np, 0)], mlt_mean, bw)
    Llk_est = 1.5 * Llk  # leads, terminations and end effects: 1-D models read low
    check(Llk_est / Lp <= p["llkPct"] / 100, "Leakage within the clamp's design",
          f"1-D {Llk * 1e6:.1f} µH, with 1.5× for leads and ends about {Llk_est * 1e6:.0f} µH = {Llk_est / Lp:.1%} of Lp "
          f"(clamp sized for {p['llkPct']} %; not interleaved it would be {Llk_plain * 1e6:.0f} µH 1-D)")
    check(Ns * ws_od <= usable, "Secondary turns fit one layer", f"{Ns} × {ws_od * 1e3:.3f} mm = {Ns * ws_od * 1e3:.1f} mm")

    piv = Vo + max(vins) / n
    vds = max(vins) + o["Vcl"]
    return dict(
        kind="flyback-transformer", ref="T1", version=1, study=study.get("study"),
        core=dict(CORE, gap_mm=g, AL_nH=AL * 1e9, order_core_gapped=f"B66311G{int(round(g * 1000)):04d}X187",  # TDK writes the gap in µm: 0.50 mm -> G0500
                  order_core_ungapped="B66311G0000X187", note_material="TDK lists gapped halves in N27 and N87 only; N97 exists ungapped (B66311G0000X197), gapped on request"),
        former=FORMER, yoke="2 × B66206A2010X000 (stainless spring clips, TDK)",
        Lp=Lp, L_from_AL=L_actual, Np=Np, Ns=Ns, n=n, Vr=Vr, Ipk=Ipk, I_limit_worst=I_lim, B_pk=B_pk, B_at_limit=B_lim,
        windings=[
            dict(name="P1", turns=P1, layers=lay_p1, wire_mm=wp * 1e3, strands=1, od_mm=wp_od * 1e3, from_pad="5 (DRAIN)", to_pad="3 (tap)"),
            dict(name="S", turns=Ns, layers=lay_s, wire_mm=ws * 1e3, strands=ws_n, od_mm=ws_od * 1e3, from_pad="6 (SEC)", to_pad="10 (BUS-)"),
            dict(name="P2", turns=P2, layers=lay_p2, wire_mm=wp * 1e3, strands=1, od_mm=wp_od * 1e3, from_pad="3 (tap)", to_pad="1 (BUS_F)"),
        ],
        stack=[dict(layer=k, height_mm=v * 1e3, mlt_mm=mlts.get(k, 0) * 1e3) for k, v in stack],
        build_mm=H * 1e3, window_mm=H_avail * 1e3, Llk_1d=Llk, Llk_est=Llk_est, ops=ops, P_total_worst=P_tot, dT=dT,
        D2_PIV=piv, Vds_pk=vds, assumptions=dict(alpha=ALPHA, beta=BETA, tape_mm=TAPE * 1e3, bulge=BULGE, T_inside=T_AMB_INSIDE),
        checks=checks)


def spec_md(d):
    c, fm = d["core"], d["former"]
    L = []
    w = L.append
    w("# T1 winding specification: auxiliary flyback transformer\n")
    w(f"Generated by `magnetics/flyback/t1.py` from the workbench study. **Draft for review**: build two samples, measure, then release.\n")
    w("## Parts\n")
    w("| Item | Part | Note |\n|---|---|---|")
    w(f"| Core, gapped half | TDK {c['order_core_gapped']} | {c['name']}, {c['material']}, centre-leg gap {c['gap_mm']:.2f} mm, AL ≈ {c['AL_nH']:.0f} nH as a set with the ungapped half |")
    w(f"| Core, ungapped half | TDK {c['order_core_ungapped']} | same material as the gapped half; {c['note_material']} |")
    w(f"| Coil former | TDK {fm['code']} | horizontal, 10 pins, 1 section, PBT GF, UL 94 V-0, class {fm['temp_class']} |")
    w(f"| Clips | {d['yoke']} | |")
    w("| Wire | Enamelled copper, grade 2, class 155 or better (IEC 60317) | sizes below |")
    w("| Tape | Polyester, 0.025 mm film, 155 °C | width to fit the former (≈ 13.5 mm) |\n")
    w("## Electrical\n")
    w("All pin numbers on this sheet are the **coil former's own** (moulded on the former); the board's pad numbers are in the pin table.\n")
    w(f"- Primary inductance, pins 1–5 (pin 3 open): **{d['Lp'] * 1e3:.2f} mH ± 5 %** at 10 kHz, 0.1 V. Adjust the gap, not the turns.")
    w(f"- Turns: primary **{d['Np']}** (P1 {d['windings'][0]['turns']} + P2 {d['windings'][2]['turns']}), secondary **{d['Ns']}**; ratio {d['n']:.3f}.")
    w(f"- Leakage, pins 1–5 with 6–10 shorted: aim **≤ {d['Llk_est'] * 1e6:.0f} µH** (1-D estimate {d['Llk_1d'] * 1e6:.0f} µH); report the value measured.")
    w(f"- Peak primary current {d['Ipk']:.3f} A, worst current limit {d['I_limit_worst']:.3f} A: B = {d['B_pk'] * 1e3:.0f} mT and {d['B_at_limit'] * 1e3:.0f} mT.")
    w(f"- Highest voltages: drain end (pin 5) {d['Vds_pk']:.0f} V peak to BUS−; primary to secondary up to {d['Vds_pk']:.0f} V (non-isolated design: functional insulation, not safety isolation).\n")
    w("## Pins (TDK numbering on the former, view from the component side)\n")
    w("| Former pin | Board pad | Net | Winding end |\n|---|---|---|---|")
    w("| 1 | 1 | BUS_F | P2 finish |\n| 3 | 2 | T1 tap (no PCB connection) | P1 finish, P2 start |\n| 5 | 3 | DRAIN | P1 start |")
    w("| 6 | 4 | SEC (to D2 anode) | S start |\n| 10 | 5 | BUS− | S finish |\n| 2, 4, 7, 8, 9 | — | not used: cut flush, the board has plain holes | |\n")
    w("**All windings are wound in the same direction.** Starts (pins 5, 3 and 6) are in phase: DRAIN, the tap and SEC rise together "
      "when the switch turns off. In the schematic this puts the dots at BUS_F and BUS−.\n")
    w("## Build, from the former outwards\n")
    w("| Step | Winding | Turns | Wire | Layers | From → to | Then |\n|---|---|---|---|---|---|---|")
    for i, wd in enumerate(d["windings"]):
        tape = "2 layers tape" if i < 2 else "2 layers tape (outer wrap)"
        w(f"| {i + 1} | {wd['name']} | {wd['turns']} | {wd['strands']} × {wd['wire_mm']:.2f} mm | {wd['layers']} | pin {wd['from_pad']} → pin {wd['to_pad']} | {tape}"
          + (", 1 layer tape between its layers" if wd["layers"] > 1 else "") + " |")
    w(f"\nKeep {EDGE * 1e3:.2f} mm clear at each flange. Spread each layer across the full width. P1 sits next to the centre-leg gap "
      f"({c['gap_mm']:.2f} mm): wind it tight to the former, nothing in the gap's plane above the tube. Bring the P1 finish and P2 start to pin 3 "
      f"along the flange, sleeved where it crosses the secondary. Expected build {d['build_mm']:.2f} mm of {d['window_mm']:.2f} mm.\n")
    w("Assemble the core halves with the gapped half on either side; clip with two yokes; varnish-dip or glue the core halves (no air gap at the outer legs).\n")
    w("## Tests on each sample\n")
    w("1. Lp pins 1–5, 10 kHz: within ±5 %.\n2. Leakage pins 1–5 with 6–10 shorted, 100 kHz: record.\n3. Turns ratio (or voltage ratio at 10 kHz, 1 V into 1–5, read 6–10): "
      f"{d['n']:.2f} ± 2 %.\n4. Polarity: pulse into pin 1 (+) / 5 (−); pin 6 must go **negative** against pin 10.\n5. DC resistance: pins 1–5 and 6–10 (expected below).\n"
      "6. Hi-pot primary to secondary 1.5 kV DC, 1 s (functional insulation check, not a safety rating).\n")
    w("## Expected losses (worst input) and resistances\n")
    o = max(d["ops"], key=lambda x: x["P_p"] + x["P_s"] + x["P_core"])
    w(f"At {o['Vin']:.0f} V: primary copper {o['P_p'] * 1e3:.0f} mW (Rac/Rdc {o['Fr_p']:.2f}), secondary {o['P_s'] * 1e3:.0f} mW (Rac/Rdc {o['Fr_s']:.2f}), "
      f"core {o['P_core'] * 1e3:.0f} mW; total {d['P_total_worst'] * 1e3:.0f} mW, rise about {d['dT']:.0f} K. "
      f"Rdc at {T_AMB_INSIDE + DT_MAX:.0f} °C: primary {o['Rdc_p']:.2f} Ω, secondary {o['Rdc_s'] * 1e3:.0f} mΩ.")
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--study", default=str(ROOT / "hardware/kicad/aux-flyback/study-aux.json"))
    a = ap.parse_args()
    d = design(json.loads(Path(a.study).read_text()))
    (HERE / "t1.json").write_text(json.dumps(d, indent=1))
    (HERE / "T1-winding-spec.md").write_text(spec_md(d))
    c = d["core"]
    print(f"T1: {c['name']} {c['material']}, gap {c['gap_mm']:.2f} mm (AL {c['AL_nH']:.0f} nH), Np {d['Np']} = "
          f"{d['windings'][0]['turns']} + {d['windings'][2]['turns']}, Ns {d['Ns']}, n {d['n']:.3f}")
    for ck in d["checks"]:
        print(f"  [{'ok' if ck['ok'] else 'FAIL'}] {ck['what']}: {ck['detail']}")
    for o in d["ops"]:
        print(f"  {o['Vin']:4.0f} V: D {o['D']:.3f} D2 {o['D2']:.3f}  Ip {o['Ip_rms'] * 1e3:.0f} mA  Is {o['Is_rms']:.2f} A  "
              f"Pcu {o['P_p'] * 1e3:.0f}+{o['P_s'] * 1e3:.0f} mW (Fr {o['Fr_p']:.2f}/{o['Fr_s']:.2f})  core {o['P_core'] * 1e3:.0f} mW "
              f"({o['pv_kW_m3']:.0f} kW/m³, ΔB {o['dB'] * 1e3:.0f} mT)")
    bad = [c for c in d["checks"] if not c["ok"]]
    raise SystemExit(1 if bad else 0)


if __name__ == "__main__":
    main()
