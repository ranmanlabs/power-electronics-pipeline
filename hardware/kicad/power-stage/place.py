"""Places the power board on the outline the workbench gives (study-power.json "mech"), with the aux board's placement
script (hardware/kicad/aux-flyback/place.py: footprints, nets from the schematic, courtyard and edge checks). Run with
KiCad's Python:  <KiCad.app>/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 place.py --kicad <KiCad.app>/Contents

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
import sys
from pathlib import Path

import pcbnew

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "aux-flyback"))
import place as P  # noqa: E402

study = json.loads((HERE / "study-power.json").read_text())
mech = study["mech"]
W, H = float(mech["board_mm"]["L"]), float(mech["board_mm"]["W"])
assert (mech["edges"]["inlet"], mech["edges"]["coil"], mech["edges"]["heatsink"]) == ("left", "right", "top"), "layout written for inlet left, coil right, heatsink top"
HS_L, HS_D = mech["heatsink_mm"]["L"], mech["heatsink_mm"]["D"]
HS_X0 = W - 25.0 - HS_L          # the heatsink sits towards the coil end, so the inverter switches are nearest the coil
HEATSINK = (HS_X0, 0.0, HS_X0 + HS_L, HS_D)
ROW_Y = HS_D + 6.0               # TO-247 lead row: the tab against the heatsink face
PITCH = HS_L / 8.0               # eight switches along the heatsink

ORDER = ["Q5", "Q6", "Q1", "Q2", "Q3", "Q4", "Q20", "Q21"]  # line leg, PFC A, PFC B, inverter (nearest the coil)
LEGS = {"SLOW": ("Q5", "Q6", "U3", "PFC line-frequency leg"), "PFCA": ("Q1", "Q2", "U1", "PFC phase A fast leg"),
        "PFCB": ("Q3", "Q4", "U2", "PFC phase B fast leg"), "INV": ("Q20", "Q21", "U4", "inverter half bridge")}

BIG = {
    # mains input and EMI filter, left column (x, y, rotation)
    "J1": (7.0, 150.0, 90), "F1": (16.0, 172.0, 0), "CX1": (20.0, 160.0, 0), "RV1": (58.0, 172.0, 0),
    "L1": (34.0, 128.0, 0), "L2": (34.0, 85.0, 0), "L3": (34.0, 40.0, 0),
    "CX2": (10.0, 9.0, 0), "CY1": (44.0, 8.0, 0), "CY2": (57.0, 8.0, 0), "CY3": (57.0, 66.0, 0), "CY4": (57.0, 75.0, 0),
    "K1": (61.0, 92.0, 0), "RT1": (61.0, 125.0, 0), "H1": (69.5, 17.0, 0),
    # PFC inductors, sensors, bulk block, film capacitors
    "L10": (108.0, 104.0, 0), "L11": (108.0, 153.0, 0), "U5": (79.0, 100.0, 90), "U6": (79.0, 150.0, 90),
    "C10": (146.0, 103.0, 0), "C11": (146.0, 136.0, 0), "C12": (178.0, 103.0, 0), "C13": (178.0, 136.0, 0),
    "C14": (138.0, 82.0, 0), "C15": (168.0, 82.0, 0),
    # inverter: DC link under its switches, resonant pair, coil lugs, coil current sensor
    "C30": (217.0, 84.0, 270), "C31": (238.0, 84.0, 270), "C20": (215.0, 128.0, 270), "C21": (232.0, 128.0, 270),
    "J20": (244.0, 140.0, 0), "J21": (244.0, 158.0, 0), "U7": (230.0, 174.0, 0),
    # connectors to the other boards
    "J3": (140.0, 158.0, 0), "J4": (162.0, 172.5, 0), "J5": (194.0, 158.0, 270), "J6": (175.0, 176.0, 0),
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


def pack(fps, refs, zone, taken, pos):
    """Places refs left to right, row by row, inside zone (x0, y0, x1, y1), avoiding everything already taken."""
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
                    if b[2] <= x1 and b[3] <= y1 and not any(overlaps(b, t) for t in taken):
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
    kicad = sys.argv[sys.argv.index("--kicad") + 1]
    fpdir = Path(kicad) / "SharedSupport" / "footprints"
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
    for name, (qh, ql, u, what) in LEGS.items():
        i = ORDER.index(qh)
        pos[u] = ((leg_x(i) + leg_x(i + 1)) / 2 + 5.45, ROW_Y + 13.0, 0)
    taken = [bbox_at(fps[r], *pos[r]) for r in pos] + [HEATSINK] + [(x - 5.0, y - 5.0, x + 5.0, y + 5.0) for x, y in HOLES]

    def nets_of(ref):
        return {n for n, conns in d["nets"].items() for r, _ in conns if r == ref}

    small = [r for r in parts if r not in pos]
    groups = {}
    for name, (qh, ql, u, what) in LEGS.items():
        i = ORDER.index(qh)
        zone = (leg_x(i) - 3.0, ROW_Y + 5.0, leg_x(i) + 2 * PITCH - 3.5, ROW_Y + 30.0)
        groups[zone] = [r for r in small if parts[r]["basis"].startswith(what) or nets_of(r) & {f"HO_{name}", f"LO_{name}", f"DT_{name}", f"BST_{name}", f"BR_{name}", f"G_{qh}", f"G_{ql}"}]
    rest = [r for r in small if not any(r in g for g in groups.values())]
    by = lambda pred: [r for r in rest if pred(r)]
    groups[(56.0, 133.0, 76.0, 150.0)] = by(lambda r: nets_of(r) & {"RLY_A1", "RLY_DRV", "RLY_G", "RLY_EN"})
    groups[(56.0, 150.0, 76.0, 166.0)] = by(lambda r: nets_of(r) & {"XDIS"})
    groups[(73.0, 106.0, 84.0, 143.0)] = by(lambda r: nets_of(r) & {"U5_F", "U6_F"} or "ACS724 supply" in parts[r]["basis"])
    groups[(200.0, 160.0, 224.0, 180.0)] = by(lambda r: nets_of(r) & {"VOC", "OC_FLT"} or "ACS732 supply" in parts[r]["basis"])
    placed = {r for g in groups.values() for r in g}
    groups[(182.0, 166.0, 206.0, 180.0)] = [r for r in rest if r not in placed and nets_of(r) & {"V_BUS", "V_BUS_1", "V_BUS_2", "V_BUS_3", "BLEED"}]
    placed = {r for g in groups.values() for r in g}
    groups[(56.0, 22.0, 76.0, 62.0)] = [r for r in rest if r not in placed and nets_of(r) & {f"V_AC{s}{k}" for s in "LN" for k in ("", "_1", "_2", "_3")}]
    placed = {r for g in groups.values() for r in g}
    groups[(227.0, 12.0, 246.0, 78.0)] = [r for r in rest if r not in placed]
    for zone, refs in groups.items():
        pack(fps, refs, zone, taken, pos)
    P.NAME, P.HERE, P.W, P.H, P.POS = "power-stage", HERE, W, H, pos
    P.HOLES, P.HOLE_FP, P.HOLE_FIRST = HOLES, ("MountingHole", "MountingHole_4.3mm_M4"), 2
    P.LOCAL_LIBS = libs
    sys.argv = [sys.argv[0], "--kicad", kicad]
    try:
        P.main()
    finally:
        geo = json.loads((HERE / "geometry.json").read_text())
        under = [c["ref"] for c in geo["courtyards"] if overlaps((c["x0"], c["y0"], c["x1"], c["y1"]), HEATSINK, gap=0)]
        geo["heatsink"] = dict(zip(("x0", "y0", "x1", "y1"), HEATSINK))
        (HERE / "geometry.json").write_text(json.dumps(geo, indent=0))
        print(f"heatsink keep-out x {HEATSINK[0]:.0f}-{HEATSINK[2]:.0f} mm, depth {HS_D:.0f} mm: " + (f"PARTS UNDER IT: {under}" if under else "clear"))
        if under:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
