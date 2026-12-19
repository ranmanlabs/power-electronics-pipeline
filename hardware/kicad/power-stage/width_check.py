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
             "and so are narrow taps to small pins of sensing and filter parts (they carry signal current; the router marks them). "
             "The copper joining a leg's two transistors carries one transistor's current; in the inverter and the line-frequency "
             "leg that is the node's rms / sqrt(2) (" + ", ".join(f"{n} {H.JOIN_WIDTH[n]} mm" for n in sorted(H.JOIN_WIDTH)) + "). "
             "Where a row lists a join, the tightest point is in one. \"Tightest\" is the point furthest below what it needs.", "",
             "| Net | Current, A rms | Needed, mm | Tightest, mm | Where (x, y mm) | Points checked | Points below |", "|---|---|---|---|---|---|---|"]
    short = 0
    joins = [q for q in r.get("pours", []) if q.get("join")]  # the copper joining a leg's two transistors (route.py)
    for net in sorted(H.REQUIRED_WIDTH):
        need = H.REQUIRED_WIDTH[net]
        mine = [court[c] for c in pads_of.get(net, ()) if c in court]
        worst, where, n, below, short_by, need_at = 1e9, None, 0, 0, -1e9, need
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
                here = need
                if net in H.JOIN_WIDTH and any(q["net"] == net and q["x0"] <= x <= q["x1"] and q["y0"] <= y <= q["y1"]
                                               for q in joins):
                    here = H.JOIN_WIDTH[net]  # one transistor's current
                n += 1
                if w < here:
                    below += 1
                if here - w > short_by:  # the point furthest below what it needs
                    short_by, worst, where, need_at = here - w, w, (x, y), here
        if not n:
            lines.append(f"| {net} | {H.CURRENT[net]:.1f} | {need} | - | - | 0 | - |")
            continue
        flag = "" if short_by <= 0 else " **short**"
        short += short_by > 0
        at = "" if need_at == need else f" (join: needs {need_at})"
        lines.append(f"| {net} | {H.CURRENT[net]:.1f} | {need} | {worst:.1f}{flag}{at} | {where[0]:.0f}, {where[1]:.0f} | {n} | {below} |")
        print(f"  {net:8s} needs {need_at:4.1f} mm, tightest {worst:4.1f} mm at ({where[0]:.0f}, {where[1]:.0f}); {below} of {n} points below")
    (HERE / "out").mkdir(exist_ok=True)
    (HERE / "out" / "width-check.md").write_text("\n".join(lines) + "\n")
    print(f"width check: {short} power nets narrower than needed somewhere (out/width-check.md)")


if __name__ == "__main__":
    main()
