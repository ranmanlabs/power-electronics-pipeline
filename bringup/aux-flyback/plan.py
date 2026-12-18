"""Bring-up of the auxiliary flyback board: the test plan generated from the design, and the check of measured results.

  python3 bringup/aux-flyback/plan.py doc                      # writes BRINGUP.md, expected.json, results-template.csv
  python3 bringup/aux-flyback/plan.py check <results.csv>      # writes <results>.report.md and <results>.feedback.json

Every expected value and pass window is computed from the design files, so a design change moves the plan with it:
  hardware/kicad/aux-flyback/study-aux.json  the workbench result (Lp, ratio, peak current, losses, efficiency)
  hardware/kicad/aux-flyback/design.json     component values
  magnetics/flyback/t1.json                  the transformer design
Controller limits are TI UCC28C44, SLUS458I (June 2024), electrical characteristics table.

A result is one row per test id: id,value,unit,conditions,by,date (see results-template.csv). Values are plain numbers in
the test's unit, or "ok"/"fail" for yes/no tests. The check gives each test pass / warn / fail / recorded / missing,
and for results that move the design it works out the change: new gap, new RT, new divider, the clamp for the leakage
measured, the efficiency to put back into the workbench. Those go to the feedback file for the engineer to apply.
Standard library only.
"""
import csv
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BOARD = ROOT / "hardware" / "kicad" / "aux-flyback"

# TI UCC28C44, SLUS458I table 6.5 (TJ -40..125 °C unless noted)
UCC = dict(vref=(4.9, 5.0, 5.1), vref_total=(4.82, 5.18), fb=(2.45, 2.5, 2.55), vcs=(0.9, 1.0, 1.1), td_max=70e-9,
           vdd_on=(13.5, 14.5, 15.5), vdd_off=(8.0, 9.0, 10.0), dmax=(0.47, 0.48, 0.50), i_start=(0.0, 50e-6, 100e-6),
           i_dd_max=3e-3, k_osc=1.72, osc_init=(50.5 / 53, 55 / 53))  # k: f_osc ≈ k/(RT·CT), fits 10 kΩ, 3.3 nF -> 53 kHz typ
# TDK E 20/10/6 N87: AL [nH] = K1 · s[mm]^K2 for the gapped set (datasheet calculation factors, 0.05 < s < 1.5 mm)
K1, K2 = 61.6, -0.737
E24 = [1.0, 1.1, 1.2, 1.3, 1.5, 1.6, 1.8, 2.0, 2.2, 2.4, 2.7, 3.0, 3.3, 3.6, 3.9, 4.3, 4.7, 5.1, 5.6, 6.2, 6.8, 7.5, 8.2, 9.1]


def e96():
    return [round(10 ** (i / 96), 2) for i in range(96)]


def nearest(x, series):
    d = 10 ** math.floor(math.log10(x))
    c = [m * d for m in series] + [10 * d]
    return min(c, key=lambda v: abs(math.log(v / x)))


def parse_value(s):
    """KiCad-style values: 220k, 1.8, 4.7µF, 1nF, 100nF."""
    s = s.replace("Ω", "").replace("F", "").strip()
    mult = {"p": 1e-12, "n": 1e-9, "µ": 1e-6, "u": 1e-6, "m": 1e-3, "k": 1e3, "M": 1e6}
    if s and s[-1] in mult:
        return float(s[:-1]) * mult[s[-1]]
    return float(s)


def si(v, unit, digits=3):
    if v == 0:
        return f"0 {unit}"
    for p, s in ((1e6, "M"), (1e3, "k"), (1, ""), (1e-3, "m"), (1e-6, "µ"), (1e-9, "n")):
        if abs(v) >= p * 0.9995:
            return f"{v / p:.{digits}g} {s}{unit}"
    return f"{v:.3g} {unit}"


def load_design():
    study = json.loads((BOARD / "study-aux.json").read_text())
    design = json.loads((BOARD / "design.json").read_text())
    t1 = json.loads((ROOT / "magnetics" / "flyback" / "t1.json").read_text())
    val = {p["ref"]: p["value"] for p in design["parts"]}
    return study, design, t1, val


def clamp_voltage(llk, ipk, f, vr, r):
    """RCD clamp: the leakage energy, delivered while the clamp exceeds Vr, burns in R: Vcl² / R = ½·Llk·Ipk²·f·Vcl/(Vcl − Vr)."""
    a = r * 0.5 * llk * ipk ** 2 * f
    return (vr + math.sqrt(vr * vr + 4 * a)) / 2


def leakage_from_clamp(vcl, ipk, f, vr, r):
    return 2 * vcl * (vcl - vr) / (r * ipk ** 2 * f)


class Model:
    """Everything the plan needs, computed once from the design files."""

    def __init__(self):
        self.study, self.design, self.t1, val = load_design()
        p, o = self.study["p"], self.study["outputs"]
        self.f = p["fsw"] * 1e3
        self.Lp, self.Np, self.Ns, self.n = self.t1["Lp"], self.t1["Np"], self.t1["Ns"], self.t1["n"]
        self.Vo, self.Vf = p["Vo"], p["Vf"]
        self.Vr = self.n * (self.Vo + self.Vf)
        self.Iout = o["Iout"]
        self.eta_design = p["eta"]
        self.R5, self.C5 = parse_value(val["R5"]), parse_value(val["C5"])
        self.R6, self.R7 = parse_value(val["R6"]), parse_value(val["R7"])
        self.R10, self.R11 = parse_value(val["R10"]), parse_value(val["R11"])
        self.R13 = parse_value(val["R13"]) + parse_value(val["R14"])
        self.R15 = parse_value(val["R15"])
        self.Rst = sum(parse_value(val[r]) for r in ("R1", "R2", "R3"))
        self.C1, self.C3 = parse_value(val["C1"]), parse_value(val["C3"])
        self.RF1 = parse_value(val["RF1"].split()[0])
        self.Ae, self.Bs = self.t1["core"]["Ae"], self.t1["core"]["Bs_100"]
        self.Llk_est = self.t1["Llk_est"]
        self.Llk_design = p["llkPct"] / 100 * self.Lp
        self.Vcl_design = o["Vcl"]
        # the switch actually fitted (hardware/kicad/aux-flyback/chosen-parts.json), else the study's assumption
        chosen = BOARD / "chosen-parts.json"
        q1 = json.loads(chosen.read_text())["parts"].get("aux.q1") if chosen.exists() else None
        self.Vds_rating = q1["values"]["vds_V"] if q1 else p["VdsRating"]
        self.Q1_part = f"{q1['manufacturer']} {q1['mpn']}" if q1 else "the study's switch"
        self.derate = p["derate"] / 100
        self.ripple = p["ripple_mV"] / 1e3
        # full load: the study's output current, of which R15 takes its share
        self.I_r15 = self.Vo / self.R15
        self.I_eload = self.Iout - self.I_r15
        # expected efficiency from the loss model: switch, diode, clamp (workbench) plus the transformer (t1.py)
        worst = max(o["loss"], key=lambda x: x["total"])
        self.P_out = self.Vo * self.Iout
        self.loss_model = worst["total"] + self.t1["P_total_worst"]
        self.eta_model = self.P_out / (self.P_out + self.loss_model)
        self.Ipk_full = math.sqrt(2 * self.P_out / self.eta_model / (self.Lp * self.f))

    # --- helpers used by tests and feedback
    def f_osc(self, k=UCC["k_osc"], r=None, c=None):
        return k / ((r or self.R5) * (c or self.C5))

    def vout(self, vfb, r6=None, r7=None):
        return vfb * (1 + (r6 or self.R6) / (r7 or self.R7))

    def t_start(self, vbus, vdd_on, i_start, c3):
        i = (vbus - vdd_on) / self.Rst
        return c3 * vdd_on / (i - i_start) if i > i_start else float("inf")

    def i_limit(self, vcs, vbus):
        return vcs / self.R11 + vbus / self.Lp * UCC["td_max"]

    def iout_max(self, ilim, eta):
        return 0.5 * self.Lp * ilim ** 2 * self.f * eta / self.Vo

    def b_at(self, lp, i):
        return lp * i / (self.Np * self.Ae)


def tmm(x):
    """Datasheet (min, typ, max) as the plan's (expected, min, max)."""
    return x[1], x[0], x[2]


def build_tests(m):
    """The plan: one dict per test. kind: value (min/max fail limits, optional warn_min/warn_max), check (ok/fail), record."""
    T = []

    def add(stage, id_, title, how, unit="", nominal=None, lo=None, hi=None, kind="value", basis="", warn_lo=None, warn_hi=None, cond=""):
        T.append(dict(stage=stage, id=id_, title=title, how=how, unit=unit, nominal=nominal, min=lo, max=hi, kind=kind,
                      basis=basis, warn_min=warn_lo, warn_max=warn_hi, conditions=cond))

    t1 = m.t1
    # ---------------- stage 0: transformer on the bench, board unpowered
    s = "0 Unpowered"
    add(s, "t1.Lp", "T1 primary inductance", "LCR meter, former pins 1–5 (pin 3 open), 10 kHz, 0.1 V; T1 not fitted", "mH",
        t1["Lp"] * 1e3, t1["Lp"] * 0.95e3, t1["Lp"] * 1.05e3, basis="winding sheet: ±5 %")
    add(s, "t1.Llk", "T1 leakage inductance", "LCR meter, pins 1–5 with 6–10 shorted, 100 kHz", "µH",
        t1["Llk_est"] * 1e6, None, m.Llk_design * 1e6, warn_hi=t1["Llk_est"] * 1e6,
        basis=f"warn above the {t1['Llk_est'] * 1e6:.0f} µH estimate; fail above the {m.Llk_design * 1e6:.0f} µH the clamp was sized for")
    add(s, "t1.ratio", "T1 turns ratio", "1 V, 10 kHz into pins 1–5, read pins 6–10 (or the LCR meter's ratio mode)", "",
        t1["n"], t1["n"] * 0.98, t1["n"] * 1.02, basis=f"{t1['Np']}:{t1['Ns']}, ±2 %")
    add(s, "t1.polarity", "T1 polarity", "pulse + into pin 1, − into pin 5: pin 6 must go negative against pin 10", kind="check",
        basis="DRAIN and SEC in phase (dots at BUS_F and BUS−)")
    rp25 = t1["ops"][0]["Rdc_p"] / (1 + 0.00393 * 80)
    add(s, "t1.Rp", "T1 primary resistance at 20 °C", "4-wire ohmmeter, pins 1–5", "Ω", rp25, rp25 * 0.85, rp25 * 1.15,
        basis="t1.py Rdc at 100 °C scaled to 20 °C, ±15 %")
    add(s, "board.visual", "Board visual check", "polarity of C1, C3, C11, C12, D1–D4; Q1 orientation; T1 pin 1 to the board's dot; no solder bridges between HV pads",
        kind="check")
    add(s, "r.RF1", "Fusible resistor RF1", "ohmmeter J1 pin 1 (BUS+) to C1 + (BUS_F)", "Ω", m.RF1, m.RF1 * 0.9, m.RF1 * 1.1)
    add(s, "r.primary", "T1 primary in circuit", "ohmmeter BUS_F (C2) to DRAIN (Q1 centre pin)", "Ω", rp25, rp25 * 0.8, rp25 * 1.2,
        basis="shows T1 is fitted the right way round: a wrong orientation reads open or the secondary's few mΩ")
    add(s, "r.clamp", "Clamp resistors R13 + R14", "ohmmeter across C10 (wait for the reading to settle)", "kΩ", m.R13 / 1e3, m.R13 * 0.95e-3, m.R13 * 1.05e-3)
    add(s, "r.gate", "Gate pull-down", "ohmmeter TP2 (GATE) to TP5 (BUS−)", "kΩ", (m.R10 + m.R11) / 1e3, (m.R10 + m.R11) * 0.95e-3, (m.R10 + m.R11) * 1.05e-3)
    r_out = 1 / (1 / m.R15 + 1 / (m.R6 + m.R7))
    add(s, "r.out", "Output load and divider", "ohmmeter J2 + to J2 − (settles as C11, C12 charge)", "kΩ", r_out / 1e3, r_out * 0.95e-3, r_out * 1.05e-3,
        basis="R15 in parallel with R6 + R7")
    add(s, "r.bus", "No short across the bus", "ohmmeter J1 + to J1 − (settles as C1 charges)", "kΩ", None, 100, None,
        basis="only the start-up chain and the controller load the bus")

    # ---------------- stage 1: controller alone, from a bench supply on VDD, bus not connected
    s = "1 Controller on a bench supply"
    add(s, "ctl.vdd_on", "Start threshold", "raise the bench supply on TP1 (VDD) slowly from 0 V; note where VREF appears", "V", *tmm(UCC["vdd_on"]),
        basis="SLUS458I: 13.5 / 14.5 / 15.5 V")
    add(s, "ctl.vref", "VREF", "DMM, U1 pin 8 (C6) to TP5, VDD 15 V", "V", *tmm(UCC["vref"]), basis="SLUS458I at 25 °C: 4.9 / 5.0 / 5.1 V")
    fo = m.f_osc()
    lo, hi = fo * UCC["osc_init"][0] * 0.95, fo * UCC["osc_init"][1] * 1.05
    add(s, "ctl.f_osc", "Oscillator frequency", "scope at U1 pin 4 (RT/CT), sawtooth", "kHz", fo / 1e3, lo / 1e3, hi / 1e3,
        basis=f"1.72 / (R5·C5) with R5 {si(m.R5, 'Ω')}, C5 {si(m.C5, 'F')}; datasheet initial accuracy −4.7/+3.8 % and C5 ±5 %")
    add(s, "ctl.f_sw", "Gate frequency", "scope at TP2 (GATE)", "kHz", fo / 2e3, lo / 2e3, hi / 2e3, basis="half the oscillator (UCC28C44)")
    add(s, "ctl.dmax", "Maximum duty", "scope at TP2: no output, so FB is low and the controller runs at maximum duty", "%",
        UCC["dmax"][1] * 100, 46, 50, basis="SLUS458I: 47 % min, 48 % typ")
    add(s, "ctl.vgate", "Gate high level", "scope at TP2, VDD 15 V", "V", 15, 13.5, 15.2, basis="OUT pulls to VDD through its pull-up (10 Ω typ)")
    add(s, "ctl.idd", "Supply current while switching", "bench supply current, VDD 15 V", "mA", None, None, 6,
        basis="3 mA controller (max) plus Q1's gate charge × 65 kHz; design.py allows 6 mA")
    add(s, "ctl.cs_trip", "Current-limit threshold", "second supply into TP3 (CS) through 1 kΩ, raise slowly: the gate stops", "V", *tmm(UCC["vcs"]),
        basis="SLUS458I: 0.9 / 1.0 / 1.1 V")
    add(s, "ctl.vdd_off", "Stop threshold", "lower the bench supply: switching stops", "V", *tmm(UCC["vdd_off"]), basis="SLUS458I: 8 / 9 / 10 V")

    # ---------------- stage 2: low bus from an isolated, current-limited DC supply
    vlow = 150.0
    s = f"2 Low bus, {vlow:.0f} V"
    d_full = m.Lp * m.Ipk_full * m.f / vlow
    ts = m.t_start(vlow, UCC["vdd_on"][1], UCC["i_start"][1], m.C3)
    ts_lo = m.t_start(vlow, UCC["vdd_on"][0], UCC["i_start"][0], m.C3 * 0.8)
    ts_hi = m.t_start(vlow, UCC["vdd_on"][2], UCC["i_start"][2], m.C3 * 1.2)
    add(s, "lv.t_start", f"Start-up time at {vlow:.0f} V", "scope on TP1 (VDD) and J2: time from applying the bus to the first gate pulse", "s",
        ts, ts_lo * 0.8, ts_hi * 1.2, basis=f"C3·VDDon / (start-up chain current − start-up current); C3 ±20 %", cond=f"bus {vlow:.0f} V, no load")
    vo = m.vout(UCC["fb"][1])
    vo_lo = m.vout(UCC["fb"][0], m.R6 * 0.99, m.R7 * 1.01)
    vo_hi = m.vout(UCC["fb"][2], m.R6 * 1.01, m.R7 * 0.99)
    add(s, "lv.vout_nl", "Output, no load", "DMM at J2", "V", vo, vo_lo, vo_hi, basis="2.5 V · (1 + R6/R7); FB 2.45–2.55 V, R6, R7 1 %", cond=f"bus {vlow:.0f} V, no load")
    add(s, "lv.vout_fl", "Output, full load", f"DMM at J2, electronic load {m.I_eload:.2f} A", "V", vo, vo_lo, vo_hi,
        cond=f"bus {vlow:.0f} V, {m.I_eload:.2f} A", basis=f"full load {m.Iout:.2f} A including R15's {m.I_r15 * 1e3:.0f} mA; D = {d_full:.2f} here")
    add(s, "lv.cs_pk", "Peak current-sense voltage, full load", "scope at TP3 (CS), peak of the ramp", "V", m.Ipk_full * m.R11,
        m.Ipk_full * m.R11 * 0.85, m.Ipk_full * m.R11 * 1.15, cond=f"bus {vlow:.0f} V, {m.I_eload:.2f} A",
        basis=f"R11 · √(2·Pin/(Lp·f)) at the modelled efficiency {m.eta_model:.0%}; ±15 %")
    vcl = clamp_voltage(m.Llk_est, m.Ipk_full, m.f, m.Vr, m.R13)
    vcl_hi = clamp_voltage(m.Llk_design, m.Ipk_full, m.f, m.Vr, m.R13)
    add(s, "lv.vclamp", "Clamp voltage, full load", "DMM (DC, HV-rated) across C10", "V", vcl, m.Vr, vcl_hi * 1.05, warn_hi=vcl * 1.15,
        cond=f"bus {vlow:.0f} V, {m.I_eload:.2f} A",
        basis=f"RCD clamp with {m.Llk_est * 1e6:.0f} µH leakage, R13+R14 {si(m.R13, 'Ω')}, Vr {m.Vr:.0f} V; fail above the {m.Llk_design * 1e6:.0f} µH design case")
    add(s, "lv.ripple", "Output ripple, full load", "scope at J2, 20 MHz bandwidth, short ground spring", "mV", None, None, m.ripple * 1e3,
        cond=f"bus {vlow:.0f} V, {m.I_eload:.2f} A", basis="workbench ripple target")
    add(s, "lv.eff", "Efficiency, full load", "DC input power (supply V·I) and output power (J2 V·I)", "%", m.eta_model * 100, m.eta_design * 100, None,
        warn_lo=(m.eta_model - 0.05) * 100, cond=f"bus {vlow:.0f} V, {m.I_eload:.2f} A",
        basis=f"model {m.eta_model:.0%} (switch, diode, clamp, T1 losses); fail below the {m.eta_design:.0%} the transformer was sized with")
    ilim_lo, ilim_hi = m.i_limit(UCC["vcs"][0], vlow), m.i_limit(UCC["vcs"][2], vlow)
    io_lo, io_hi = m.iout_max(ilim_lo, m.eta_design), m.iout_max(ilim_hi, m.eta_model)
    add(s, "lv.iout_max", "Overload point", "raise the electronic load until the output falls 5 %", "A", m.iout_max(m.i_limit(UCC["vcs"][1], vlow), m.eta_model),
        m.Iout * 1.1, io_hi * 1.15, cond=f"bus {vlow:.0f} V",
        basis=f"½·Lp·Ilim²·f·η / Vo, Ilim from the 0.9–1.1 V threshold: {io_lo:.2f}–{io_hi:.2f} A; fail below 1.1 × full load")
    add(s, "lv.short", "Output short circuit, 10 s", "short J2 through a 0.1 Ω shunt; remove; the output must recover", kind="check", cond=f"bus {vlow:.0f} V")

    # ---------------- stage 3: full bus
    s = "3 Full bus"
    vpre = m.study["p"].get("Vin_prePFC", 180 * math.sqrt(2) * 0.95)
    ts = m.t_start(vpre, UCC["vdd_on"][1], UCC["i_start"][1], m.C3)
    ts_hi = m.t_start(vpre, UCC["vdd_on"][2], UCC["i_start"][2], m.C3 * 1.2)
    add(s, "hv.t_start", f"Start-up time at {vpre:.0f} V (bus before the PFC runs)", "as lv.t_start", "s", ts, None, ts_hi * 1.2,
        cond=f"bus {vpre:.0f} V, no load", basis="the board must start before the PFC; slower than this risks the PFC starting without it")
    vds_nom = 450 + vcl
    add(s, "hv.vds_pk", "Switch peak voltage, 450 V, full load", "HV differential probe Q1 drain to source (TP5), peak including ringing", "V",
        vds_nom, None, m.Vds_rating * m.derate, warn_hi=450 + m.Vcl_design, cond=f"bus 450 V, {m.I_eload:.2f} A",
        basis=f"450 V + clamp; warn above the {450 + m.Vcl_design:.0f} V design; fail above {m.derate:.0%} of the {m.Vds_rating:.0f} V rating of {m.Q1_part}")
    for vb in (300, 400, 450):
        add(s, f"hv.vout_{vb}", f"Output at {vb} V, full load", "DMM at J2", "V", vo, vo_lo, vo_hi, cond=f"bus {vb} V, {m.I_eload:.2f} A")
    add(s, "hv.eff_400", "Efficiency at 400 V, full load", "input and output power", "%", m.eta_model * 100, m.eta_design * 100, None,
        warn_lo=(m.eta_model - 0.05) * 100, cond=f"bus 400 V, {m.I_eload:.2f} A")
    add(s, "hv.ripple_450", "Output ripple at 450 V, full load", "as lv.ripple", "mV", None, None, m.ripple * 1e3, cond=f"bus 450 V, {m.I_eload:.2f} A")
    add(s, "hv.vclamp_450", "Clamp voltage at 450 V, full load", "DMM across C10", "V", vcl, m.Vr, vcl_hi * 1.05, warn_hi=vcl * 1.15,
        cond=f"bus 450 V, {m.I_eload:.2f} A", basis="the clamp does not depend on the bus in DCM: same as lv.vclamp")
    add(s, "hv.short", "Output short at 450 V, 10 s", "as lv.short", kind="check", cond="bus 450 V")
    add(s, "hv.step", "Load step 10 % → 100 %", "scope at J2 (AC), electronic load stepping", "V", None, None, 0.05 * m.Vo,
        cond="bus 400 V", basis="deviation within 5 % of the output; record the recovery time")

    # ---------------- stage 4: heat
    s = "4 Heat, 1 hour at 450 V full load"
    add(s, "th.t1_rise", "T1 temperature rise", "thermocouple on the winding surface (under the tape), rise above ambient", "K",
        m.t1["dT"], None, 40, warn_hi=25, cond=f"bus 450 V, {m.I_eload:.2f} A, 1 h, still air",
        basis=f"t1.py: {m.t1['P_total_worst'] * 1e3:.0f} mW → about {m.t1['dT']:.0f} K; limit 40 K")
    for ref, what in (("Q1", "switch case"), ("D2", "output diode"), ("R13", "clamp resistor"), ("RF1", "fusible resistor"), ("C11", "output capacitor")):
        add(s, f"th.{ref}", f"{ref} {what} temperature", "thermocouple or IR camera (emissivity set), absolute", "°C", kind="record",
            cond=f"bus 450 V, {m.I_eload:.2f} A, 1 h, ambient recorded", basis="no model yet: recorded, and judged against the part's rating")
    return T


# ---------------------------------------------------------------- feedback: measured values -> design changes
def feedback(m, got):
    """got: {id: float or 'ok'/'fail'}. Returns (notes, updates): readable suggestions and machine-readable changes."""
    notes, upd = [], {}

    def g(k):
        v = got.get(k)
        return v if isinstance(v, float) else None

    lp = g("t1.Lp")
    if lp is not None:
        lp *= 1e-3
        al_now, al_need = lp / m.Np ** 2 * 1e9, m.Lp / m.Np ** 2 * 1e9
        s_now, s_need = (al_now / K1) ** (1 / K2), (al_need / K1) ** (1 / K2)
        b = m.b_at(lp, m.i_limit(UCC["vcs"][2], 450))
        if abs(lp - m.Lp) / m.Lp > 0.05:
            notes.append(f"T1 Lp {lp * 1e3:.2f} mH: AL {al_now:.0f} nH means a gap of about {s_now:.2f} mm (TDK K1/K2); "
                         f"{al_need:.0f} nH needs {s_need:.2f} mm. Change the gap, not the turns.")
            upd["t1.gap_mm"] = round(s_need, 3)
        if b > 0.8 * m.Bs:
            notes.append(f"With Lp {lp * 1e3:.2f} mH the flux at the worst current limit is {b * 1e3:.0f} mT, above 80 % of {m.Bs * 1e3:.0f} mT: "
                         f"lower Lp toward {m.Lp * 1e3:.2f} mH or raise R11.")

    llk = g("t1.Llk")
    vcl_meas = g("lv.vclamp") or g("hv.vclamp_450")
    ipk = (g("lv.cs_pk") or m.Ipk_full * m.R11) / m.R11
    if vcl_meas is not None and vcl_meas > m.Vr:
        llk_c = leakage_from_clamp(vcl_meas, ipk, m.f, m.Vr, m.R13)
        notes.append(f"Clamp at {vcl_meas:.0f} V with {ipk:.3f} A peak means {llk_c * 1e6:.0f} µH effective leakage in circuit"
                     + (f" (bench: {llk:.0f} µH)." if llk else "."))  # bench value is still in µH here
        llk = llk_c
    elif llk is not None:
        llk *= 1e-6
    if llk is not None:
        upd["study.p.llkPct"] = round(llk / m.Lp * 100, 2)
        vcl_new = clamp_voltage(llk, m.Ipk_full, m.f, m.Vr, m.R13)
        if vcl_new > m.Vcl_design * 1.02:
            p_cl = 0.5 * llk * m.Ipk_full ** 2 * m.f * m.Vcl_design / (m.Vcl_design - m.Vr)
            r_new = m.Vcl_design ** 2 / p_cl
            each = nearest(r_new / 2, E24)
            notes.append(f"Leakage {llk * 1e6:.0f} µH lifts the clamp to {vcl_new:.0f} V: for {m.Vcl_design:.0f} V use R13, R14 {si(each, 'Ω')} each "
                         f"({p_cl:.2f} W in total, {p_cl / 2:.2f} W each).")
            upd["design.R13"] = upd["design.R14"] = si(each, "Ω").replace(" ", "")

    fo = g("ctl.f_osc")
    if fo is not None:
        fo *= 1e3
        k = fo * m.R5 * m.C5
        target = m.f * 2
        if abs(fo - target) / target > 0.03:
            r_new = nearest(k / (target * m.C5), e96())
            notes.append(f"Oscillator {fo / 1e3:.1f} kHz: this board's constant is {k:.3f} (design 1.72). For {target / 1e3:.0f} kHz use R5 {si(r_new, 'Ω')} (E96).")
            upd["design.R5"] = si(r_new, "Ω").replace(" ", "")
        upd["design.k_osc"] = round(k, 3)

    vo = g("lv.vout_nl")
    if vo is not None and abs(vo - m.Vo) / m.Vo > 0.01:
        vfb = vo / (1 + m.R6 / m.R7)
        r6 = nearest(m.R7 * (m.Vo / vfb - 1), e96())
        notes.append(f"Output {vo:.2f} V means FB regulates at {vfb:.3f} V: for {m.Vo:.1f} V use R6 {si(r6, 'Ω')} (E96).")
        upd["design.R6"] = si(r6, "Ω").replace(" ", "")

    vcs = g("ctl.cs_trip")
    if vcs is not None:
        ilim = m.i_limit(vcs, 450)
        b = m.b_at((g("t1.Lp") or m.Lp * 1e3) * 1e-3, ilim)  # with the measured Lp when there is one
        notes.append(f"Current limit on this controller {vcs:.3f} V → {ilim:.3f} A at 450 V: {b * 1e3:.0f} mT in T1"
                     + (" — above the 80 % margin: raise R11." if b > 0.8 * m.Bs else "."))

    for k in ("lv.eff", "hv.eff_400"):
        e = g(k)
        if e is not None:
            e /= 100
            upd["study.p.eta"] = round(e, 3)
            if e < m.eta_design:
                notes.append(f"Efficiency {e:.0%} ({k}) is below the {m.eta_design:.0%} the design assumed: put it into the workbench (eta) and rerun "
                             "the flyback, t1.py and design.py; the peak current and Lp move with it.")
            elif e > m.eta_model + 0.03:
                notes.append(f"Efficiency {e:.0%} ({k}) is better than the {m.eta_model:.0%} modelled: the workbench's eta can rise, which lowers the peak current.")
            break

    dt = g("th.t1_rise")
    if dt is not None:
        bx, by = m.t1["former"]["body"]
        h = m.t1["former"]["height"]
        a_cm2 = (2 * bx * by + 2 * (bx + by) * h - bx * by) * 1e4
        p_inf = a_cm2 * (dt / 450) ** (1 / 0.826)
        notes.append(f"T1 rise {dt:.0f} K means about {p_inf * 1e3:.0f} mW lost in T1 (model {m.t1['P_total_worst'] * 1e3:.0f} mW)"
                     + (": well above the model; check the core-loss exponents in t1.py first (assumed), then the winding's AC resistance." if p_inf > 1.5 * m.t1["P_total_worst"] else "."))
        upd["t1.measured_loss_W"] = round(p_inf, 3)

    vds = g("hv.vds_pk")
    if vds is not None and vds > 450 + m.Vcl_design:
        notes.append(f"Switch peak {vds:.0f} V is above the {450 + m.Vcl_design:.0f} V design: lower the clamp resistors (above), or check ringing "
                     "(probe ground length, D1 recovery) before changing parts.")

    ts = g("lv.t_start")
    if ts is not None:
        i_chain = (150 - UCC["vdd_on"][1]) / m.Rst
        i_eff = m.C3 * UCC["vdd_on"][1] / ts
        notes.append(f"Start-up {ts:.1f} s at 150 V: {i_eff * 1e6:.0f} µA charges C3 of the {i_chain * 1e6:.0f} µA the chain gives, "
                     f"so the controller drew about {(i_chain - i_eff) * 1e6:.0f} µA before starting (datasheet up to 100 µA).")
    return notes, upd


# ---------------------------------------------------------------- results check
def judge(t, v):
    if t["kind"] == "record":
        return "recorded" if v is not None else "missing"
    if v is None:
        return "missing"
    if t["kind"] == "check":
        return "pass" if v == "ok" else "fail"
    if not isinstance(v, float):
        return "fail"
    if (t["min"] is not None and v < t["min"]) or (t["max"] is not None and v > t["max"]):
        return "fail"
    if (t["warn_min"] is not None and v < t["warn_min"]) or (t["warn_max"] is not None and v > t["warn_max"]):
        return "warn"
    return "pass"


def read_results(path):
    got, meta = {}, {}
    with open(path, newline="") as fh:
        for row in csv.DictReader(fh):
            k, raw = (row.get("id") or "").strip(), (row.get("value") or "").strip()
            if not k or not raw:
                continue
            low = raw.lower()
            got[k] = low if low in ("ok", "fail") else float(raw)
            meta[k] = row
    return got, meta


def fmt_num(x):
    return "" if x is None else (f"{x:.4g}" if isinstance(x, float) else str(x))


def check(results_path):
    m = Model()
    tests = build_tests(m)
    got, meta = read_results(results_path)
    unknown = sorted(set(got) - {t["id"] for t in tests})
    rows, counts = [], {}
    for t in tests:
        v = got.get(t["id"])
        verdict = judge(t, v)
        counts[verdict] = counts.get(verdict, 0) + 1
        rows.append((t, v, verdict))
    notes, upd = feedback(m, got)
    rp = Path(results_path)
    L = [f"# Bring-up results: auxiliary flyback, {rp.name}\n",
         "Checked by `bringup/aux-flyback/plan.py check` against the design files. " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())) + ".\n"]
    stage = None
    for t, v, verdict in rows:
        if t["stage"] != stage:
            stage = t["stage"]
            L.append(f"\n## Stage {stage}\n\n| Test | Measured | Expected | Window | Result |\n|---|---|---|---|---|")
        win = " – ".join(fmt_num(x) if x is not None else "" for x in (t["min"], t["max"])) if t["kind"] == "value" else ("ok" if t["kind"] == "check" else "")
        mark = {"pass": "pass", "warn": "**warn**", "fail": "**FAIL**", "missing": "missing", "recorded": "recorded"}[verdict]
        L.append(f"| `{t['id']}` {t['title']} | {fmt_num(v)} {t['unit'] if v is not None and t['kind'] != 'check' else ''} | "
                 f"{fmt_num(t['nominal'])} | {win} {t['unit'] if t['kind'] == 'value' else ''} | {mark} |")
    L.append("\n## What the results say about the design\n")
    L += [f"- {n}" for n in notes] or ["- Nothing to change from the results so far."]
    if upd:
        L.append("\nProposed changes (also in the `.feedback.json` file): " + ", ".join(f"`{k}` → {v}" for k, v in upd.items()) +
                 ". Apply them in the study or design files and rerun `hardware/kicad/aux-flyback/make.sh`; an engineer decides.")
    if unknown:
        L.append("\nIds in the results that the plan does not know (typos?): " + ", ".join(f"`{u}`" for u in unknown))
    out_md = rp.with_suffix(".report.md")
    out_md.write_text("\n".join(L) + "\n")
    out_fb = rp.with_suffix(".feedback.json")
    out_fb.write_text(json.dumps(dict(kind="aux-flyback-bringup-feedback", results=rp.name, counts=counts, notes=notes, updates=upd,
                                      failed=[t["id"] for t, v, vd in rows if vd == "fail"], unknown_ids=unknown), indent=1))
    print(f"{rp.name}: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    for t, v, verdict in rows:
        if verdict in ("fail", "warn"):
            print(f"  {verdict.upper():4s} {t['id']}: {fmt_num(v)} {t['unit']} (window {fmt_num(t['min'])}–{fmt_num(t['max'])})")
    for n in notes:
        print("  -", n)
    print(f"  wrote {out_md.name}, {out_fb.name}")
    return 1 if counts.get("fail") else 0


# ---------------------------------------------------------------- the document
def doc():
    m = Model()
    tests = build_tests(m)
    tau = m.C1 * m.Rst
    L = []
    w = L.append
    w("# Bring-up: auxiliary flyback board (18 V, non-isolated)\n")
    w("Generated by `bringup/aux-flyback/plan.py doc` from the study, the design and the transformer design. **Do not edit by hand**: "
      "change the design and regenerate. Fill in `results-template.csv` (a copy per board) and run "
      "`python3 bringup/aux-flyback/plan.py check <your copy>`: it judges every value and works out what to change.\n")
    w("## Safety — read before stage 2\n")
    w("- **Every node on this board is at mains potential once it is fed from the bus**, the 18 V output and BUS− included. "
      "Stages 2 and 3 run from an **isolated, current-limited DC supply** (or isolation transformer, variac and rectifier). A named engineer runs them.")
    w("- Scope: HV differential probes (≥ 1000 V) on DRAIN and the clamp. Clip a scope ground to BUS− only when the source is isolated and the scope's "
      "other channels are not grounded elsewhere.")
    w(f"- After switching off, C1 ({si(m.C1, 'F')}) discharges through the start-up chain ({si(m.Rst, 'Ω')}): τ = {tau:.1f} s. "
      f"**Wait {5 * tau:.0f} s and measure J1 below 50 V** before touching. The PFC's bulk capacitor upstream is not on this board and needs its own discharge.")
    w("- Q1's drain reaches about 650 V at 450 V bus. Nothing on the board may be touched while it runs; use the electronic load's remote sense, not hands.\n")
    w("## Equipment\n")
    w("| Item | For |\n|---|---|")
    for a, b in (("LCR meter (10 kHz and 100 kHz)", "T1 before fitting"), ("DMM, 4-wire ohmmeter", "stage 0, voltages"),
                 ("Bench supply 0–20 V, current limit", "stage 1 (VDD)"), ("Second supply 0–2 V", "stage 1 current-limit trip"),
                 ("Isolated DC supply 0–450 V, current limit ≥ 0.2 A", "stages 2 and 3"), ("Electronic load, 18 V, 0–1.5 A", "stages 2–4"),
                 ("Scope ≥ 100 MHz, HV differential probe, 20 MHz bandwidth limit", "waveforms, ripple"), ("Thermocouples or IR camera", "stage 4"),
                 ("Power meter or two DMMs per side", "efficiency")):
        w(f"| {a} | {b} |")
    w("\n## Stage gates\n")
    w("Go to the next stage only when every test of this one passes, or the engineer signs a written deviation in the results file's notes. "
      "A **warn** means within the limit but away from the model: note it and look at the feedback.\n")
    stage = None
    for t in tests:
        if t["stage"] != stage:
            stage = t["stage"]
            w(f"\n## Stage {stage}\n")
            intro = {
                "0": "Board unpowered. Measure T1 before it is fitted, then the assembled board.",
                "1": "J1 not connected. Bench supply (limit 50 mA) into TP1 (VDD) and TP5 (BUS−). Nothing here is above 20 V.",
                "2": f"Isolated DC supply into J1, current limit 0.2 A, at 150 V: full load is possible here (duty {m.Lp * m.Ipk_full * m.f / 150:.2f}). "
                     "Start with no load; then the electronic load at J2.",
                "3": "Raise the bus in steps: 242 V (the bus before the PFC runs), 300, 400, 450 V. At each step: start-up, output, then load.",
                "4": "450 V, full load, 1 hour in still air at room temperature; record the ambient.",
            }[stage[0]]
            w(intro + "\n")
            w("| Id | Test | How | Expected | Pass window | Basis |\n|---|---|---|---|---|---|")
        if t["kind"] == "value":
            win = (f"≥ {fmt_num(t['min'])}" if t["max"] is None else f"≤ {fmt_num(t['max'])}" if t["min"] is None
                   else f"{fmt_num(t['min'])} – {fmt_num(t['max'])}") + f" {t['unit']}"
            if t["warn_max"] is not None:
                win += f" (warn > {fmt_num(t['warn_max'])})"
            if t["warn_min"] is not None:
                win += f" (warn < {fmt_num(t['warn_min'])})"
            exp = f"{fmt_num(t['nominal'])} {t['unit']}" if t["nominal"] is not None else "—"
        elif t["kind"] == "check":
            win, exp = "ok", "ok"
        else:
            win, exp = "record", "—"
        how = t["how"] + (f" ({t['conditions']})" if t["conditions"] else "")
        w(f"| `{t['id']}` | {t['title']} | {how} | {exp} | {win} | {t['basis']} |")
    w("\n## After the tests\n")
    w("Run the check. It writes a report and a feedback file. Typical feedback and where it goes:\n")
    w("| Result | What it changes | Where |\n|---|---|---|")
    for a, b, c in (("T1 inductance off", "the gap (TDK's AL–gap relation), never the turns", "`magnetics/flyback/t1.py` / winding sheet"),
                    ("Clamp voltage or bench leakage", "the leakage in the study, and R13/R14 for the 225 V clamp", "study `llkPct`, `design.py`"),
                    ("Oscillator frequency", "the RT/CT constant for this controller and R5", "`design.py`"),
                    ("Output voltage", "R6 (E96)", "`design.py`"),
                    ("Efficiency", "the workbench's eta; peak current and Lp follow", "workbench study, then `make.sh`"),
                    ("T1 temperature", "the loss T1 really has, against t1.py's model", "`t1.py` core-loss exponents")):
        w(f"| {a} | {b} | {c} |")
    w("\nThen rerun `hardware/kicad/aux-flyback/make.sh` (and `python3 bringup/aux-flyback/plan.py doc`): the board, the BOM and this plan follow.")
    (HERE / "BRINGUP.md").write_text("\n".join(L) + "\n")
    (HERE / "expected.json").write_text(json.dumps(dict(kind="aux-flyback-bringup-plan", tests=tests,
                                                        model=dict(eta_model=m.eta_model, Ipk_full=m.Ipk_full, I_eload=m.I_eload)), indent=1))
    with open(HERE / "results-template.csv", "w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["id", "value", "unit", "conditions", "by", "date", "notes"])
        for t in tests:
            wr.writerow([t["id"], "", "ok/fail" if t["kind"] == "check" else t["unit"], t["conditions"], "", "", ""])
    print(f"wrote BRINGUP.md ({len(tests)} tests in {len({t['stage'] for t in tests})} stages), expected.json, results-template.csv; "
          f"model efficiency {m.eta_model:.1%}, full-load peak current {m.Ipk_full:.3f} A")


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "doc":
        doc()
    elif len(sys.argv) >= 3 and sys.argv[1] == "check":
        sys.exit(check(sys.argv[2]))
    else:
        sys.exit(__doc__)
