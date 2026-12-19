"""Power-stage board of the 2 kW induction heater: mains input and EMI filter, inrush limiter, two-phase interleaved
totem-pole PFC, bulk and DC-link capacitors, half-bridge series-resonant inverter with split resonant capacitors, gate
drivers, current and voltage sensing, and the connectors to the auxiliary supply, the control board and the work coil.

Board decisions (2026-12-18, provisional until the reviews named in the notes):
- Three boards: this power board, the auxiliary flyback (hardware/kicad/aux-flyback, plugs in by wire) and a control board.
- Every heatsink device is TO-247-3 in one row on a single edge heatsink with a fan (the enclosure inputs in the study's mech section).
- Not isolated: the control ground is the bus negative (BUS-). Every node, the 18 V and 5 V rails included, is at mains potential.
- Bulk capacitance cut to what the heater needs (no hold-up requirement); resonant capacitor split in two (owners: Aman, Vaidahi).

Gate drivers: TI UCC21520DW (isolated dual channel, datasheet SLUSCJ9): channel A drives the high side from a bootstrap
supply, channel B the low side from 18 V. Dead time from the DT pin: tDT (ns) = 10 x RDT (kOhm).
Current sensing: Allegro ACS724LLCTR-20AB in each PFC phase (100 mV/A, 2.5 V at zero, 5 V supply) and ACS732 (40 A) in the coil lead.

  python3 design.py [study-power.json]  ->  design.json (read by gen_sch.py, place.py and bom.py)
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "aux-flyback"))
from design import e24, fmt  # noqa: E402  (same E24 rounding and value format as the aux board)

AUXLIB = "aux-flyback"  # the aux board's footprint library (the Würth 600 V bus block), shared through fp-lib-table
LIB = "power-stage"     # this board's generated footprints (gen_fp.py)
TO247 = "Package_TO_SOT_THT:TO-247-3_Vertical"
R0805, R1206, R2512 = "Resistor_SMD:R_0805_2012Metric", "Resistor_SMD:R_1206_3216Metric", "Resistor_SMD:R_2512_6332Metric"
C0805, C1206 = "Capacitor_SMD:C_0805_2012Metric", "Capacitor_SMD:C_1206_3216Metric"


def design(study):
    emi, pfc, hb = study["emi"], study["pfc"], study["stage"]
    pe, oe, pp, op, ph, oh = emi["p"], emi["outputs"], pfc["p"], pfc["outputs"], hb["p"], hb["outputs"]
    vbus_max = max(o["V"] for o in oh["ops"])               # highest bus the inverter sees (nominal + tolerance)
    vac_max, vac_pk = pe["Vac_max"], pe["Vac_max"] * math.sqrt(2)
    hbop = max(oh["ops"], key=lambda o: o["op"]["Ipk"])["op"]
    P, N = [], {}

    def part(ref, sym, value, fp, basis, **kw):
        P.append(dict(ref=ref, symbol=sym, value=value, footprint=fp, basis=basis, **kw))

    def net(name, *conns):
        N.setdefault(name, []).extend([list(c) for c in conns])

    def two(ref, a, b):  # a two-pin part between nets a (pin 1) and b (pin 2)
        net(a, (ref, "1"))
        net(b, (ref, "2"))

    # ------------------------------------------------------------------ mains input, fuse, surge, EMI filter
    part("J1", "Connector:Screw_Terminal_01x03", "L / N / PE", "TerminalBlock_RND:TerminalBlock_RND_205-00068_1x03_P7.50mm_Horizontal",
         f"mains input, {pe['Vac_min']}-{vac_max} V, {pe['Iline']:.1f} A rms at the lowest mains", rating=f"≥ {vac_max} V, ≥ 16 A, 3 way, 7.5 mm pitch (earth-to-live creepage)", mpn="1987960")
    net("L_IN", ("J1", "1")); net("N_IN", ("J1", "2")); net("PE", ("J1", "3"))
    part("F1", "Device:Fuse", "16A T", "Fuse:Fuseholder_Clip-6.3x32mm_Littelfuse_102071_Inline_P34.70x7.60mm_D2.00mm_Horizontal",
         f"mains fuse in PCB clips: {pe['Iline']:.1f} A / 0.75 → 16 A time-delay, melting I²t ≥ the inrush pulse / 0.29 (parts requirement emi.fuse)", rating=f"16 A T, ≥ {vac_max} V AC", role="emi.fuse")
    two("F1", "L_IN", "L_F")
    part("RV1", "Device:Varistor", f"{pe['movVac']}V", "Varistor:RV_Disc_D15.5mm_W6.4mm_P7.5mm",
         f"line-to-line surge clamp after the fuse; {pe['movVac']} V AC, {pe['movA']} A. OPEN (Aman): it clamps at about 830 V at its rated current, above the switches' "
         "rating: a second clamp stage or other parts are needed (study check emi.clamp)", role="emi.mov")
    two("RV1", "L_F", "N_IN")
    for ref, a, b, where in (("CX1", "L_F", "N_IN", "input"), ("CX2", "L_C", "AC_N", "after the common-mode choke")):
        part(ref, "Device:C", "1.5µF", "Capacitor_THT:C_Rect_L31.5mm_W13.0mm_P27.50mm_MKS4", f"X2 capacitor, {where}: the EMI model's {pe['Cx_uF']} µF per stage, "
             "1.5 µF the nearest stocked value inside the parts window (1.17-1.63 µF)",
             rating=f"X2, ≥ {vac_max} V AC", role="emi.cx")
        two(ref, a, b)
    rdis = pe["Rdis_kohm"] * 1e3
    for ref, a, b in (("R1", "L_F", "XDIS"), ("R2", "XDIS", "N_IN")):
        part(ref, "Device:R", fmt(e24(rdis / 2), "Ω"), R2512, f"X-capacitor discharge, two in series ({fmt(rdis, 'Ω')}): {vac_pk / 2:.0f} V and "
             f"{vac_max ** 2 / rdis / 2 * 1e3:.0f} mW each. OPEN (Aman): IEC 60335-1 asks 34 V within 1 s, which needs about 125 kΩ in all (study check emi.disstd)",
             rating="1 W, 2512, ≥ 200 V working", role="emi.rdis")
        two(ref, a, b)
    ldm = pe["Ldm_uH"] * 1e-6
    for ref, a, b in (("L1", "L_F", "L_D"), ("L2", "N_IN", "N_D")):
        part(ref, "Device:L", fmt(ldm, "H"), f"{LIB}:L_Toroid_Flat_D40mm_P20mm", f"differential-mode choke, one per line: {pe['Ldm_uH']} µH, {pe['Iline']:.1f} A rms (EMI model). "
             "Wound in-house on a powder toroid: no 150 µH / 15 A choke is stocked; placeholder 40 mm footprint until the core is chosen",
             rating=f"≥ 15 A, ≤ {pe['dcr_mohm']} mΩ", role="emi.ldm")
        two(ref, a, b)
    part("L3", "Device:Filter_EMI_LL", "CM choke", f"{LIB}:L_CommonMode_Toroid_Flat_D40mm",
         "common-mode choke, NOT SIZED YET: the EMI model covers differential mode only. Placeholder 40 mm toroid, wound in-house; pins 1-2 and 3-4 are its two windings", role="emi.lcm")
    net("L_D", ("L3", "1")); net("L_C", ("L3", "2")); net("N_D", ("L3", "3")); net("AC_N", ("L3", "4"))  # the filtered neutral goes straight to the line-frequency leg
    cy = 3.3e-9  # the parts requirement allows 2.65-5.3 nF per capacitor; 3.3 nF is the nearest common Y value (6.6 nF per line, about 0.6 mA leakage at 277 V)
    for ref, a, b in (("CY1", "L_C", "PE"), ("CY2", "AC_N", "PE"), ("CY3", "L_D", "PE"), ("CY4", "N_D", "PE")):
        part(ref, "Device:C", fmt(cy, "F"), "Capacitor_THT:C_Disc_D11.0mm_W5.0mm_P7.50mm",
             f"Y capacitor to protective earth, two per line (one each side of the common-mode choke): {2 * cy * 1e9:.1f} nF per line, "
             f"{2 * math.pi * pe['fline'] * vac_max * 2 * cy * 1e3:.2f} mA earth leakage at {vac_max} V (IEC 60335-1 allows about 1.5 mA for this appliance)", rating=f"Y1 or Y2, ≥ {vac_max} V AC", role="emi.cy")
        two(ref, a, b)
    # ------------------------------------------------------------------ inrush limiter and bypass relay
    part("RT1", "Device:Thermistor_NTC", f"{pe['ntcR']:g}", "Varistor:RV_Disc_D21.5mm_W7.5mm_P10mm",
         f"inrush limiter: {vac_pk:.0f} V / {pe['ntcR']} Ω = {oe['Iinr']:.1f} A peak; {oe['E']:.0f} J per start into the bulk capacitors", role="emi.ntc")
    two("RT1", "L_C", "AC_L")
    part("K1", "Relay:Relay_SPDT", "G2RL-1-E 12V", "Relay_THT:Relay_SPDT_Omron_G2RL-1-E",
         f"bypasses the NTC once the bulk is charged; 16 A contacts carry {pe['Iline']:.1f} A rms. Normally-closed contact unused", rating="16 A, 250 V AC contact, 12 V coil", role="emi.relay")
    net("L_C", ("K1", "11")); net("AC_L", ("K1", "14")); net("RLY_A1", ("K1", "A1")); net("RLY_DRV", ("K1", "A2"))
    r_coil, i_coil = 360.0, 12 / 360.0  # Omron G2RL-1-E 12 V DC coil (datasheet: 33.3 mA, 360 Ω)
    rs = e24((18 - 12) / i_coil)
    part("R3", "Device:R", fmt(rs, "Ω"), R2512, f"drops the 18 V rail to the 12 V coil: (18 − 12) V / {i_coil * 1e3:.1f} mA; {i_coil ** 2 * rs:.2f} W. Check against the chosen relay's coil resistance",
         rating="1 W, 2512")
    two("R3", "V18", "RLY_A1")
    part("Q30", "Transistor_FET:2N7002", "2N7002", "Package_TO_SOT_SMD:SOT-23", "relay coil switch, logic level from the control board")
    net("RLY_G", ("Q30", "1")); net("BUS-", ("Q30", "2")); net("RLY_DRV", ("Q30", "3"))
    part("D30", "Device:D", "1N4148W", "Diode_SMD:D_SOD-123", "relay coil freewheel diode")
    net("RLY_A1", ("D30", "1")); net("RLY_DRV", ("D30", "2"))
    part("R4", "Device:R", "100", R0805, "relay switch gate resistor")
    two("R4", "RLY_EN", "RLY_G")
    part("R5", "Device:R", "10k", R0805, "holds the relay off while the control board is absent or resetting")
    two("R5", "RLY_G", "BUS-")
    # ------------------------------------------------------------------ PFC: two interleaved fast legs, one line-frequency leg
    ipk_l = op["Ipk_L"]
    for ph_i, (sw, lin, u, lref, qh, ql, sens) in enumerate((("SW_A", "LA_IN", "U5", "L10", "Q1", "Q2", "I_PFC_A"), ("SW_B", "LB_IN", "U6", "L11", "Q3", "Q4", "I_PFC_B"))):
        part(u, "Sensor_Current:ACS724xLCTR-30AB", "ACS724LLCTR-30AB", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
             f"phase {'AB'[ph_i]} inductor current for average-current control: ±30 A range against {ipk_l:.1f} A peak; 66 mV/A around 2.5 V (5 V supply), "
             f"so 1.84-3.16 V over ±{ipk_l:.0f} A (the ±20 A version is out of stock)", mpn="ACS724LLCTR-30AB-T")
        net("AC_L", (u, "1"), (u, "2")); net(lin, (u, "3"), (u, "4")); net("BUS-", (u, "5")); net(f"{u}_F", (u, "6")); net(sens, (u, "7")); net("V5", (u, "8"))
        part(f"C{50 + ph_i * 2}", "Device:C", "1nF", C0805, "ACS724 FILTER pin: sets the output bandwidth with the internal resistor (datasheet curve)", rating="50 V X7R")
        two(f"C{50 + ph_i * 2}", f"{u}_F", "BUS-")
        part(f"C{51 + ph_i * 2}", "Device:C", "100nF", C0805, "ACS724 supply decoupling", rating="50 V X7R")
        two(f"C{51 + ph_i * 2}", "V5", "BUS-")
        part(lref, "Device:L", fmt(op["L"], "H"), f"{LIB}:L_Toroid_Flat_D47mm_P25mm",
             f"PFC boost inductor, phase {'AB'[ph_i]}: {op['L'] * 1e6:.0f} µH, {op['Irms_L']:.1f} A rms, {ipk_l:.1f} A peak at {pp['fsw']} kHz. Wound in-house to the "
             "OpenMagnetics design; placeholder 47 mm toroid footprint until the core is chosen", role="pfc.l")
        two(lref, lin, sw)
    # ------------------------------------------------------------------ switches and drivers: one UCC21520 per leg
    legs = [  # name, high switch, low switch, mid node, driver, gate R, dead time, bootstrap C, role, note
        ("PFCA", "Q1", "Q2", "SW_A", "U1", 4.7, 100e-9, 2.2e-6, "pfc.fast", "PFC phase A fast leg"),
        ("PFCB", "Q3", "Q4", "SW_B", "U2", 4.7, 100e-9, 2.2e-6, "pfc.fast", "PFC phase B fast leg"),
        ("SLOW", "Q5", "Q6", "AC_N", "U3", 10, 1e-6, 10e-6, "pfc.slow", "PFC line-frequency leg"),
        ("INV", "Q20", "Q21", "HB_SW", "U4", 10, ph["td_ns"] * 1e-9, 2.2e-6, "hb.sw", "inverter half bridge"),
    ]
    rn = [10]  # running resistor / capacitor / diode numbers for the drive circuits
    cn, dn = [60], [10]

    def R(value, a, b, basis, fp=R0805, **kw):
        ref = f"R{rn[0]}"; rn[0] += 1
        part(ref, "Device:R", value, fp, basis, **kw); two(ref, a, b); return ref

    def C(value, a, b, basis, fp=C0805, **kw):
        ref = f"C{cn[0]}"; cn[0] += 1
        part(ref, "Device:C", value, fp, basis, **kw); two(ref, a, b); return ref

    for name, qh, ql, mid, u, rg, td, cb, role, what in legs:
        vds_basis = {"pfc.fast": f"SiC (body diode hard-commutated in a continuous-conduction totem pole); {op['Vds']:.0f} V peak",
                     "pfc.slow": f"line-frequency leg: silicon superjunction, low Rds(on); {op['Vds']:.0f} V peak",
                     "hb.sw": f"{oh['Vds']:.0f} V peak, {hbop['Ipk']:.1f} A peak, {hbop['Isw']:.1f} A rms per switch, zero-voltage turn-on"}[role]
        for q, side in ((qh, "high"), (ql, "low")):
            part(q, "Transistor_FET:Q_NMOS_GDS", "TO-247 MOSFET", TO247, f"{what}, {side} side: {vds_basis}. On the edge heatsink with an insulating pad", role=role, heatsink=True)
        net("BUS+", (qh, "2")); net(mid, (qh, "3")); net(mid, (ql, "2")); net("BUS-", (ql, "3"))
        net(f"G_{qh}", (qh, "1")); net(f"G_{ql}", (ql, "1"))
        part(u, "Driver_FET:UCC21520DW", "UCC21520DW", "Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm",
             f"{what}: isolated dual gate driver (4 A source, 6 A sink); A = high side from the bootstrap, B = low side from 18 V. "
             "UCC21520ADW: the A version (lower supply cut-out) is the one in stock; the control board holds every PWM off until 18 V is up", mpn="UCC21520ADWR")
        net(f"PWM_{name}_H", (u, "1")); net(f"PWM_{name}_L", (u, "2")); net("V5", (u, "3"), (u, "8")); net("BUS-", (u, "4"), (u, "9"))
        net("DRV_DIS", (u, "5")); net(f"DT_{name}", (u, "6"))
        net(f"HO_{name}", (u, "15")); net(f"LO_{name}", (u, "10")); net(f"BST_{name}", (u, "16")); net(mid, (u, "14")); net("V18", (u, "11"))
        rdt = e24(td * 1e9 / 10 * 1e3)
        R(fmt(rdt, "Ω"), f"DT_{name}", "BUS-", f"dead time {td * 1e9:.0f} ns: tDT ≈ 10 ns per kΩ (UCC21520 datasheet)", rating="1%")
        R(fmt(rg, "Ω"), f"HO_{name}", f"G_{qh}", f"{qh} gate resistor (starting value: set from the switching waveforms at bring-up)", fp=R1206)
        R("10k", f"G_{qh}", mid, f"{qh} gate pull-down to its source")
        R(fmt(rg, "Ω"), f"LO_{name}", f"G_{ql}", f"{ql} gate resistor (starting value)", fp=R1206)
        R("10k", f"G_{ql}", "BUS-", f"{ql} gate pull-down")
        ref = f"D{dn[0]}"; dn[0] += 1
        part(ref, "Device:D", "1000V fast", "Diode_SMD:D_SMA", f"{what}: bootstrap diode, blocks the bus ({vbus_max:.0f} V) while the high side is on", rating="≥ 600 V, 1 A, trr ≤ 75 ns")
        net(f"BST_{name}", (ref, "1")); net(f"BR_{name}", (ref, "2"))
        R("2.2", "V18", f"BR_{name}", "bootstrap charging resistor: limits the first charge current", fp=R1206)
        hold = {"SLOW": "the line leg's high side stays on for a whole half cycle (10 ms): 10 µF holds it within about 1.5 V at the driver's 1.5 mA"}.get(name, "charged every switching cycle")
        C(fmt(cb, "F"), f"BST_{name}", mid, f"bootstrap capacitor: {hold}", fp=C1206, rating="35 V X7R")
        C("2.2µF", "V18", "BUS-", f"{what}: low-side driver supply decoupling at VDDB", fp=C1206, rating="35 V X7R")
        C("1µF", "V5", "BUS-", f"{what}: driver input-side supply (VCCI) decoupling", rating="16 V X7R")
    R("10k", "DRV_DIS", "V5", "holds every driver disabled (DIS high) until the control board pulls DRV_DIS low")
    # ------------------------------------------------------------------ bulk, DC link, commutation capacitors
    nb = 4
    for i in range(nb):
        part(f"C{10 + i}", "Device:C_Polarized", "470µF", "Capacitor_THT:CP_Radial_D30.0mm_P10.00mm_SnapIn",
             f"bulk, {nb} × 470 µF = {nb * 0.47:.2f} mF: ripple {op['ripple']:.1f} V pk-pk at {pp['Vbulk']} V; at least {pp['Cbulk_mF'] / 0.8:.2f} mF with −20 % tolerance, "
             "and the 100 Hz ripple current shared four ways. No hold-up requirement (provisional, Aman and Vaidahi)", rating="450 V, 105 °C, snap-in Ø30", role="pfc.cbulk")
        net("BUS+", (f"C{10 + i}", "1")); net("BUS-", (f"C{10 + i}", "2"))
    for ref, where in (("C14", "phase A"), ("C15", "phase B")):
        part(ref, "Device:C", "470nF", "Capacitor_THT:C_Rect_L26.5mm_W8.5mm_P22.50mm_MKS4",
             f"film capacitor across the PFC {where} fast leg and the line leg: keeps the switching loop short", rating="630 V DC, polypropylene")
        two(ref, "BUS+", "BUS-")
    for ref in ("C30", "C31"):
        part(ref, "Device:C", "6.8µF", "Capacitor_THT:C_Rect_L41.5mm_W20.0mm_P37.50mm_MKS4",
             f"DC-link film capacitor at the half bridge (two): carries the inverter's switching current, {hbop['Isw']:.1f} A rms per switch", rating="≥ 525 V DC, polypropylene", role="hb.cdc")
        two(ref, "BUS+", "BUS-")
    # ------------------------------------------------------------------ resonant tank: split capacitors, coil terminals, coil current
    cres = ph["C_uF"] * 1e-6 / 2
    for ref, a, b, side in (("C20", "BUS+", "RES_MID", "upper"), ("C21", "RES_MID", "BUS-", "lower")):
        part(ref, "Device:C", fmt(e24(cres * 1e9) * 1e-9, "F"), "Capacitor_THT:C_Rect_L41.5mm_W15.0mm_P37.50mm_MKS4",
             f"resonant capacitor, {side} half of the split pair ({ph['C_uF']} µF in all, tuned with the {ph['L_uH']} µH coil to {oh['f0'] / 1e3:.1f} kHz): "
             f"{hbop['Vc_pk']:.0f} V peak (Vdc/2 plus {hbop['Vc']:.0f} V resonant), {hbop['Icap']:.1f} A rms each", rating="≥ 725 V DC, ±5 %, polypropylene", role="hb.cres")
        two(ref, a, b)
    for ref, n, what in (("J20", "HB_SW", "half-bridge output"), ("J21", "COIL_B", "resonant-capacitor side")):
        part(ref, "Mechanical:MountingHole_Pad", "M4 lug", "MountingHole:MountingHole_4.3mm_M4_DIN965_Pad",
             f"work coil terminal ({what}): M4 screw and ring lug, {hbop['Irms']:.1f} A rms at {hbop['f'] / 1e3:.0f} kHz, {hbop['Vcoil']:.0f} V peak across the coil")
        net(n, (ref, "1"))
    part("U7", "Sensor_Current:ACS732xLATR-40AB", "ACS732KLATR-40AB", "Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm",
         f"coil current for power, phase (vessel detection) and fast over-current: ±40 A range against {hbop['Ipk']:.1f} A peak, 50 mV/A (5 V supply); 1 MHz bandwidth. "
         "In the capacitor-side lead, where the voltage is sinusoidal, not the switched node. Its fixed delay is calibrated out by the control board (study check ctl.phase: 123 ns)",
         mpn="ACS732KLATR-40AB-T")
    net("COIL_B", *[("U7", str(i)) for i in (1, 2, 3, 4)]); net("RES_MID", *[("U7", str(i)) for i in (5, 6, 7, 8)])
    net("BUS-", ("U7", "9"), ("U7", "10"), ("U7", "11")); net("I_COIL", ("U7", "12")); net("OC_FLT", ("U7", "13")); net("VOC", ("U7", "14")); net("V5", ("U7", "15"), ("U7", "16"))
    C("100nF", "V5", "BUS-", "ACS732 supply decoupling", rating="50 V X7R")
    R("10k", "OC_FLT", "V5", "pull-up for the ACS732 open-drain fault output")
    R("10k", "V5", "VOC", "ACS732 fault threshold divider, top. Starting value: set from the datasheet for a trip near 1.25 × the "
      f"{hbop['Ipk']:.0f} A peak, below the switches' derated 40 A (an aluminium pan reaches about 77 A: the trip must cover it)", rating="1%")
    R("10k", "VOC", "BUS-", "ACS732 fault threshold divider, bottom (starting value)", rating="1%")
    # ------------------------------------------------------------------ voltage sensing (to BUS-), bleeder
    rtop, rbot = 1e6, e24(1.8 / (vbus_max + 30 - 1.8) * 4e6, "down")
    for sig, src, what in (("V_BUS", "BUS+", "bus voltage"), ("V_ACL", "AC_L", "line terminal of the PFC (polarity and zero crossing)"), ("V_ACN", "AC_N", "neutral terminal of the PFC")):
        prev = src
        for k in range(4):
            nxt = f"{sig}_{k + 1}" if k < 3 else sig
            R(fmt(rtop, "Ω"), prev, nxt, f"{what} divider, one of four 1 MΩ in series: {(vbus_max + 30) / 4:.0f} V each at most", fp=R1206, rating="1%, ≥ 200 V working")
            prev = nxt
        R(fmt(rbot, "Ω"), sig, "BUS-", f"{what} divider bottom: {vbus_max + 30:.0f} V → {(vbus_max + 30) * rbot / (4e6 + rbot):.2f} V", rating="1%")
        C("1nF", sig, "BUS-", f"{what}: filter at the divider", rating="50 V X7R")
    rbl = 75e3
    for k in range(2):
        R(fmt(rbl, "Ω"), "BUS+" if k == 0 else "BLEED", "BLEED" if k == 0 else "BUS-",
          f"bus bleeder, two in series: {vbus_max ** 2 / (2 * rbl) / 2:.2f} W each at {vbus_max:.0f} V; {nb * 0.47e-3 * 2 * rbl:.0f} s time constant, so the bus takes about "
          f"{nb * 0.47e-3 * 2 * rbl * math.log(vbus_max / 60):.0f} s to fall below 60 V after switch-off", fp=R2512, rating="1 W, 2512, ≥ 250 V working")
    # ------------------------------------------------------------------ connectors: aux board, control board, heatsink NTC, earth bond
    part("J3", "Connector:Screw_Terminal_01x02", "BUS to aux", f"{AUXLIB}:Wuerth_691404910002B_WR-TBL_4049B_1x02_P7.50mm_Horizontal",
         "bus output to the auxiliary flyback's J1 (same Würth 600 V block); the aux board starts from the bus before the PFC runs", rating="≥ 450 V, 2 way, 7.5 mm")
    net("BUS+", ("J3", "1")); net("BUS-", ("J3", "2"))
    part("J4", "Connector:Screw_Terminal_01x02", "18V from aux", "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
         "18 V from the auxiliary flyback's J2 (same Phoenix block): gate drivers, relay, and on to the control board", mpn="1715721")
    net("V18", ("J4", "1")); net("BUS-", ("J4", "2"))
    ctl = ["V18", "V18", "BUS-", "BUS-", "V5", "BUS-", "PWM_PFCA_H", "PWM_PFCA_L", "PWM_PFCB_H", "PWM_PFCB_L", "PWM_SLOW_H", "PWM_SLOW_L", "PWM_INV_H", "PWM_INV_L",
           "DRV_DIS", "RLY_EN", "BUS-", "BUS-", "I_PFC_A", "I_PFC_B", "I_COIL", "OC_FLT", "V_BUS", "V_ACL", "V_ACN", "NTC_HS"]
    part("J5", "Connector_Generic:Conn_02x13_Odd_Even", "to control", "Connector_IDC:IDC-Header_2x13_P2.54mm_Vertical",
         "ribbon cable to the control board: 18 V out, 5 V back for the sensors and driver inputs, PWM in, sensing out. Signals at mains potential (BUS- reference)")
    for i, n in enumerate(ctl):
        net(n, ("J5", str(i + 1)))
    part("J6", "Connector_Generic:Conn_01x02", "heatsink NTC", "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical",
         "NTC on the heatsink, wired: read by the control board (bias resistor there) for derating and shutdown")
    net("NTC_HS", ("J6", "1")); net("BUS-", ("J6", "2"))
    part("H1", "Mechanical:MountingHole_Pad", "PE bond", "MountingHole:MountingHole_4.3mm_M4_DIN965_Pad",
         "protective-earth bond for the heatsink and the enclosure: the heatsink is earthed, so a failed insulating pad trips the supply instead of leaving it live")
    net("PE", ("H1", "1"))
    for i, (n, what) in enumerate((("V18", "18 V"), ("V5", "5 V"), ("BUS-", "BUS- (control ground, at mains potential)"), ("I_PFC_A", "PFC phase A current"),
                                   ("I_PFC_B", "PFC phase B current"), ("I_COIL", "coil current"))):
        part(f"TP{i + 1}", "Connector:TestPoint", "TP", "TestPoint:TestPoint_Pad_D2.0mm", f"test point: {what}. Low-voltage signals only; every node is at mains potential")
        net(n, (f"TP{i + 1}", "1"))
    notes = [
        "NOT ISOLATED. BUS- is the control ground and every node is at mains potential: use an isolation transformer and differential probes.",
        "Provisional choices to confirm: bulk 4 × 470 µF with no hold-up (Aman, Vaidahi); split resonant capacitors rated ≥ 725 V DC (Vaidahi); "
        "varistor clamp and second clamp stage (Aman); X-capacitor discharge to 34 V in 1 s (Aman).",
        "L1/L2 (differential-mode chokes), L3 (common-mode choke) and L10/L11 (PFC inductors) are wound in-house: footprints are placeholders until the cores are chosen.",
        "Gate resistors, the ACS732 trip divider and the ACS724 filter capacitors are starting values: set them at bring-up.",
        f"The bus stays hazardous for about {nb * 0.47e-3 * 2 * rbl * math.log(vbus_max / 60) / 60:.0f} minutes after switch-off (bleeder R): label the board.",
    ]
    return {"board": "power-stage", "study": study["study"], "parts": P, "nets": N, "notes": notes}


# Power paths the circuit must have: a series of parts joins each pair of nets (current in one pin, out of another).
# The netlist check only proves the schematic matches design.json; this proves design.json does what the circuit is for.
SERIES = {"F1": [("1", "2")], "L1": [("1", "2")], "L2": [("1", "2")], "L3": [("1", "2"), ("3", "4")], "RT1": [("1", "2")],
          "K1": [("11", "14")], "U5": [("1", "3")], "U6": [("1", "3")], "L10": [("1", "2")], "L11": [("1", "2")], "U7": [("1", "5")],
          "Q1": [("2", "3")], "Q2": [("2", "3")], "Q3": [("2", "3")], "Q4": [("2", "3")], "Q5": [("2", "3")], "Q6": [("2", "3")],
          "Q20": [("2", "3")], "Q21": [("2", "3")], "C20": [("1", "2")], "C21": [("1", "2")]}
PATHS = [("L_IN", "AC_L", "mains line through fuse, filter and inrush limiter to the PFC"),
         ("N_IN", "AC_N", "mains neutral through the filter to the PFC line-frequency leg"),
         ("AC_L", "SW_A", "PFC phase A"), ("AC_L", "SW_B", "PFC phase B"),
         ("AC_N", "BUS+", "line-frequency leg, upper switch"), ("AC_N", "BUS-", "line-frequency leg, lower switch"),
         ("SW_A", "BUS+", "phase A upper"), ("SW_B", "BUS-", "phase B lower"), ("HB_SW", "BUS+", "inverter upper"),
         ("HB_SW", "BUS-", "inverter lower"), ("COIL_B", "BUS+", "coil return through the sensor and the upper resonant capacitor"),
         ("COIL_B", "BUS-", "coil return through the lower resonant capacitor")]


def check_paths(d):
    pin_net = {(r, p): n for n, conns in d["nets"].items() for r, p in conns}
    adj = {}
    for ref, pairs in SERIES.items():
        for a, b in pairs:
            na, nb = pin_net.get((ref, a)), pin_net.get((ref, b))
            if na and nb:
                adj.setdefault(na, set()).add(nb)
                adj.setdefault(nb, set()).add(na)
    bad = []
    for a, b, what in PATHS:
        seen, todo = {a}, [a]
        while todo:
            for m in adj.get(todo.pop(), ()):
                if m not in seen:
                    seen.add(m)
                    todo.append(m)
        if b not in seen:
            bad.append(f"no power path {a} -> {b} ({what})")
    single = [n for n, c in d["nets"].items() if len(c) < 2]
    bad += [f"net {n} has one connection" for n in single]
    if bad:
        raise SystemExit("design.py: " + "; ".join(bad))


def main():
    study = json.loads((HERE / (sys.argv[1] if len(sys.argv) > 1 else "study-power.json")).read_text())
    d = design(study)
    check_paths(d)
    chosen = HERE / "chosen-parts.json"
    if chosen.exists():
        add_chosen(d, json.loads(chosen.read_text())["parts"])
    (HERE / "design.json").write_text(json.dumps(d, indent=1, ensure_ascii=False))
    print(f"design.json: {len(d['parts'])} parts, {len(d['nets'])} nets")


def add_chosen(d, chosen):
    """Manufacturer, part number and supplier from the parts search (bom.py apply), by reference."""
    by_ref = {r: c for c in chosen.values() for r in c.get("refs", [])}
    for p in d["parts"]:
        c = by_ref.get(p["ref"])
        if not c:
            continue
        p.update(manufacturer=c["manufacturer"], mpn=c["mpn"], supplier=c["vendor"], supplier_pn=c["vendor_pn"], datasheet=c.get("datasheet") or "",
                 approved_by=c.get("approved_by", ""))
        if p["value"] in ("TO-247 MOSFET", "1000V fast") or p["symbol"].startswith(("Driver_FET", "Sensor_Current")):
            p["value"] = c["mpn"]


if __name__ == "__main__":
    main()
