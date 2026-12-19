"""Clearances and track widths for the power board, from the workbench study (study-power.json).

One table, used by route.py (the router), build_pcb.py (KiCad's design rules, power-stage.kicad_dru) and the copper-width
report, so the router and KiCad's DRC check the same thing.

1. Between nets (functional spacing). The whole board is non-isolated: BUS- is the rectified mains, and so are the
   18 V, 5 V and control nets, which are referenced to it. Spacing between them is IPC-2221B table 6-1, column B2
   (external, uncoated, below 3050 m), from the highest voltage between the two nets, as on the aux board:
     up to 30 V 0.25 mm (our minimum), 31-150 V 0.6, 151-300 V 1.25, 301-500 V 2.5, above 500 V 0.005 mm per volt.
   IEC 60335-1 (household appliances) lets functional insulation be closer than its own tables if the appliance passes
   the fault tests with it short-circuited: that test is what this spacing relies on (OPEN, Aman).
2. To earth (basic insulation). PE copper, the earthed heatsink and the mounting screws are kept from every other net by
   the IEC 60664-1 creepage for pollution degree 2, material group IIIa (ordinary FR-4, CTI 175-400), at the working
   voltage to earth (these also exceed the 3.0 mm clearance for a 4 kV impulse):
     mains-side nets (277 V rms, 320 V row) 3.2 mm; the bus and everything referenced to it (up to 400 V) 4.0 mm;
     the coil and resonant nodes (up to about 500 V rms) 5.0 mm.
   OPEN (Aman): confirm the figures against the standard's table, and whether high-CTI laminate (group I) is wanted.

Voltages: each net has a range against BUS- (lo, hi), worst case. The voltage between two nets is the largest difference
of their ranges, except: nets riding on a switch node (bootstrap, high-side gate) are 20 V from that node; divider and
bleeder taps are a fixed fraction of their source; nets either side of a current sensor's primary are 20 V apart.
"""
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
S = json.loads((HERE / "study-power.json").read_text())
VBUS = float(S["link"]["Vmax"])                                     # 450 V: highest regulated bus
VSW = round(max(o["V"] for o in S["stage"]["outputs"]["ops"]) * (1 + S["stage"]["p"]["overshoot"] / 100))  # 462 V switch-node peak
RING = VSW - max(o["V"] for o in S["stage"]["outputs"]["ops"])      # overshoot above the rail, taken below BUS- too
VCPK = max(o["op"]["Vc_pk"] for o in S["stage"]["outputs"]["ops"])  # 580 V: resonant capacitor peak (Vdc/2 + resonant swing)
VCAC = max(o["op"]["Vc"] for o in S["stage"]["outputs"]["ops"])     # 384 V: resonant swing

MAINS = ["L_IN", "L_F", "L_D", "L_C", "N_IN", "N_D", "XDIS"]
LINE = ["AC_L", "AC_N", "LA_IN", "LB_IN"]  # mains after the filter; the totem-pole's switches keep it within the rails
SWITCH = ["SW_A", "SW_B", "HB_SW"]
RESONANT = ["RES_MID", "COIL_B"]
RANGE = {n: (0, VBUS) for n in MAINS + LINE + ["K1_NC"]}  # K1_NC: the relay's unused contact (route.py)
RANGE.update({n: (-RING, VSW) for n in SWITCH})
RANGE.update({"BUS+": (VBUS, VBUS), "AC_N": (-RING, VBUS)})
RANGE.update({n: (VBUS / 2 - VCAC - RING, VCPK + RING) for n in RESONANT})  # the split pair's midpoint swings past both rails
LV = (0, 20)                                         # BUS- and everything referenced to it
DOMAIN = {}                                           # net: the switch node it rides on (20 V above it)
for leg, node, qh in (("PFCA", "SW_A", "Q1"), ("PFCB", "SW_B", "Q3"), ("SLOW", "AC_N", "Q5"), ("INV", "HB_SW", "Q20")):
    for n in (f"BST_{leg}", f"HO_{leg}", f"G_{qh}"):
        DOMAIN[n] = node
TAP = {}                                              # net: (source net, fraction of its voltage)
for src, chain in (("BUS+", "V_BUS"), ("AC_L", "V_ACL"), ("AC_N", "V_ACN")):
    r_top, r_bot = 1e6, 16e3                          # 4 x 1 MOhm over 16 kOhm (design.py)
    for k in (1, 2, 3):
        TAP[f"{chain}_{k}"] = (src, ((4 - k) * r_top + r_bot) / (4 * r_top + r_bot))
    TAP[chain] = (src, r_bot / (4 * r_top + r_bot))
TAP["BLEED"] = ("BUS+", 0.5)
TAP["XDIS"] = ("L_F", 0.5)  # midpoint of the X-capacitor discharge pair (L_F to N_IN)
PAIR = {frozenset({"AC_L", "LA_IN"}): 20, frozenset({"AC_L", "LB_IN"}): 20, frozenset({"COIL_B", "RES_MID"}): 20}
PE = "PE"
PE_CREEPAGE = {**{n: 3.2 for n in MAINS + LINE}, **{n: 5.0 for n in RESONANT + ["HB_SW"]}}
PE_DEFAULT = 4.0
EARTHED_WASHER_R = 4.5   # M4 screw head and washer radius: earthed if the box is metal
MIN_CLEARANCE = 0.25


def rng(n):
    if n in DOMAIN:
        lo, hi = rng(DOMAIN[n])
        return lo, hi + 20
    if n in TAP:
        lo, hi = rng(TAP[n][0])
        return lo * TAP[n][1], hi * TAP[n][1]
    return RANGE.get(n, LV)


def delta_v(a, b):
    """Highest working voltage between nets a and b (neither PE)."""
    a, b = a or "", b or ""
    if a == b:
        return 0
    if frozenset({a, b}) in PAIR:
        return PAIR[frozenset({a, b})]
    da, db = DOMAIN.get(a), DOMAIN.get(b)
    if da and (da == b or da == db):
        return 20
    if db and db == a:
        return 20
    if da:
        return delta_v(da, b) + 20
    if db:
        return delta_v(a, db) + 20
    ta, tb = TAP.get(a), TAP.get(b)
    if ta and tb and ta[0] == tb[0]:
        return round(abs(ta[1] - tb[1]) * max(map(abs, rng(ta[0]))))
    if ta and ta[0] == b:
        return round((1 - ta[1]) * max(map(abs, rng(b))))
    if tb and tb[0] == a:
        return round((1 - tb[1]) * max(map(abs, rng(a))))
    (la, ha), (lb, hb) = rng(a), rng(b)
    return round(max(abs(ha - lb), abs(hb - la)))


def ipc_b2(dv):
    if dv <= 30:
        return 0.1
    if dv <= 150:
        return 0.6
    if dv <= 300:
        return 1.25
    if dv <= 500:
        return 2.5
    return math.ceil(dv * 0.005 * 10) / 10


def to_earth(net):
    return PE_CREEPAGE.get(net or "", PE_DEFAULT)


def clearance(a, b):
    """Copper-to-copper clearance between nets a and b, mm."""
    if a == b:
        return MIN_CLEARANCE
    if PE in (a, b):
        return to_earth(b if a == PE else a)
    return max(MIN_CLEARANCE, ipc_b2(delta_v(a, b)))


# ---------------------------------------------------------------- currents and copper widths
# Copper: 2 oz (70 um) outer layers. Width for the rms current at 20 C rise, IPC-2221 external conductors:
# I = 0.048 dT^0.44 A^0.725 (A in mil^2). The board pours each power net on both layers; the check counts both.
CU_MIL = 2.76
I_LINE = S["emi"]["p"]["Iline"]                                       # 12 A at the lowest mains
I_PH = S["pfc"]["outputs"]["Irms_L"]                                  # 6 A per PFC phase
I_COIL = max(o["op"]["Irms"] for o in S["stage"]["outputs"]["ops"])   # 19.4 A coil
CURRENT = {**{n: I_LINE for n in MAINS + ["AC_L", "AC_N", PE]},       # PE: a Y-capacitor fault returns line current
           **{n: I_PH for n in ["LA_IN", "LB_IN", "SW_A", "SW_B"]},
           "BUS+": I_COIL / math.sqrt(2), "BUS-": I_COIL / math.sqrt(2),  # inverter switch rms: the largest bus current
           **{n: I_COIL for n in RESONANT + ["HB_SW"]}}
CURRENT.pop("XDIS")


def width_for(i, rise=20.0):
    area = (i / (0.048 * rise ** 0.44)) ** (1 / 0.725)
    return round(area / CU_MIL * 0.0254, 2)


REQUIRED_WIDTH = {n: width_for(i) for n, i in CURRENT.items()}
# The copper joining a leg's two transistors carries one transistor's current, not the node's whole current. In the
# inverter and the line-frequency leg each transistor conducts half the time: rms / sqrt(2). (The PFC fast legs' duty
# varies over the line cycle, so their joins keep the full phase current.)
JOIN_CURRENT = {"HB_SW": I_COIL / math.sqrt(2), "AC_N": I_LINE / math.sqrt(2)}
JOIN_WIDTH = {n: width_for(i) for n, i in JOIN_CURRENT.items()}

# Four layers: outer 2 oz (signals and power pours), inner 1 oz solid planes. The planes carry the bus: every leg, the
# bulk and film capacitors and the bus connector join them through their pins, and the two planes lie on top of each
# other (low loop inductance for the half bridges).
LAYERS = 4
PLANES = {"BUS-": "In1.Cu", "BUS+": "In2.Cu"}

# Parts whose own pins are closer than the table asks: the part's maker rates its pin spacing for the voltage.
# KiCad's rules relax the clearance inside these courtyards to the listed minimum, so they are reviewed here.
OWN_PIN_EXCEPTIONS = {
    f"D{n}": "bootstrap diode US1M, SMA: 1.5 mm between pads for the full switch-node swing (2.6 mm by the table); "
             "the diode is rated 1000 V across those pins. Move to SMB/SMC if the review asks" for n in (10, 11, 12, 13)}


if __name__ == "__main__":
    print(f"bus {VBUS:.0f} V, switch nodes {VSW} V peak ({RING:.0f} V ringing), resonant nodes {rng('RES_MID')}")
    for a, b in (("BUS+", "BUS-"), ("SW_A", "BUS+"), ("SW_A", "SW_B"), ("G_Q1", "BUS+"), ("G_Q1", "SW_A"), ("HB_SW", "COIL_B"),
                 ("RES_MID", "BUS+"), ("L_F", "N_IN"), ("V_BUS_1", "V_BUS_2"), ("V_BUS_1", "BUS+"), ("V_BUS", "BUS-"), ("PE", "L_C"), ("PE", "BUS-")):
        print(f"  {a:8s} {b:8s} {delta_v(a, b) if PE not in (a, b) else '-':>5} V  {clearance(a, b)} mm")
    for n, w in sorted(REQUIRED_WIDTH.items()):
        print(f"  {n:8s} {CURRENT[n]:5.1f} A  {w} mm")
