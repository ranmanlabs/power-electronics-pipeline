"""Clearances between nets of the auxiliary flyback, from the working voltage between each pair of nets.

One table, used by route.py (the router) and by build_pcb.py (which writes KiCad's design rules, aux-flyback.kicad_dru),
so the router and KiCad's DRC check the same thing.

Voltages are peaks against BUS- at the highest bus, 450 V (study-aux.json: Vin max 450 V, clamp 225 V above the bus,
switch node 675 V peak). Spacing is IPC-2221B table 6-1, column B2 (external conductors, uncoated, below 3050 m):
  up to 30 V 0.1 mm (we use 0.25, the minimum we design to), 31-150 V 0.6 mm, 151-300 V 1.25 mm,
  301-500 V 2.5 mm, above 500 V 0.005 mm per volt.
The whole board is non-isolated (connected to the mains through the rectifier): these are functional clearances
between conductors. Safety distances to anything a person can touch belong to the enclosure and are not set here.
"""
import math

V_PEAK = {  # peak voltage of each net against BUS-, V
    "BUS+": 450, "BUS_F": 450, "ST1": 300, "ST2": 150,
    "DRAIN": 675, "CLAMP": 675, "CLAMP_MID": 563,
    "T1_TAP": 563,  # midpoint of the two primary halves: (BUS_F + DRAIN)/2, 225..563 V
}
LV = 0  # every other net (BUS-, VDD, gate drive, control, +18 V): taken as 0 V, the largest difference to the HV nets
SWINGS = {"DRAIN"}  # the switch node swings between 0 and its peak

PAIR = {  # pairs whose difference is less than their peaks suggest
    frozenset({"CLAMP", "BUS_F"}): 225, frozenset({"CLAMP", "CLAMP_MID"}): 113,
    frozenset({"CLAMP_MID", "BUS_F"}): 113, frozenset({"CLAMP", "BUS+"}): 225,
    frozenset({"CLAMP_MID", "BUS+"}): 113, frozenset({"BUS+", "BUS_F"}): 450,  # the fusible resistor open: full bus across it
    frozenset({"ST1", "BUS_F"}): 150, frozenset({"ST1", "BUS+"}): 150, frozenset({"ST1", "ST2"}): 150,
    # the tap sits half way between BUS_F (450) and DRAIN (0..675): 225 V from either; 450 V from CLAMP when the drain is low
    frozenset({"T1_TAP", "BUS_F"}): 225, frozenset({"T1_TAP", "BUS+"}): 225, frozenset({"T1_TAP", "DRAIN"}): 225,
    frozenset({"T1_TAP", "CLAMP"}): 450, frozenset({"T1_TAP", "CLAMP_MID"}): 338,
}
HV_NETS = sorted(V_PEAK)


def v(net):
    return V_PEAK.get(net, LV)


def delta_v(a, b):
    """Highest working voltage between nets a and b."""
    if a == b:
        return 0
    k = frozenset({a, b})
    if k in PAIR:
        return PAIR[k]
    va, vb = v(a), v(b)
    d = abs(va - vb)
    if a in SWINGS:
        d = max(d, vb)
    if b in SWINGS:
        d = max(d, va)
    return d


def ipc_b2(dv):
    if dv <= 30:
        return 0.1
    if dv <= 150:
        return 0.6
    if dv <= 300:
        return 1.25
    if dv <= 500:
        return 2.5
    return math.ceil(dv * 0.005 * 10) / 10  # 675 V -> 3.4 mm


MIN_CLEARANCE = 0.25


def clearance(a, b):
    """Copper-to-copper clearance between nets a and b, mm (None for no net: treated as low voltage)."""
    return max(MIN_CLEARANCE, ipc_b2(delta_v(a or "", b or "")))


# Parts whose own pins are closer than the table asks: the part's maker rates its pin spacing for the voltage,
# so the rule between pads of the same part is relaxed to the part's pitch. Listed here so they are reviewed.
OWN_PIN_EXCEPTIONS = {
    "Q1": "TO-247 pins 5.45 mm apart: 2.95 mm between pads, gate/source to drain is 675 V (3.4 mm by the table)",
    "D1": "SMA, 1.5 mm between pads, 675 V reverse: use a part rated 1000 V in SMA, or move to SMB/SMC or axial if the review asks",
}
