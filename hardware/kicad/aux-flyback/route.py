"""Grid router for the auxiliary flyback board (two layers). Reads geometry.json, writes routes.json.

Clearances come from hvrules.py: the working voltage between each pair of nets, spaced by IPC-2221B table 6-1, B2
(the same table KiCad's DRC checks). Track widths are by class below. Pads of the net being routed are free space. Nets are routed in order (switching loop first),
each pad joined to the copper the net already has, by A* search with 45-degree moves and vias.
This is a draft router: KiCad's design rules check on the finished board is the judge.

  uv run --with numpy python route.py
"""
import heapq
import json
import math
import sys
from pathlib import Path

import numpy as np

from hvrules import clearance

HERE = Path(__file__).resolve().parent
G = 0.25  # grid, mm
MARGIN = 0.12  # added to every clearance, for the grid
VIA_D, VIA_DRILL = 0.9, 0.45
MAX_EXPAND = 600000  # search steps per connection before giving up (a board that reuses this router may raise it)
H_WEIGHT = 0.5  # weight of the straight-line distance in the search; 1.0 is still a lower bound and searches far less
CLASSES = {  # name: (clearance for the class, used only for display; track width mm; nets)
    "HV675": (3.4, 0.6, ["DRAIN", "CLAMP", "CLAMP_MID"]),
    "HV450": (2.5, 0.6, ["BUS+", "BUS_F", "ST1"]),
    "HV300": (1.25, 0.4, ["ST2"]),
    "POWER": (0.25, 1.0, ["BUS-", "SRC", "SEC", "+18V"]),
    "Default": (0.25, 0.3, []),
}
# switching loop and clamp first, then control; BUS- last (its pour on both layers finishes it)
ORDER = ["SRC", "DRAIN", "BUS_F", "CLAMP", "CLAMP_MID", "SEC", "+18V", "BUS+", "ST1", "ST2",
         "GATE", "GATE_DRV", "CS", "RTCT", "VREF", "VDD", "VDD_FEED", "FB", "COMP", "COMP_RC", "BUS-"]


def cls(net):
    for k, (c, w, nets) in CLASSES.items():
        if net in nets:
            return k
    return "Default"


def clr(net):
    return CLASSES[cls(net)][0]


def width(net):
    return CLASSES[cls(net)][1]


class Board:
    def __init__(self, geo):
        self.geo = geo
        self.nx, self.ny = int(round(geo["w"] / G)) + 1, int(round(geo["h"] / G)) + 1
        self.X, self.Y = np.meshgrid(np.arange(self.nx) * G, np.arange(self.ny) * G, indexing="xy")
        self.items = []  # copper: dict(kind, net, layers, geometry)
        for p in geo["pads"]:
            self.items.append(dict(kind="pad", net=p["net"], layers=p["layers"], p=p))
        self.tracks, self.vias = [], []

    # distance from grid points (within a window) to an item's copper edge (<= 0 inside)
    def dist(self, it, x0, x1, y0, y1):
        i0, i1 = max(int(x0 / G), 0), min(int(x1 / G) + 2, self.nx)
        j0, j1 = max(int(y0 / G), 0), min(int(y1 / G) + 2, self.ny)
        X, Y = self.X[j0:j1, i0:i1], self.Y[j0:j1, i0:i1]
        if it["kind"] == "pad":
            p = it["p"]
            dx, dy = X - p["x"], Y - p["y"]
            if p["shape"] == "circle":
                return (np.hypot(dx, dy) - p["w"] / 2), (j0, j1, i0, i1)
            r = math.radians(p["rot"])
            u = dx * math.cos(r) - dy * math.sin(r)
            v = dx * math.sin(r) + dy * math.cos(r)
            if p["shape"] == "oval":
                a, b = p["w"] / 2, p["h"] / 2
                rr = min(a, b)
                ax_, by_ = a - rr, b - rr
                qx, qy = np.maximum(np.abs(u) - ax_, 0), np.maximum(np.abs(v) - by_, 0)
                return np.hypot(qx, qy) - rr, (j0, j1, i0, i1)
            qx, qy = np.abs(u) - p["w"] / 2, np.abs(v) - p["h"] / 2
            out = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0))
            return np.where((qx <= 0) & (qy <= 0), np.maximum(qx, qy), out), (j0, j1, i0, i1)
        if it["kind"] == "track":
            t = it["t"]
            ax_, ay, bx, by = t["x0"], t["y0"], t["x1"], t["y1"]
            vx, vy = bx - ax_, by - ay
            L2 = vx * vx + vy * vy or 1e-12
            s = np.clip(((X - ax_) * vx + (Y - ay) * vy) / L2, 0, 1)
            return np.hypot(X - ax_ - s * vx, Y - ay - s * vy) - t["w"] / 2, (j0, j1, i0, i1)
        v = it["v"]
        return np.hypot(X - v["x"], Y - v["y"]) - VIA_D / 2, (j0, j1, i0, i1)

    def extent(self, it):
        if it["kind"] == "pad":
            p = it["p"]
            r = math.hypot(p["w"], p["h"]) / 2
            return p["x"] - r, p["x"] + r, p["y"] - r, p["y"] + r
        if it["kind"] == "track":
            t = it["t"]
            return min(t["x0"], t["x1"]) - t["w"], max(t["x0"], t["x1"]) + t["w"], min(t["y0"], t["y1"]) - t["w"], max(t["y0"], t["y1"]) + t["w"]
        v = it["v"]
        return v["x"] - VIA_D, v["x"] + VIA_D, v["y"] - VIA_D, v["y"] + VIA_D

    def masks(self, net):
        """Blocked grid points for a track centre (per layer) and for a via centre, for routing this net."""
        w = width(net)
        blk = {L: np.zeros((self.ny, self.nx), bool) for L in "FB"}
        vblk = np.zeros((self.ny, self.nx), bool)
        edge = 0.5 + w / 2
        for L in "FB":
            blk[L] |= (self.X < edge) | (self.X > self.geo["w"] - edge) | (self.Y < edge) | (self.Y > self.geo["h"] - edge)
        for k in self.geo.get("keepouts", []):  # no track edge inside a keep-out (T1: under the core)
            inside = (self.X > k["x0"] - w / 2) & (self.X < k["x1"] + w / 2) & (self.Y > k["y0"] - w / 2) & (self.Y < k["y1"] + w / 2)
            for L in "FB":
                blk[L] |= inside
        vblk |= blk["F"]
        for it in self.items:
            if it["net"] == net:
                continue
            cc = clearance(net, it["net"]) + MARGIN
            x0, x1, y0, y1 = self.extent(it)
            R = cc + max(w / 2, VIA_D / 2) + G
            d, (j0, j1, i0, i1) = self.dist(it, x0 - R, x1 + R, y0 - R, y1 + R)
            near_t = d < cc + w / 2
            near_v = d < cc + VIA_D / 2
            layers = it["layers"]
            for L in "FB":
                if L in layers:
                    blk[L][j0:j1, i0:i1] |= near_t
            vblk[j0:j1, i0:i1] |= near_v  # a via is on both layers
        # own pads are always passable (the track starts inside them)
        own = {L: np.zeros((self.ny, self.nx), bool) for L in "FB"}
        for it in self.items:
            if it["net"] == net and it["kind"] == "pad":
                x0, x1, y0, y1 = self.extent(it)
                d, (j0, j1, i0, i1) = self.dist(it, x0, x1, y0, y1)
                for L in it["layers"]:
                    own[L][j0:j1, i0:i1] |= d <= 0
        for L in "FB":
            blk[L] &= ~own[L]
        return blk, vblk, own

    def targets(self, net, connected):
        """Grid points on copper already belonging to the connected part of the net."""
        tg = {L: np.zeros((self.ny, self.nx), bool) for L in "FB"}
        for it in connected:
            x0, x1, y0, y1 = self.extent(it)
            d, (j0, j1, i0, i1) = self.dist(it, x0, x1, y0, y1)
            on = d <= 0.001
            for L in it["layers"]:
                tg[L][j0:j1, i0:i1] |= on
        return tg

    def route(self, net, src, connected, blk, vblk):
        tg = self.targets(net, connected)
        tpts = {L: np.argwhere(tg[L]) for L in "FB"}
        allt = np.vstack([tpts[L] for L in "FB" if len(tpts[L])])
        if not len(allt):
            return None
        ty, tx = allt[:, 0].mean(), allt[:, 1].mean()
        sx, sy = int(round(src["p"]["x"] / G)), int(round(src["p"]["y"] / G))
        starts = [(L, sx, sy) for L in src["layers"]]
        DIRS = [(1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1), (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)]
        VIA_COST = 30.0
        openh, g, prev = [], {}, {}
        for s in starts:
            g[s] = 0.0
            heapq.heappush(openh, (0.0, s, None))
        best = None
        n = 0
        while openh:
            f, s, d0 = heapq.heappop(openh)
            L, x, y = s
            gs = g[s]
            if tg[L][y, x] and n > 0 or (tg[L][y, x] and s not in starts):
                best = s
                break
            n += 1
            if n > MAX_EXPAND:
                break
            for dx, dy, c in DIRS:
                nx_, ny_ = x + dx, y + dy
                if not (0 <= nx_ < self.nx and 0 <= ny_ < self.ny) or blk[L][ny_, nx_]:
                    continue
                bend = 0.0 if d0 is None or d0 == (dx, dy) else 0.6
                t = (L, nx_, ny_)
                ng = gs + c + bend
                if ng < g.get(t, 1e18):
                    g[t] = ng
                    prev[t] = s
                    h = math.hypot(nx_ - tx, ny_ - ty) * H_WEIGHT
                    heapq.heappush(openh, (ng + h, t, (dx, dy)))
            O = "B" if L == "F" else "F"
            t = (O, x, y)
            if not vblk[y, x] and not blk[O][y, x]:
                ng = gs + VIA_COST
                if ng < g.get(t, 1e18):
                    g[t] = ng
                    prev[t] = s
                    heapq.heappush(openh, (ng, t, None))
        if best is None:
            return None
        path = [best]
        while path[-1] in prev:
            path.append(prev[path[-1]])
        return path[::-1]

    def commit(self, net, path):
        """Turns a grid path into straight segments and vias, and adds them as copper."""
        w = width(net)
        new = []
        seg_start = path[0]
        pdir = None
        for a, b in zip(path, path[1:]):
            if a[0] != b[0]:
                if a != seg_start:
                    new.append(self._track(net, seg_start, a, w))
                v = dict(net=net, x=a[1] * G, y=a[2] * G)
                self.vias.append(v)
                it = dict(kind="via", net=net, layers=["F", "B"], v=v)
                self.items.append(it)
                new.append(it)
                seg_start, pdir = b, None
                continue
            d = (b[1] - a[1], b[2] - a[2])
            if pdir is not None and d != pdir:
                new.append(self._track(net, seg_start, a, w))
                seg_start = a
            pdir = d
        if path[-1] != seg_start:
            new.append(self._track(net, seg_start, path[-1], w))
        return new

    def _track(self, net, a, b, w):
        t = dict(net=net, layer=a[0], x0=a[1] * G, y0=a[2] * G, x1=b[1] * G, y1=b[2] * G, w=w)
        self.tracks.append(t)
        it = dict(kind="track", net=net, layers=[a[0]], t=t)
        self.items.append(it)
        return it


def main():
    geo = json.loads((HERE / "geometry.json").read_text())
    B = Board(geo)
    nets = sorted({p["net"] for p in geo["pads"] if p["net"]}, key=lambda n: ORDER.index(n) if n in ORDER else 99)
    failed = []
    for net in nets:
        pads = [it for it in B.items if it["kind"] == "pad" and it["net"] == net]
        if len(pads) < 2:
            continue
        # join pads in nearest-first order, starting from the first pad
        connected = [pads[0]]
        rest = pads[1:]
        blk, vblk, own = B.masks(net)
        while rest:
            cx = np.mean([c["p"]["x"] for c in connected if c["kind"] == "pad"])
            cy = np.mean([c["p"]["y"] for c in connected if c["kind"] == "pad"])
            rest.sort(key=lambda p: min(math.hypot(p["p"]["x"] - c["p"]["x"], p["p"]["y"] - c["p"]["y"]) for c in connected if c["kind"] == "pad"))
            src = rest.pop(0)
            path = B.route(net, src, connected, blk, vblk)
            if path is None:
                failed.append(f"{net}: {src['p']['ref']}.{src['p']['num']}")
                print(f"  FAILED {net}: {src['p']['ref']}.{src['p']['num']}")
                continue
            connected += B.commit(net, path) + [src]
            blk, vblk, own = B.masks(net)  # own new tracks become passable, nothing else changes
        print(f"  {net}: {len(pads)} pads routed" if not any(f.startswith(net + ':') for f in failed) else f"  {net}: incomplete")
    (HERE / "routes.json").write_text(json.dumps(dict(tracks=B.tracks, vias=B.vias, failed=failed, via=dict(d=VIA_D, drill=VIA_DRILL), classes=CLASSES), indent=0))
    print(f"{len(B.tracks)} segments, {len(B.vias)} vias, {len(failed)} connections failed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
