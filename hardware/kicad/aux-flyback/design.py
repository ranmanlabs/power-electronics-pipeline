"""Auxiliary flyback: component values from the workbench study, with the formula behind each.

Circuit choices (decided 2026-12-18): non-isolated 18 V output referenced to the bus negative; discrete current-mode
controller (TI UCC28C44, datasheet SLUS458I) driving the external high-voltage MOSFET the workbench sized.
Regulation senses the output directly (divider into FB). The controller is started from the bus through resistors,
then runs from the 18 V output through a resistor and a 15 V zener (VDD absolute maximum 20 V, recommended 18 V).

  python3 design.py study-aux.json   ->  design.json (read by gen_sch.py)
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

# UCC28C44 figures from TI SLUS458I (June 2024)
UCC = dict(vdd_on=14.5, vdd_off_max=10.0, i_start_max=100e-6, i_dd_max=3e-3, vfb=2.5, vcs_min=0.9, vcs_typ=1.0, dmax=0.47,
           f_out_over_osc=0.5)
E24 = [1.0, 1.1, 1.2, 1.3, 1.5, 1.6, 1.8, 2.0, 2.2, 2.4, 2.7, 3.0, 3.3, 3.6, 3.9, 4.3, 4.7, 5.1, 5.6, 6.2, 6.8, 7.5, 8.2, 9.1]


def e24(x, mode="near"):
    d = 10 ** math.floor(math.log10(x))
    c = [m * d for m in E24] + [10 * d]
    if mode == "down":
        return max(v for v in c if v <= x * 1.0001)
    if mode == "up":
        return min(v for v in c if v >= x * 0.9999)
    return min(c, key=lambda v: abs(math.log(v / x)))


def fmt(v, u):
    for p, s in ((1e6, "M"), (1e3, "k"), (1, ""), (1e-3, "m"), (1e-6, "µ"), (1e-9, "n"), (1e-12, "p")):
        if abs(v) >= p * 0.999:
            t = f"{v / p:.3g}"
            return t + s + ("" if u == "Ω" else u)  # resistors as KiCad writes them: 220k, 1.8
    return f"{v:g}{u}"


def design(study):
    p, o = study["p"], study["outputs"]
    ops = o["ops"]
    f = p["fsw"] * 1e3
    Ipk = max(x["Ipk"] for x in ops)
    Vbus_max = p["Vin_max"]
    Vbus_pre = 180 * math.sqrt(2) * 0.95  # before the PFC runs: rectified low mains less ripple
    P = []

    def part(ref, sym, value, fp, basis, **kw):
        P.append(dict(ref=ref, symbol=sym, value=value, footprint=fp, basis=basis, **kw))

    # input
    part("J1", "Connector:Screw_Terminal_01x02", "BUS+ / BUS-", "aux-flyback:Wuerth_691404910002B_WR-TBL_4049B_1x02_P7.50mm_Horizontal",
         f"DC link from the PFC bulk capacitor, up to {Vbus_max} V: a 600 V (UL) block; 7.5 mm blocks with screws are listed at 300 V. "
         "Two pins per pole (footprint from gen_fp.py)", rating=f"≥ {Vbus_max} V, 2 way, 7.5 mm", sheet="in")
    part("RF1", "Device:R", "10 fusible", "Resistor_THT:R_Axial_DIN0414_L11.9mm_D4.5mm_P15.24mm_Horizontal",
         f"fusible input resistor: average input current {max(x['Iavg_p'] for x in ops) * 1e3:.0f} mA, opens on a board fault", rating="1 W, flameproof")
    part("C1", "Device:C_Polarized", "4.7µF", "Capacitor_THT:CP_Radial_D10.0mm_P5.00mm", "local bulk after the fusible resistor", rating=f"450 V (bus up to {Vbus_max} V)")
    part("C2", "Device:C", "100nF", "Capacitor_THT:C_Rect_L18.0mm_W5.0mm_P15.00mm_FKS3_FKP3", "high-frequency decoupling of the primary loop, at the transformer", rating="630 V film")
    # start-up
    n_st, r_st = 3, 220e3
    i_st = (Vbus_pre - UCC["vdd_on"]) / (n_st * r_st)
    p_st = Vbus_max ** 2 / (n_st * r_st)
    for i in range(n_st):
        part(f"R{i + 1}", "Device:R", fmt(r_st, "Ω"), "Resistor_SMD:R_1206_3216Metric",
             f"start-up chain of {n_st}: {i_st * 1e3:.2f} mA at {Vbus_pre:.0f} V (pre-PFC bus) against {UCC['i_start_max'] * 1e6:.0f} µA max start-up current; "
             f"{p_st / n_st * 1e3:.0f} mW and {Vbus_max / n_st:.0f} V each at {Vbus_max} V", rating="0.25 W, 200 V")
    c_dd = 22e-6
    t_start = c_dd * UCC["vdd_on"] / (i_st - UCC["i_start_max"])
    part("C3", "Device:C_Polarized", fmt(c_dd, "F"), "Capacitor_SMD:CP_Elec_5x5.4", f"VDD hold-up: reaches {UCC['vdd_on']} V in {t_start:.1f} s; carries the controller "
         f"for {c_dd * (UCC['vdd_on'] - UCC['vdd_off_max']) / 6e-3 * 1e3:.0f} ms at 6 mA while the output rises", rating="25 V")
    part("C4", "Device:C", "100nF", "Capacitor_SMD:C_0805_2012Metric", "VDD decoupling at the pin", rating="50 V X7R")
    part("D3", "Device:D", "1N4148W", "Diode_SMD:D_SOD-123", "feeds VDD from the 18 V output after start-up")
    part("R4", "Device:R", "220", "Resistor_SMD:R_0805_2012Metric", "limits zener current: (18 − 0.7 − 15) V / 220 Ω = 10 mA, controller takes up to 6 mA")
    part("D4", "Device:D_Zener", "15V", "Diode_SMD:D_SOD-123", "holds VDD below the 18 V recommended maximum (20 V absolute)", rating="500 mW")
    # controller
    part("U1", "Regulator_Controller:UC3844_SOIC8", "UCC28C44D", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "current-mode PWM controller, 48% maximum duty, output at half the oscillator; library symbol UC3844_SOIC8 has the same pin numbers (TI SLUS458I table 5-1; pin 4 RT/CT, 7 VDD)", mpn="UCC28C44D")
    f_osc = f / UCC["f_out_over_osc"]
    ct = 1e-9
    rt = e24(1.72 / (f_osc * ct))
    part("R5", "Device:R", fmt(rt, "Ω"), "Resistor_SMD:R_0805_2012Metric",
         f"oscillator {f_osc / 1e3:.0f} kHz for {f / 1e3:.0f} kHz switching, from f ≈ 1.72 / (RT·CT) (datasheet example 15.4 kΩ, 1 nF → 110 kHz fits it); "
         f"the datasheet gives curves only: measure and trim", rating="1%")
    part("C5", "Device:C", "1nF", "Capacitor_SMD:C_0805_2012Metric", "timing capacitor", rating="C0G 50 V")
    part("C6", "Device:C", "100nF", "Capacitor_SMD:C_0805_2012Metric", "VREF decoupling (datasheet: at least 0.1 µF)", rating="X7R")
    # feedback
    rb = 10e3
    rt_fb = e24(rb * (18 / UCC["vfb"] - 1))
    vo = UCC["vfb"] * (1 + rt_fb / rb)
    part("R6", "Device:R", fmt(rt_fb, "Ω"), "Resistor_SMD:R_0805_2012Metric", f"output divider top: {vo:.2f} V with {fmt(rb, 'Ω')} below, FB at {UCC['vfb']} V", rating="1%")
    part("R7", "Device:R", fmt(rb, "Ω"), "Resistor_SMD:R_0805_2012Metric", "output divider bottom", rating="1%")
    part("R8", "Device:R", "22k", "Resistor_SMD:R_0805_2012Metric", "compensation (type 2), starting value: tune with a loop analyser at bring-up")
    part("C7", "Device:C", "22nF", "Capacitor_SMD:C_0805_2012Metric", "compensation zero at 330 Hz with R8, starting value")
    part("C8", "Device:C", "1nF", "Capacitor_SMD:C_0805_2012Metric", "compensation high-frequency pole, starting value")
    # switch and current sense
    i_lim = 1.25 * Ipk
    r_cs = e24(UCC["vcs_min"] / i_lim, "down")
    part("Q1", "Transistor_FET:Q_NMOS_GDS", "≥ 844 V MOSFET", "Package_TO_SOT_THT:TO-247-3_Vertical",
         f"from the parts selection (role aux.sw): Vds ≥ {o['Vds_pk'] / 0.8:.0f} V, peak {Ipk:.3f} A; TO-247 for creepage at {o['Vds_pk']:.0f} V", role="aux.sw")
    part("R9", "Device:R", "10", "Resistor_SMD:R_0805_2012Metric", "gate resistor")
    part("R10", "Device:R", "10k", "Resistor_SMD:R_0805_2012Metric", "gate pull-down: keeps the switch off while VDD is low")
    part("R11", "Device:R", fmt(r_cs, "Ω"), "Resistor_SMD:R_1206_3216Metric",
         f"current sense: limit {UCC['vcs_min']} V (minimum threshold) / {r_cs:g} Ω = {UCC['vcs_min'] / r_cs:.2f} A, against {Ipk:.3f} A needed (×{UCC['vcs_min'] / r_cs / Ipk:.2f}); "
         f"{max(x['Irms_p'] for x in ops) ** 2 * r_cs * 1e3:.0f} mW", rating="0.5 W, 1%")
    part("R12", "Device:R", "1k", "Resistor_SMD:R_0805_2012Metric", "current-sense filter (the datasheet lists no leading-edge blanking)")
    on_min = min(x["D"] for x in ops) / f
    part("C9", "Device:C", "470pF", "Capacitor_SMD:C_0805_2012Metric", f"filter time constant 0.47 µs against the shortest on-time {on_min * 1e6:.1f} µs", rating="C0G")
    # clamp
    llk = p["llkPct"] / 100 * o["Lp"]
    vcl, vr = o["Vcl"], o["Vr"]
    p_cl = 0.5 * llk * Ipk ** 2 * f * vcl / (vcl - vr)
    r_cl = vcl ** 2 / p_cl
    r_each = e24(r_cl / 2)
    c_cl = e24(1 / (0.1 * r_cl * f), "up")
    part("D1", "Device:D", "1000V fast", "Diode_SMD:D_SMA", f"clamp diode: blocks the bus plus the clamp voltage, {Vbus_max + o['Vcl']:.0f} V, while the switch is on; ultrafast", rating="1000 V, 1 A, trr ≤ 75 ns")
    for i, ref in enumerate(("R13", "R14")):
        part(ref, "Device:R", fmt(r_each, "Ω"), "Resistor_SMD:R_2512_6332Metric",
             f"clamp resistor, two in series: leakage {llk * 1e6:.0f} µH ({p['llkPct']}% of Lp) gives {p_cl:.2f} W at a {vcl:.0f} V clamp "
             f"(R = Vcl²/P = {r_cl / 1e3:.0f} kΩ); {p_cl / 2:.2f} W and {vcl / 2:.0f} V each", rating="1 W, 2512")
    part("C10", "Device:C", fmt(c_cl, "F"), "Capacitor_SMD:C_1206_3216Metric", f"clamp capacitor: ripple under 10% of the clamp voltage (C ≥ 1/(0.1·R·f))", rating="630 V C0G or X7R")
    # transformer and output
    t1 = json.loads((HERE.parents[2] / "magnetics" / "flyback" / "t1.json").read_text())
    if abs(t1["Lp"] - o["Lp"]) / o["Lp"] > 1e-6:
        raise SystemExit("magnetics/flyback/t1.json is from another study: rerun magnetics/flyback/t1.py")
    part("T1", "Device:Transformer_SP_1S", f"EF20 {t1['core']['material']} g{t1['core']['gap_mm']:.2f} {t1['Np']}:{t1['Ns']}",
         "aux-flyback:TDK_B66206B1110T001_EF20_Horizontal_10pin",
         f"magnetics/flyback/t1.py: {t1['core']['name']} {t1['core']['material']}, gap {t1['core']['gap_mm']:.2f} mm (AL {t1['core']['AL_nH']:.0f} nH), "
         f"Np {t1['Np']} in two halves around Ns {t1['Ns']}: Lp {t1['L_from_AL'] * 1e3:.2f} mH, n {t1['n']:.3f}, "
         f"{t1['B_at_limit'] * 1e3:.0f} mT at the worst current limit; winding sheet magnetics/flyback/T1-winding-spec.md",
         role="aux.t", rating=f"Lp {t1['Lp'] * 1e3:.2f} mH ±5 %, leakage ≤ {t1['Llk_est'] * 1e6:.0f} µH")
    part("D2", "Device:D_Schottky", "≥ 93 V Schottky", "Diode_SMD:D_SMB", f"output rectifier (role aux.d): {o['PIV']:.0f} V reverse, {max(x['Isec_avg'] for x in ops):.2f} A average, {max(x['Isec_pk'] for x in ops):.1f} A peak", role="aux.d")
    for ref in ("C11", "C12"):
        part(ref, "Device:C_Polarized", "470µF", "Capacitor_THT:CP_Radial_D10.0mm_P5.00mm",
             f"output bank of two (role aux.cout): {o['Cmin'] * 1e6:.0f} µF needed, bank ESR ≤ {p['ESR_mohm']} mΩ, {max(x['Isec_rms'] for x in ops):.2f} A rms", rating="25 V low ESR", role="aux.cout")
    part("R15", "Device:R", "2.2k", "Resistor_SMD:R_1206_3216Metric", "minimum load: keeps regulation with no load connected (8 mA, 0.15 W)", rating="0.25 W")
    part("J2", "Connector:Screw_Terminal_01x02", "+18V / GND", "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
         "18 V out, NOT isolated: at bus-negative potential")
    for ref, net in (("TP1", "VDD"), ("TP2", "GATE"), ("TP3", "CS"), ("TP4", "FB"), ("TP5", "BUS-")):
        part(ref, "Connector:TestPoint", net, "TestPoint:TestPoint_Pad_D1.5mm", f"bring-up test point on {net}")

    # nets: (ref, pin number) lists; pin numbers are the symbol's pin numbers
    nets = {
        "BUS+": [("J1", "1"), ("RF1", "1")],
        "BUS_F": [("RF1", "2"), ("C1", "1"), ("C2", "1"), ("R1", "1"), ("T1", "1"), ("R13", "1"), ("C10", "1")],
        "ST1": [("R1", "2"), ("R2", "1")],
        "ST2": [("R2", "2"), ("R3", "1")],
        "VDD": [("R3", "2"), ("C3", "1"), ("C4", "1"), ("D4", "1"), ("R4", "1"), ("U1", "7"), ("TP1", "1")],
        "VDD_FEED": [("R4", "2"), ("D3", "1")],
        "DRAIN": [("T1", "3"), ("Q1", "2"), ("D1", "2")],
        "T1_TAP": [("T1", "2")],
        "CLAMP": [("D1", "1"), ("R14", "2"), ("C10", "2")],
        "CLAMP_MID": [("R13", "2"), ("R14", "1")],
        "GATE_DRV": [("U1", "6"), ("R9", "1")],
        "GATE": [("R9", "2"), ("Q1", "1"), ("R10", "1"), ("TP2", "1")],
        "SRC": [("Q1", "3"), ("R11", "1"), ("R12", "1")],
        "CS": [("R12", "2"), ("C9", "1"), ("U1", "3"), ("TP3", "1")],
        "VREF": [("U1", "8"), ("C6", "1"), ("R5", "1")],
        "RTCT": [("R5", "2"), ("C5", "1"), ("U1", "4")],
        "FB": [("U1", "2"), ("R6", "2"), ("R7", "1"), ("R8", "1"), ("C8", "1"), ("TP4", "1")],
        "COMP_RC": [("R8", "2"), ("C7", "1")],
        "COMP": [("U1", "1"), ("C7", "2"), ("C8", "2")],
        "SEC": [("T1", "4"), ("D2", "2")],
        "+18V": [("D2", "1"), ("C11", "1"), ("C12", "1"), ("R15", "1"), ("R6", "1"), ("D3", "2"), ("J2", "1")],
        "BUS-": [("J1", "2"), ("C1", "2"), ("C2", "2"), ("C3", "2"), ("C4", "2"), ("D4", "2"), ("U1", "5"), ("C5", "2"), ("C6", "2"),
                 ("R7", "2"), ("R10", "2"), ("R11", "2"), ("C9", "2"), ("T1", "5"), ("C11", "2"), ("C12", "2"), ("R15", "2"), ("J2", "2"), ("TP5", "1")],
    }
    notes = [
        f"Start-up before the PFC runs: the bus is about {Vbus_pre:.0f} V (180 V mains rectified), below the {p['Vin_min']} V the workbench sizes the flyback for. "
        f"In DCM the peak current is unchanged and the duty rises to about {o['Lp'] * Ipk * f / Vbus_pre:.2f}, within the controller's 48%: it starts, but the workbench input range should be widened to cover it.",
        "Non-isolated: every node on this board, the 18 V output included, is at mains potential. Clearances to mains rules throughout; no touchable connections.",
        "Transformer polarity (the library symbol has no dots): the dots are at pin 1 (primary, BUS_F) and pin 5 (secondary, BUS-); DRAIN (pin 3) and SEC (pin 4) rise together when the switch turns off, so the secondary conducts while the switch is off. Pin 2 is the tap between the two primary halves (no PCB connection). Footprint pads carry the same numbers; the winding sheet (magnetics/flyback/T1-winding-spec.md) maps them to the former's pins.",
        "Compensation values are starting points; measure the loop at bring-up.",
    ]
    return dict(kind="aux-flyback-design", study=study.get("study"), controller="UCC28C44 (TI SLUS458I)", parts=P, nets=nets, notes=notes,
                summary=dict(f_sw=f, f_osc=f_osc, vout=vo, i_limit=UCC["vcs_min"] / r_cs, p_clamp=p_cl, t_start=t_start))


def add_chosen(d, path=HERE / "chosen-parts.json"):
    """Manufacturer, part number and supplier from the parts search (bom.py apply). Parts whose value was only a rating
    (the switch, the diodes) take the part number as their value; passives keep their value."""
    if not path.exists():
        return
    by_ref = {x["ref"]: x for x in d["parts"]}
    for c in json.loads(path.read_text())["parts"].values():
        for ref in c["refs"]:
            x = by_ref[ref]
            x.update(manufacturer=c["manufacturer"], mpn=c["mpn"], supplier=c["vendor"], supplier_pn=c["vendor_pn"],
                     datasheet=c["datasheet"], approved_by=c.get("approved_by", ""))
            if x["value"].startswith("≥") or "fast" in x["value"] or x["symbol"].startswith("Regulator_Controller") or ref.startswith("D3"):
                x["value"] = c["mpn"]


if __name__ == "__main__":
    src = Path(sys.argv[1] if len(sys.argv) > 1 else HERE / "study-aux.json")
    d = design(json.loads(src.read_text()))
    add_chosen(d)
    (HERE / "design.json").write_text(json.dumps(d, indent=1, ensure_ascii=False))
    for x in d["parts"]:
        print(f"{x['ref']:5} {x['value']:22} {x['basis'][:110]}")
    print(d["summary"])
