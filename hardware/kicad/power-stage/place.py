"""Places the power board on the outline the workbench gives (study-power.json "mech"), with the aux board's placement
script (hardware/kicad/aux-flyback/place.py: footprints, nets from the schematic, courtyard and edge checks). Run with
KiCad's Python:  <KiCad's Python> place.py --footprints <KiCad footprints folder> --cli <kicad-cli>  (make.sh: tools/kicad-env.sh)

Layout by function, mains on the left, heatsink on the top edge, coil on the right (the study's edge assignments):
- left column: mains terminal, fuse, varistor, X capacitor, the two differential-mode chokes and the common-mode choke going
  up the left edge, Y capacitors, then the inrush NTC and its bypass relay, which hand the line to the PFC;
- top edge: the heatsink, its switches in one row (line leg, PFC phase A, PFC phase B, inverter), one driver under each pair
  with its gate, bootstrap and dead-time parts packed beside it;
- middle: the two PFC inductors with their current sensors, the bulk capacitors in a 2 x 2 block, the PFC film capacitors;
- right: the inverter's DC-link film capacitors under its switches, the split resonant capacitors, the coil lugs on the right
  edge and the coil current sensor;
- bottom: the connectors to the aux and control boards and the bus voltage divider; test points and spare small parts
  in the corner right of the heatsink.
Large parts have fixed positions (BIG); small parts are packed into the zone of the circuit they belong to (ZONES).
Writes power-stage.unrouted.kicad_pcb and geometry.json, and fails on any courtyard overlap, part off the board, or part
under the heatsink.
"""
import json
import math
import sys
from pathlib import Path

import pcbnew

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "aux-flyback"))
import place as P  # noqa: E402
sys.path.insert(0, str(HERE))  # this board's hvrules, not the aux board's

study = json.loads((HERE / "study-power.json").read_text())
mech = study["mech"]
W, H = float(mech["board_mm"]["L"]), float(mech["board_mm"]["W"])
assert (mech["edges"]["inlet"], mech["edges"]["coil"], mech["edges"]["heatsink"]) == ("left", "right", "top"), "layout written for inlet left, coil right, heatsink top"
HS_L, HS_D = mech["heatsink_mm"]["L"], mech["heatsink_mm"]["D"]
HS_X0 = W - 25.0 - HS_L          # the heatsink sits towards the coil end, so the inverter switches are nearest the coil
HEATSINK = (HS_X0, 0.0, HS_X0 + HS_L, HS_D)
import hvrules  # noqa: E402  (earth distances: heatsink and mounting screws are taken as earthed)
HS_GAP = max(hvrules.PE_CREEPAGE.values())   # 5.0 mm: no copper this close to the heatsink
ROW_Y = HS_D + HS_GAP + 2.5      # TO-247 lead row (pads 4.5 mm long): pad edges 5.25 mm from the heatsink face
HOLE_KEEP = hvrules.EARTHED_WASHER_R + hvrules.PE_DEFAULT   # 8.5 mm: copper-free radius round each mounting screw
PITCH = HS_L / 8.0               # eight switches along the heatsink

ORDER = ["Q5", "Q6", "Q1", "Q2", "Q3", "Q4", "Q20", "Q21"]  # line leg, PFC A, PFC B, inverter (nearest the coil)
LEGS = {"SLOW": ("Q5", "Q6", "U3", "PFC line-frequency leg"), "PFCA": ("Q1", "Q2", "U1", "PFC phase A fast leg"),
        "PFCB": ("Q3", "Q4", "U2", "PFC phase B fast leg"), "INV": ("Q20", "Q21", "U4", "inverter half bridge")}

BIG = {
    # mains input and EMI filter, left column (x, y, rotation)
    "J1": (7.0, 150.0, 90), "F1": (16.0, 172.0, 0), "CX1": (20.0, 160.0, 0), "RV1": (58.0, 172.0, 0),
    "L1": (34.0, 128.0, 0), "L2": (34.0, 85.0, 0), "L3": (34.0, 40.0, 0),
    "CX2": (10.0, 9.0, 0), "CY1": (44.0, 8.0, 0), "CY2": (57.0, 8.0, 0), "CY3": (57.0, 66.0, 0), "CY4": (57.0, 75.0, 0),
    "K1": (61.0, 92.0, 0), "RT1": (61.0, 125.0, 0), "H1": (63.0, 16.0, 0),
    # PFC inductors, sensors, bulk block, film capacitors
    "L10": (108.0, 104.0, 0), "L11": (108.0, 153.0, 0), "U5": (79.0, 100.0, 90), "U6": (79.0, 150.0, 90),
    "C10": (146.0, 103.0, 0), "C11": (146.0, 136.0, 0), "C12": (178.0, 103.0, 0), "C13": (178.0, 136.0, 0),
    "C14": (138.0, 82.0, 0), "C15": (168.0, 82.0, 0),
    # inverter: DC link under its switches, resonant pair, coil lugs, coil current sensor
    "C30": (217.0, 84.0, 270), "C31": (238.0, 84.0, 270), "C20": (215.0, 128.0, 270), "C21": (232.0, 128.0, 270),
    "J20": (244.0, 140.0, 0), "J21": (244.0, 158.0, 0), "U7": (230.0, 174.0, 0),
    # connectors: J3/J4 to the aux board at the bottom; J5 (control board ribbon) and J6 (heatsink NTC) in the corner right
    # of the heatsink, next to the drivers they serve
    "J3": (140.0, 158.0, 0), "J4": (162.0, 172.5, 0), "J5": (240.5, 74.0, 180),  # right of the heatsink end; supply pins 1-6 at the bottom end
    "J6": (236.0, 22.0, 0),
}
NODE = {"SLOW": "AC_N", "PFCA": "SW_A", "PFCB": "SW_B", "INV": "HB_SW"}
# One leg's driver and its parts, relative to the high-side switch's gate pin (x) and the switch lead row (y): (dx, dy, rot).
# The driver is turned so its output pins face the switches: top row, left to right, pins 16 BST, 15 HO, 14 node,
# 13-12 unused, 11 V18, 10 LO, 9 BUS-; its input pins face away. Gate resistors stand just below each gate pin, the
# bootstrap capacitor, diode and resistor to the driver's left (the capacitor's node pad faces down: the driver's node
# pin reaches it under the driver body), the supply capacitors beside their pins. The high-side
# source joins the low-side drain on the bottom layer under the low-side gate (routed), and the switch node leaves the
# leg downwards from the low-side drain, right of every part here, so nothing of the leg is boxed in.
LEG_TEMPLATE = {
    "U": (9.4, 16.5, 90), "Rg_h": (3.3, 8.0, 90), "Rgs_h": (0.6, 8.0, 90), "Cbst": (2.0, 14.0, 270),
    "D": (-3.0, 17.0, 270), "Rbst": (-3.0, 24.0, 90), "Cvddb": (13.6, 8.0, 0), "Rg_l": (17.3, 8.0, 90),
    "Rgs_l": (20.2, 8.0, 90), "Cvcci": (7.6, 25.9, 270), "RDT": (11.3, 25.5, 90),  # Cvcci upright under the V5 pin: pins 1-2 (PWM) and 5 (disable) escape past it
}
HOLES = [(5.5, H - 5.5), (W - 5.5, 5.5), (W - 5.5, H - 5.5)]  # M4, pad clear of the edge


def leg_x(i):
    return HS_X0 + 4.0 + i * PITCH


def bbox_at(fp, x, y, rot):
    fp.SetPosition(P.mm(x, y))
    fp.SetOrientationDegrees(rot)
    sh = fp.GetCourtyard(pcbnew.F_CrtYd)
    bb = sh.BBox() if sh.OutlineCount() else fp.GetBoundingBox(False)
    return (pcbnew.ToMM(bb.GetLeft()) - P.OX, pcbnew.ToMM(bb.GetTop()) - P.OY, pcbnew.ToMM(bb.GetRight()) - P.OX, pcbnew.ToMM(bb.GetBottom()) - P.OY)


def overlaps(a, b, gap=0.3):
    return a[0] < b[2] + gap and b[0] < a[2] + gap and a[1] < b[3] + gap and b[1] < a[3] + gap


def pack(fps, refs, zone, taken, pos, gap=1.2):
    """Places refs left to right, row by row, inside zone (x0, y0, x1, y1), avoiding everything already taken, with gap mm
    between courtyards: room for the via each pad on a bus plane needs."""
    x0, y0, x1, y1 = zone
    for ref in refs:
        fp = fps[ref]
        done = False
        y = y0
        while not done and y < y1:
            x = x0
            while x < x1:
                for rot in (0, 90):
                    b = bbox_at(fp, x, y, rot)
                    # shift so the courtyard's top-left sits at (x, y)
                    dx, dy = x - b[0], y - b[1]
                    b = (b[0] + dx, b[1] + dy, b[2] + dx, b[3] + dy)
                    if b[2] <= x1 and b[3] <= y1 and not any(overlaps(b, t, gap) for t in taken):
                        pos[ref] = (x + dx, y + dy, rot)
                        taken.append(b)
                        done = True
                        break
                if done:
                    break
                x += 0.5
            y += 0.5
        if not done:
            raise SystemExit(f"place.py: no room for {ref} in zone {zone}")


def main():
    fpdir = Path(sys.argv[sys.argv.index("--footprints") + 1])
    cli = sys.argv[sys.argv.index("--cli") + 1]
    libs = {"power-stage": HERE / "power-stage.pretty", "aux-flyback": HERE.parent / "aux-flyback" / "aux-flyback.pretty"}
    d = json.loads((HERE / "design.json").read_text())
    parts = {p["ref"]: p for p in d["parts"]}
    fps = {}
    for ref, p in parts.items():
        lib, name = p["footprint"].split(":")
        fps[ref] = pcbnew.FootprintLoad(str(libs.get(lib, fpdir / f"{lib}.pretty")), name)
    pos = dict(BIG)
    for i, q in enumerate(ORDER):
        pos[q] = (leg_x(i), ROW_Y, 0)

    def nets_of(ref):
        return {n for n, conns in d["nets"].items() for r, _ in conns if r == ref}

    def upright(ref, top_net):
        """Rotation that stands a two-pin part upright with its pin on top_net uppermost (270 puts pin 1 on top)."""
        pin1 = next(n for n, conns in d["nets"].items() for r, pin in conns if r == ref and str(pin) == "1")
        return 270 if pin1 == top_net else 90

    for name, (qh, ql, u, what) in LEGS.items():  # each leg's driver and its parts at fixed places (LEG_TEMPLATE)
        x0 = leg_x(ORDER.index(qh))
        node = NODE[name]
        want = {"U": None, "Rg_h": {f"HO_{name}", f"G_{qh}"}, "Rgs_h": {f"G_{qh}", node}, "Rg_l": {f"LO_{name}", f"G_{ql}"},
                "Rgs_l": {f"G_{ql}", "BUS-"}, "Cbst": {f"BST_{name}", node}, "D": {f"BST_{name}", f"BR_{name}"},
                "Rbst": {"V18", f"BR_{name}"}, "RDT": {f"DT_{name}", "BUS-"}}
        own = [r for r in parts if parts[r]["basis"].startswith(what)]
        found = {"U": u, **{k: next(r for r in parts if nets_of(r) == v and r[0] in "RCD") for k, v in want.items() if v},
                 "Cvddb": next(r for r in own if nets_of(r) == {"V18", "BUS-"}), "Cvcci": next(r for r in own if nets_of(r) == {"V5", "BUS-"})}
        for k, ref in found.items():
            dx, dy, rot = LEG_TEMPLATE[k]
            pos[ref] = (x0 + dx, ROW_Y + dy, rot)
    band = (HEATSINK[0] - HS_GAP, 0.0, HEATSINK[2] + HS_GAP, HEATSINK[3] + HS_GAP)
    taken = [bbox_at(fps[r], *pos[r]) for r in pos] + [band] + [(x - HOLE_KEEP, y - HOLE_KEEP, x + HOLE_KEEP, y + HOLE_KEEP) for x, y in HOLES]

    small = [r for r in parts if r not in pos]
    groups = {}
    rest = small
    by = lambda pred: [r for r in rest if pred(r)]
    groups[(56.0, 133.0, 76.0, 150.0)] = by(lambda r: nets_of(r) & {"RLY_A1", "RLY_DRV", "RLY_G", "RLY_EN"})
    groups[(56.0, 150.0, 76.0, 166.0)] = by(lambda r: nets_of(r) & {"XDIS"})
    groups[(73.0, 106.0, 84.0, 143.0)] = by(lambda r: nets_of(r) & {"U5_F", "U6_F"} or "ACS724 supply" in parts[r]["basis"])
    groups[(200.0, 160.0, 224.0, 180.0)] = by(lambda r: nets_of(r) & {"VOC", "OC_FLT"} or "ACS732 supply" in parts[r]["basis"])
    placed = {r for g in groups.values() for r in g}
    groups[(182.0, 166.0, 206.0, 180.0)] = [r for r in rest if r not in placed and nets_of(r) & {"BLEED"}]
    placed = {r for g in groups.values() for r in g}
    # mains-sensing dividers: two straight chains, 1 MOhm steps end to end, so each step's voltage is only across itself
    for col, (chain, src) in enumerate((("V_ACL", "AC_L"), ("V_ACN", "AC_N"))):
        steps = [src, f"{chain}_1", f"{chain}_2", f"{chain}_3", chain, "BUS-"]
        for k in range(5):
            ref = next(r for r in rest if nets_of(r) == {steps[k], steps[k + 1]} and r.startswith("R"))
            pos[ref] = (59.5 + 7.0 * col, 28.0 + 5.0 * k, upright(ref, steps[k]))  # equal nets face each other; 6.4 mm clear of H1
        cap = next(r for r in rest if nets_of(r) == {chain, "BUS-"} and r.startswith("C"))
        pos[cap] = (59.5 + 7.0 * col, 53.0, upright(cap, chain))
    # bus voltage divider: the same straight chain, in the column between the bulk block and the resonant capacitors
    steps = ["BUS+", "V_BUS_1", "V_BUS_2", "V_BUS_3", "V_BUS", "BUS-"]
    for k in range(5):
        ref = next(r for r in rest if nets_of(r) == {steps[k], steps[k + 1]} and r.startswith("R"))
        pos[ref] = (202.8, 127.0 + 6.0 * k, upright(ref, steps[k]))
    cap = next(r for r in rest if nets_of(r) == {"V_BUS", "BUS-"} and r.startswith("C"))
    pos[cap] = (202.8, 157.0, upright(cap, "V_BUS"))
    rest = [r for r in rest if r not in pos]
    taken += [bbox_at(fps[r], *pos[r]) for r in pos if r.startswith(("R3", "R4", "R5", "C7"))]
    placed = {r for g in groups.values() for r in g}
    groups[(156.0, 153.5, 200.0, 165.0)] = [r for r in rest if r not in placed]
    for zone, refs in groups.items():
        pack(fps, refs, zone, taken, pos)
    P.NAME, P.HERE, P.W, P.H, P.POS = "power-stage", HERE, W, H, pos
    P.HOLES, P.HOLE_FP, P.HOLE_FIRST = HOLES, ("MountingHole", "MountingHole_4.3mm_M4"), 2
    P.LOCAL_LIBS = libs
    P.UNCONNECTED_NETS = True
    sys.argv = [sys.argv[0], "--footprints", str(fpdir), "--cli", cli]
    try:
        P.main()
    finally:
        geo = json.loads((HERE / "geometry.json").read_text())
        under = [c["ref"] for c in geo["courtyards"] if overlaps((c["x0"], c["y0"], c["x1"], c["y1"]), HEATSINK, gap=0)]
        geo["heatsink"] = dict(zip(("x0", "y0", "x1", "y1"), HEATSINK))
        # copper keep-outs for the router and for KiCad's rule areas (build_pcb.py): the earthed heatsink with its creepage
        # band, and a circle round each mounting screw (the router takes the circle's square)
        geo["keepouts"] = geo.get("keepouts", []) + [dict(ref="heatsink", x0=band[0], y0=0.0, x1=band[2], y1=band[3])] + \
            [dict(ref=f"H{i + 2}", x0=x - HOLE_KEEP, y0=y - HOLE_KEEP, x1=x + HOLE_KEEP, y1=y + HOLE_KEEP, r=HOLE_KEEP, cx=x, cy=y)
             for i, (x, y) in enumerate(HOLES)]
        cu = [c for c in geo["pads"] if c["net"] and c["net"] != hvrules.PE]  # earth copper may touch the earthed metal
        bad_hole = [c["ref"] for c in cu if any(math.hypot(c["x"] - x, c["y"] - y) < HOLE_KEEP + max(c["w"], c["h"]) / 2 for x, y in HOLES)]
        bad_band = sorted({c["ref"] for c in cu if c["x"] + c["w"] / 2 > band[0] and c["x"] - c["w"] / 2 < band[2] and c["y"] - c["h"] / 2 < band[3]})
        under += [f"{r} (screw keep-out)" for r in bad_hole] + [f"{r} (heatsink {HS_GAP} mm band)" for r in bad_band]
        (HERE / "geometry.json").write_text(json.dumps(geo, indent=0))
        print(f"heatsink keep-out x {HEATSINK[0]:.0f}-{HEATSINK[2]:.0f} mm, depth {HS_D:.0f} mm: " + (f"PARTS UNDER IT: {under}" if under else "clear"))
        if under:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
