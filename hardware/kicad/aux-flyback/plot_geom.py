"""Draws geometry.json (and routes.json if present) for a quick review of placement and routing."""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as P
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
g = json.loads((HERE / "geometry.json").read_text())
HV = {"DRAIN": "#d62728", "CLAMP": "#d62728", "CLAMP_MID": "#d62728", "BUS+": "#ff7f0e", "BUS_F": "#ff7f0e", "ST1": "#ff7f0e", "ST2": "#bcbd22"}
fig, ax = plt.subplots(figsize=(16, 11))
ax.add_patch(P.Rectangle((0, 0), g["w"], g["h"], fill=False, lw=1.5))
for c in g["courtyards"]:
    ax.add_patch(P.Rectangle((c["x0"], c["y0"]), c["x1"] - c["x0"], c["y1"] - c["y0"], fill=False, ec="#999", lw=0.6))
    ax.text(c["x0"], c["y0"] - 0.3, c["ref"], fontsize=7, color="#333")
for k in g.get("keepouts", []):
    ax.add_patch(P.Rectangle((k["x0"], k["y0"]), k["x1"] - k["x0"], k["y1"] - k["y0"], fill=True, fc="#f4cccc", ec="#c00", lw=0.5, hatch="//", alpha=0.5))
rp = HERE / "routes.json"
if rp.exists() and "--no-routes" not in sys.argv:
    r = json.loads(rp.read_text())
    for t in r["tracks"]:
        ax.plot([t["x0"], t["x1"]], [t["y0"], t["y1"]], color=HV.get(t["net"], "#1f77b4" if t["layer"] == "F" else "#2ca02c"),
                lw=max(t["w"] * 3, 0.8), alpha=0.8 if t["layer"] == "F" else 0.5, solid_capstyle="round")
    for v in r["vias"]:
        ax.add_patch(P.Circle((v["x"], v["y"]), 0.4, color="k"))
for p in g["pads"]:
    col = HV.get(p["net"], "#555" if p["net"] else "#ccc")
    if p["shape"] == "circle":
        ax.add_patch(P.Circle((p["x"], p["y"]), p["w"] / 2, color=col, alpha=0.7))
    else:
        import math
        rot = math.radians(p["rot"])
        w, h = (p["w"], p["h"]) if abs(math.sin(rot)) < 0.5 else (p["h"], p["w"])
        ax.add_patch(P.Rectangle((p["x"] - w / 2, p["y"] - h / 2), w, h, color=col, alpha=0.7))
    if p["net"]:
        ax.text(p["x"], p["y"], p["net"], fontsize=4.5, ha="center", va="center", color="k")
ax.set_xlim(-2, g["w"] + 2)
ax.set_ylim(g["h"] + 2, -2)
ax.set_aspect("equal")
ax.grid(True, lw=0.2)
out = HERE / (sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "layout-preview.png")
fig.savefig(out, dpi=110, bbox_inches="tight")
print("wrote", out.name)
