"""Finishes the board: adds the routed tracks and vias (routes.json) to the placed board, pours BUS- on both layers,
writes KiCad design rules from hvrules.py, fills the zones and saves aux-flyback.kicad_pcb. Run with KiCad's Python:

  <KiCad.app>/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 build_pcb.py
"""
import json
from pathlib import Path

import pcbnew

from hvrules import HV_NETS, OWN_PIN_EXCEPTIONS, clearance, delta_v

HERE = Path(__file__).resolve().parent
NAME = "aux-flyback"
POUR_NET = "BUS-"


def mm(g, x, y):
    return pcbnew.VECTOR2I_MM(g["ox"] + x, g["oy"] + y)


def write_rules(nets):
    """One clearance rule per pair of nets that needs more than the minimum, plus the reviewed own-pin exceptions."""
    out = ["(version 1)", "", "# Written by build_pcb.py from hvrules.py: IPC-2221B B2 spacing for the working voltage between nets."]
    for i, a in enumerate(sorted(nets)):
        for b in sorted(nets)[i + 1:]:
            if a not in HV_NETS and b not in HV_NETS:
                continue
            c = clearance(a, b)
            if c <= 0.25:
                continue
            A, B = "/" + a, "/" + b  # KiCad's names for root-sheet nets
            out.append(f'(rule "{a} to {b} ({delta_v(a, b)} V)"\n  (condition "(A.NetName == \'{A}\' && B.NetName == \'{B}\') || '
                       f'(A.NetName == \'{B}\' && B.NetName == \'{A}\')")\n  (constraint clearance (min {c}mm)))')
    out += ["", "# Inside the courtyard of these parts the part's maker sets the pin spacing (reviewed, see hvrules.py):",
            "# their pads, and the first part of each track leaving a pad, may be closer than the table."]
    for ref, why in OWN_PIN_EXCEPTIONS.items():
        out.append(f'(rule "{ref} own pins"\n  # {why}\n  (condition "A.intersectsCourtyard(\'{ref}\') && B.intersectsCourtyard(\'{ref}\') && A.Type != \'Zone\' && B.Type != \'Zone\'")\n'
                   f'  (constraint clearance (min 1.0mm)))')
    (HERE / f"{NAME}.kicad_dru").write_text("\n".join(out) + "\n")


def main():
    pcbnew.KIID.SeedGenerator(3)  # fixed IDs: a rebuild of the same design writes the same file
    g = json.loads((HERE / "geometry.json").read_text())
    r = json.loads((HERE / "routes.json").read_text())
    if r["failed"]:
        raise SystemExit(f"routes.json has failed connections: {r['failed']}")
    board = pcbnew.LoadBoard(str(HERE / f"{NAME}.unrouted.kicad_pcb"))
    nets = {str(k).lstrip("/"): v for k, v in board.GetNetsByName().items() if str(k)}  # router names have no sheet prefix
    layer = {"F": pcbnew.F_Cu, "B": pcbnew.B_Cu}
    for t in r["tracks"]:
        tr = pcbnew.PCB_TRACK(board)
        tr.SetStart(mm(g, t["x0"], t["y0"]))
        tr.SetEnd(mm(g, t["x1"], t["y1"]))
        tr.SetWidth(pcbnew.FromMM(t["w"]))
        tr.SetLayer(layer[t["layer"]])
        tr.SetNet(nets[t["net"]])
        board.Add(tr)
    for v in r["vias"]:
        via = pcbnew.PCB_VIA(board)
        via.SetPosition(mm(g, v["x"], v["y"]))
        via.SetWidth(pcbnew.FromMM(r["via"]["d"]))
        via.SetDrill(pcbnew.FromMM(r["via"]["drill"]))
        via.SetNet(nets[v["net"]])
        board.Add(via)

    # BUS- pour on both layers, 0.5 mm in from the edge; HV clearances come from the rules file
    for L in (pcbnew.F_Cu, pcbnew.B_Cu):
        z = pcbnew.ZONE(board)
        z.SetLayer(L)
        z.SetNet(nets[POUR_NET])
        o = z.Outline()
        o.NewOutline()
        for x, y in ((0.5, 0.5), (g["w"] - 0.5, 0.5), (g["w"] - 0.5, g["h"] - 0.5), (0.5, g["h"] - 0.5)):
            o.Append(pcbnew.FromMM(g["ox"] + x), pcbnew.FromMM(g["oy"] + y))
        z.SetLocalClearance(pcbnew.FromMM(0.3))
        z.SetMinThickness(pcbnew.FromMM(0.3))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL)  # reliefs on through-hole pads (hand soldering), SMD pads solid
        z.SetThermalReliefGap(pcbnew.FromMM(0.4))
        z.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.5))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        z.SetZoneName(f"{POUR_NET} pour")
        board.Add(z)

    write_rules(nets.keys())
    ds = board.GetDesignSettings()
    ds.m_MinClearance = pcbnew.FromMM(0.2)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    out = HERE / f"{NAME}.kicad_pcb"
    pcbnew.SaveBoard(str(out), board)
    print(f"wrote {out.name}: {len(r['tracks'])} track segments, {len(r['vias'])} vias, 2 pours; rules in {NAME}.kicad_dru")


if __name__ == "__main__":
    main()
