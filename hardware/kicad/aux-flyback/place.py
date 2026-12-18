"""Builds the unrouted board from design.json: outline, footprints at their placement, nets. Run with KiCad's Python:

  <KiCad.app>/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 place.py --kicad <KiCad.app>/Contents

Writes aux-flyback.kicad_pcb (unrouted) and geometry.json (pads and outline, for route.py).
Placement is by function: mains input top left, the primary switching loop (C2, T1, Q1, R11) tight in the middle,
the clamp beside the drain, control at the bottom left away from the high-voltage nets, output on the right.
"""
import argparse
import json
import subprocess
import tempfile
from pathlib import Path

import pcbnew

from gen_sch import find, parse, unq

HERE = Path(__file__).resolve().parent
NAME = "aux-flyback"
W, H = 120.0, 80.0  # board size, mm
OX, OY = 50.0, 50.0  # board origin on the page

# (x, y, rotation degrees) relative to the board's top-left corner
POS = {
    "J1": (6.5, 10.0, 270), "RF1": (16.0, 4.5, 0), "C1": (46.0, 9.0, 0),
    "C2": (42.0, 18.0, 180), "T1": (50.0, 30.0, 0), "Q1": (32.0, 40.9, 90), "R11": (28.0, 24.5, 90),
    "D1": (45.0, 46.0, 180), "C10": (52.0, 46.0, 90), "R14": (58.0, 49.0, 0), "R13": (64.0, 55.0, 90),
    "R1": (12.0, 26.0, 90), "R2": (12.0, 33.5, 90), "R3": (12.0, 42.0, 90),
    "C3": (6.0, 62.0, 90), "C4": (12.0, 63.0, 90), "D4": (12.0, 70.0, 90), "R4": (20.0, 72.0, 0), "D3": (30.0, 72.0, 0),
    "U1": (22.0, 58.0, 0), "R5": (14.0, 50.0, 0), "C5": (8.0, 52.0, 90), "C6": (14.0, 53.5, 0),
    "R9": (30.0, 49.0, 90), "R10": (34.0, 50.0, 90), "R12": (30.0, 61.0, 0), "C9": (34.0, 64.0, 90),
    "R6": (40.0, 70.0, 0), "R7": (40.0, 74.0, 0), "R8": (24.0, 66.0, 0), "C7": (17.0, 76.0, 0), "C8": (30.0, 67.0, 0),
    "D2": (68.0, 35.0, 180), "C11": (78.0, 24.0, 0), "C12": (78.0, 46.0, 0), "R15": (95.0, 36.0, 90), "J2": (112.5, 30.0, 270),
    "TP1": (50.0, 76.0, 0), "TP2": (56.0, 76.0, 0), "TP3": (62.0, 76.0, 0), "TP4": (68.0, 76.0, 0), "TP5": (74.0, 76.0, 0),
}
HOLES = [(3.5, 76.5), (116.5, 3.5), (116.5, 76.5), (3.5, 40.0)]


def mm(x, y):
    return pcbnew.VECTOR2I_MM(OX + x, OY + y)


def placeholder_transformer(board):
    """T1 has no core yet: a 4-pin placeholder (pins 1, 2 primary on the left; 4, 3 secondary on the right)."""
    fp = pcbnew.FOOTPRINT(board)
    fp.SetFPID(pcbnew.LIB_ID(NAME, "T_placeholder_4pin"))
    for num, x, y in (("1", -7.5, -5.0), ("2", -7.5, 5.0), ("4", 7.5, -5.0), ("3", 7.5, 5.0)):
        pad = pcbnew.PAD(fp)
        pad.SetNumber(num)
        pad.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
        pad.SetShape(pcbnew.PADSTACK.ALL_LAYERS, pcbnew.PAD_SHAPE_CIRCLE)
        pad.SetSize(pcbnew.PADSTACK.ALL_LAYERS, pcbnew.VECTOR2I_MM(2.2, 2.2))
        pad.SetDrillSize(pcbnew.VECTOR2I_MM(1.1, 1.1))
        pad.SetLayerSet(pad.PTHMask())
        pad.SetFPRelativePosition(pcbnew.VECTOR2I_MM(x, y))
        fp.Add(pad)
    for layer, (a, b), wdt in ((pcbnew.F_CrtYd, (11.0, 9.0), 0.05), (pcbnew.F_SilkS, (10.5, 8.5), 0.12), (pcbnew.F_Fab, (10.0, 8.0), 0.1)):
        s = pcbnew.PCB_SHAPE(fp)
        s.SetShape(pcbnew.SHAPE_T_RECT)
        s.SetStart(pcbnew.VECTOR2I_MM(-a, -b))
        s.SetEnd(pcbnew.VECTOR2I_MM(a, b))
        s.SetLayer(layer)
        s.SetWidth(pcbnew.FromMM(wdt))
        fp.Add(s)
    t = pcbnew.PCB_TEXT(fp)
    t.SetText("PLACEHOLDER: core not chosen")
    t.SetLayer(pcbnew.F_Fab)
    t.SetFPRelativePosition(pcbnew.VECTOR2I_MM(0, 0))
    fp.Add(t)
    return fp


def schematic_netlist(cli):
    """KiCad's own netlist of the schematic: net names as KiCad gives them, each symbol's UUID and its fields,
    so the board is linked to the schematic exactly as 'Update PCB from schematic' would link it."""
    with tempfile.TemporaryDirectory() as t:
        out = Path(t) / "n.net"
        subprocess.run([cli, "sch", "export", "netlist", "--format", "kicadsexpr", "-o", str(out), str(HERE / f"{NAME}.kicad_sch")],
                       check=True, capture_output=True)
        net = parse(out.read_text())
    comps = {}
    for c in find(find(net, "components")[0], "comp"):
        ref = unq(find(c, "ref")[0][1])
        fields = {}
        for f in find(find(c, "fields")[0], "field") if find(c, "fields") else []:
            name = unq(find(f, "name")[0][1])
            if len(f) > 2 and name not in ("Footprint", "Datasheet", "Description"):
                fields[name] = unq(f[2])
        comps[ref] = dict(uuid=unq(find(c, "tstamps")[0][1]), fields=fields)
    pin_net = {}
    for n in find(find(net, "nets")[0], "net"):
        name = unq(find(n, "name")[0][1])
        for x in find(n, "node"):
            pin_net[(unq(find(x, "ref")[0][1]), unq(find(x, "pin")[0][1]))] = name
    return comps, pin_net


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kicad", required=True, help="KiCad.app/Contents (footprints and kicad-cli are found from it)")
    a = ap.parse_args()
    a.fp = str(Path(a.kicad) / "SharedSupport" / "footprints")
    d = json.loads((HERE / "design.json").read_text())
    comps, pin_net = schematic_netlist(str(Path(a.kicad) / "MacOS" / "kicad-cli"))
    board = pcbnew.BOARD()
    board.SetCopperLayerCount(2)
    nets = {}
    for n in sorted(set(pin_net.values())):
        if n.startswith("unconnected"):
            continue
        ni = pcbnew.NETINFO_ITEM(board, n)
        board.Add(ni)
        nets[n] = ni

    edge = pcbnew.PCB_SHAPE(board)
    edge.SetShape(pcbnew.SHAPE_T_RECT)
    edge.SetStart(mm(0, 0))
    edge.SetEnd(mm(W, H))
    edge.SetLayer(pcbnew.Edge_Cuts)
    edge.SetWidth(pcbnew.FromMM(0.1))
    board.Add(edge)

    for p in d["parts"]:
        ref = p["ref"]
        if p["footprint"]:
            lib, name = p["footprint"].split(":")
            fp = pcbnew.FootprintLoad(str(Path(a.fp) / f"{lib}.pretty"), name)
            fp.SetFPID(pcbnew.LIB_ID(lib, name))
        else:
            fp = placeholder_transformer(board)
        fp.SetReference(ref)
        fp.SetValue(p["value"])
        fp.SetPath(pcbnew.KIID_PATH("/" + comps[ref]["uuid"]))
        for k, v in comps[ref]["fields"].items():
            fp.SetField(k, v)
            fp.GetField(k).SetVisible(False)
            fp.GetField(k).SetLayer(pcbnew.F_Fab)
        x, y, rot = POS[ref]
        fp.SetPosition(mm(x, y))
        fp.SetOrientationDegrees(rot)
        board.Add(fp)
        for pad in fp.Pads():
            n = pin_net.get((ref, pad.GetNumber()))
            if n in nets:
                pad.SetNet(nets[n])
    for i, (x, y) in enumerate(HOLES):
        fp = pcbnew.FootprintLoad(str(Path(a.fp) / "MountingHole.pretty"), "MountingHole_3.2mm_M3")
        fp.SetFPID(pcbnew.LIB_ID("MountingHole", "MountingHole_3.2mm_M3"))
        fp.SetReference(f"H{i + 1}")
        fp.SetBoardOnly(True)
        fp.SetExcludedFromBOM(True)
        fp.SetPosition(mm(x, y))
        board.Add(fp)

    pcbnew.SaveBoard(str(HERE / f"{NAME}.unrouted.kicad_pcb"), board)

    # geometry for the router, in board-relative mm
    pads = []
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            pos = pad.GetPosition()
            sz = pad.GetSize(pcbnew.F_Cu)
            shape = {pcbnew.PAD_SHAPE_CIRCLE: "circle", pcbnew.PAD_SHAPE_OVAL: "oval"}.get(pad.GetShape(pcbnew.F_Cu), "rect")
            layers = [l for l, lid in (("F", pcbnew.F_Cu), ("B", pcbnew.B_Cu)) if pad.IsOnLayer(lid)]
            pads.append(dict(ref=fp.GetReference(), num=pad.GetNumber(), net=pad.GetNetname().lstrip("/") or None,
                             x=pcbnew.ToMM(pos.x) - OX, y=pcbnew.ToMM(pos.y) - OY, w=pcbnew.ToMM(sz.x), h=pcbnew.ToMM(sz.y),
                             rot=pad.GetOrientationDegrees(), shape=shape, layers=layers,
                             drill=pcbnew.ToMM(pad.GetDrillSize().x) if pad.GetDrillSize().x else 0))
    court = []
    for fp in board.GetFootprints():
        bb = fp.GetCourtyard(pcbnew.F_CrtYd).BBox() if fp.GetCourtyard(pcbnew.F_CrtYd).OutlineCount() else fp.GetBoundingBox(False)
        court.append(dict(ref=fp.GetReference(), x0=pcbnew.ToMM(bb.GetLeft()) - OX, y0=pcbnew.ToMM(bb.GetTop()) - OY,
                          x1=pcbnew.ToMM(bb.GetRight()) - OX, y1=pcbnew.ToMM(bb.GetBottom()) - OY))
    (HERE / "geometry.json").write_text(json.dumps(dict(w=W, h=H, ox=OX, oy=OY, pads=pads, courtyards=court), indent=0))
    # courtyard overlaps and board-edge checks, reported here so placement can be fixed before routing
    bad = 0
    for i, a_ in enumerate(court):
        if a_["x0"] < 0 or a_["y0"] < 0 or a_["x1"] > W or a_["y1"] > H:
            print(f"  off board: {a_['ref']} ({a_['x0']:.1f},{a_['y0']:.1f})-({a_['x1']:.1f},{a_['y1']:.1f})")
            bad += 1
        for b_ in court[i + 1:]:
            if a_["x0"] < b_["x1"] and b_["x0"] < a_["x1"] and a_["y0"] < b_["y1"] and b_["y0"] < a_["y1"]:
                print(f"  overlap: {a_['ref']} and {b_['ref']}")
                bad += 1
    print(f"Placed {len(court)} footprints, {len(pads)} pads; {bad} placement problems")
    if bad:
        raise SystemExit("placement: fix the positions in POS (above)")


if __name__ == "__main__":
    main()
