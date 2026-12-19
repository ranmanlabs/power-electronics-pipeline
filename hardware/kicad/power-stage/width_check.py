"""Measures the copper width of each power net along its route on the finished board, against the width its current
needs (hvrules.REQUIRED_WIDTH: 2 oz outer copper, 20 C rise, IPC-2221). Run with KiCad's Python after build_pcb.py:

  <KiCad.app>/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 width_check.py

Every 1 mm along each routed segment of a power net, the copper of that net (track plus filled pour) is measured across
the route on each layer, and the two layers are added. Points inside the courtyard of a part the net connects to are
skipped: there the current is in the part's own pins. Writes out/width-check.md and prints one line per net.
Narrow points are review items, not build failures: the board is a draft.
"""
import json
import math
import sys
from pathlib import Path

import pcbnew

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hvrules as H  # noqa: E402

STEP, PROBE, MAXW = 1.0, 0.1, 20.0


def main():
    g = json.loads((HERE / "geometry.json").read_text())
    r = json.loads((HERE / "routes.json").read_text())
    board = pcbnew.LoadBoard(str(HERE / "power-stage.kicad_pcb"))
    ox, oy = g["ox"], g["oy"]
    pads_of = {}
    for p in g["pads"]:
        pads_of.setdefault(p["net"], set()).add(p["ref"])
    court = {c["ref"]: c for c in g["courtyards"]}
    fills = {}
    for z in board.Zones():
        if z.GetIsRuleArea():
            continue
        n = z.GetNetname().lstrip("/")
        for L in (pcbnew.F_Cu, pcbnew.B_Cu):
            if z.IsOnLayer(L) and z.HasFilledPolysForLayer(L):
                fills.setdefault((n, L), []).append(z.GetFilledPolysList(L))
    tracks = {}
    for t in r["tracks"]:
        tracks.setdefault((t["net"], pcbnew.F_Cu if t["layer"] == "F" else pcbnew.B_Cu), []).append(t)

    def on_cu(net, L, x, y):
        p = pcbnew.VECTOR2I_MM(ox + x, oy + y)
        if any(f.Contains(p) for f in fills.get((net, L), [])):
            return True
        for t in tracks.get((net, L), []):
            vx, vy = t["x1"] - t["x0"], t["y1"] - t["y0"]
            l2 = vx * vx + vy * vy or 1e-12
            s = max(0.0, min(1.0, ((x - t["x0"]) * vx + (y - t["y0"]) * vy) / l2))
            if math.hypot(x - t["x0"] - s * vx, y - t["y0"] - s * vy) <= t["w"] / 2:
                return True
        return False

    def across(net, L, x, y, nx, ny):
        if not on_cu(net, L, x, y):
            return 0.0
        w = 0.0
        for sgn in (1, -1):
            d = PROBE
            while d < MAXW / 2 and on_cu(net, L, x + sgn * nx * d, y + sgn * ny * d):
                d += PROBE
            w += d - PROBE / 2
        return w

    lines = ["# Power copper widths (draft board)", "",
             "Width of each power net's copper across its route, both layers added, against the width its rms current needs "
             "(2 oz outer copper, 20 °C rise, IPC-2221). Points inside the courtyard of a part the net connects to are skipped, "
             "and so are narrow taps to small pins of sensing and filter parts (they carry signal current; the router marks them).", "",
             "| Net | Current, A rms | Needed, mm | Narrowest, mm | Where (x, y mm) | Points checked | Points below |", "|---|---|---|---|---|---|---|"]
    short = 0
    for net in sorted(H.REQUIRED_WIDTH):
        need = H.REQUIRED_WIDTH[net]
        mine = [court[c] for c in pads_of.get(net, ()) if c in court]
        worst, where, n, below = 1e9, None, 0, 0
        for t in r["tracks"]:
            if t["net"] != net or t.get("tap"):  # taps to sensing and filter parts carry signal current
                continue
            dx, dy = t["x1"] - t["x0"], t["y1"] - t["y0"]
            L = math.hypot(dx, dy)
            if L < 1e-6:
                continue
            nx, ny = -dy / L, dx / L
            for k in range(int(L / STEP) + 1):
                x, y = t["x0"] + dx * k * STEP / L, t["y0"] + dy * k * STEP / L
                if any(c["x0"] <= x <= c["x1"] and c["y0"] <= y <= c["y1"] for c in mine):
                    continue
                w = across(net, pcbnew.F_Cu, x, y, nx, ny) + across(net, pcbnew.B_Cu, x, y, nx, ny)
                n += 1
                if w < need:
                    below += 1
                if w < worst:
                    worst, where = w, (x, y)
        if not n:
            lines.append(f"| {net} | {H.CURRENT[net]:.1f} | {need} | - | - | 0 | - |")
            continue
        flag = "" if worst >= need else " **short**"
        short += worst < need
        lines.append(f"| {net} | {H.CURRENT[net]:.1f} | {need} | {worst:.1f}{flag} | {where[0]:.0f}, {where[1]:.0f} | {n} | {below} |")
        print(f"  {net:8s} needs {need:4.1f} mm, narrowest {worst:4.1f} mm at ({where[0]:.0f}, {where[1]:.0f}); {below} of {n} points below")
    (HERE / "out").mkdir(exist_ok=True)
    (HERE / "out" / "width-check.md").write_text("\n".join(lines) + "\n")
    print(f"width check: {short} power nets narrower than needed somewhere (out/width-check.md)")


if __name__ == "__main__":
    main()
