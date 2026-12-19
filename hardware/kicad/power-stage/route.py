"""Routes the power board's connections (two layers) with the aux board's grid router, then build_pcb.py widens the power
nets with copper pours along those routes. Reads geometry.json, writes routes.json.

  uv run --no-project --with numpy python route.py

- Clearances come from this board's hvrules.py (working voltage between each pair of nets; earth distances).
- Every connection gets a track wide enough to carry a signal, and power nets a core track (CORE below).
- The power current is carried by the pours that build_pcb.py lays along these tracks on both layers. Their width is
  checked against the current by width_check.py.
- Connections from small surface-mount pads (driver, sensor and resistor pins) are routed with a narrow track, because
  a wide track cannot leave a 0.6 mm pin. The pour then widens the copper as far as the clearances allow.
- BUS+ and BUS- are solid planes on the two inner layers (build_pcb.py): their through-hole pads join the planes
  directly, and each of their surface-mount pads gets a short track to its own via into the plane (FANOUT).
- The other nets are routed in order: the high-current paths first, the gate drive next, the control signals last.
"""
import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # this board's hvrules: the aux router imports "hvrules" and must get this one
import hvrules as H  # noqa: E402
_spec = importlib.util.spec_from_file_location("aux_route", HERE.parent / "aux-flyback" / "route.py")
R = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R)
assert R.clearance is H.clearance, "the router must use this board's clearance table"
R.MAX_EXPAND = 4_000_000
R.H_WEIGHT = 1.0  # the long runs to J5 cross the whole board: a full-weight estimate (still a lower bound) reaches them  # long runs across this board need a deeper search than the aux board's
# Unconnected pins (no net) carry no voltage of their own: like KiCad's DRC, keep only the minimum from them. The relay's
# normally-closed contact is the exception: inside the relay it is joined to the common contact (mains) when the relay
# is off, so it is given the common contact's voltage (as net "K1_NC", hvrules.RANGE).
def _unused(n):
    return not n or n.startswith("unconnected")


R.clearance = lambda a, b: H.MIN_CLEARANCE if (_unused(a) or _unused(b)) else H.clearance(a, b)
NC_LIVE = {("K1", "12"): "K1_NC"}
# Areas only small signal tracks may cross: the mains-sensing divider block, which a wide power track would split
SIGNAL_ONLY = [(56.5, 24.5, 69.5, 56.0)]
# ...and no mains track of any width below the top (tap) row of the dividers, so a tap cannot cut across a chain
NO_MAINS = [(56.5, 30.6, 69.5, 56.0)]
MAINS_NETS = set(H.MAINS + H.LINE)
VIA_KEEP = 0.8  # a via's radius and clearance: how far outside a stub another net's via centre must stay
STUB = 2.6  # mm reserved straight out from each signal pin of an IC, so another net's track cannot seal the pin in
_stubs = []
KEEPOUT_MARGIN = 0.5  # the router keeps vias (0.45 mm radius) as well as tracks out of the keep-outs


POWER = [n for n in H.REQUIRED_WIDTH if n not in H.PLANES]
# Tracks: the 12 A nets at their full needed width (3.03 mm, rounded up to the grid); the 19.4 A nets at 2.5 mm, the pour
# making up the rest (5.9 mm would not pass between the parts); the 6 A phase nets at 1.5 mm (1.17 needed)
CORE = {**{n: (3.25 if H.REQUIRED_WIDTH[n] <= 3.25 else 2.5) for n in POWER},
        **{n: 1.5 for n in ("LA_IN", "LB_IN", "SW_A", "SW_B")}, **{n: 0.6 for n in H.PLANES}}
FALLBACK = 2.0  # where full width does not fit, a power path may narrow to this, never further (the pour widens it)
GATE = [n for n in ("G_Q1", "G_Q2", "G_Q3", "G_Q4", "G_Q5", "G_Q6", "G_Q20", "G_Q21")] + \
       [f"{k}_{leg}" for leg in ("PFCA", "PFCB", "SLOW", "INV") for k in ("HO", "LO", "BST", "BR")]
WIDTH = {**CORE, **{n: 0.5 for n in GATE}, "V18": 0.6, "V5": 0.5}
NARROW = 0.5      # from a surface-mount pin
SIGNAL = 0.3
R.CLASSES = {"Power": (2.5, 2.0, [n for n in CORE if CORE[n] >= 2.0]), "Phase": (2.5, 1.5, ["LA_IN", "LB_IN", "SW_A", "SW_B"]),
             "Gate": (0.25, 0.5, GATE), "Supply": (0.25, 0.6, ["V18", "V5"]), "Default": (0.25, SIGNAL, [])}
ORDER = ["HB_SW", "COIL_B", "RES_MID", "BUS+", "SW_A", "SW_B", "AC_N", "AC_L", "LA_IN", "LB_IN",
         "L_IN", "N_IN", "L_F", "L_D", "N_D", "L_C", "PE"] + GATE + ["V18", "V5"]
LAST = []
PLANE = H.PLANES                 # net: inner layer
FANOUT = 6.0                     # mm: furthest a plane via may sit from its pad
_w = {"w": SIGNAL}
R.width = lambda net: _w["w"]  # the router reads the width of the connection being routed
CORE_R = 0.3  # mm: round its own pad's centre a track may always start or end


def board_masks(self, net):
    """The aux router's masks (Board.masks), with one change: a net's own pad is passable only where the track would
    keep its clearance to other copper, or right at the pad's centre. (The aux router lets a track centre go anywhere
    on its own pad, so a track wider than the pad, starting at the pad's edge, reached into a neighbour's clearance.)"""
    w = R.width(net)
    G = R.G
    blk = {L: np.zeros((self.ny, self.nx), bool) for L in "FB"}
    vblk = np.zeros((self.ny, self.nx), bool)
    edge = 0.5 + w / 2
    for L in "FB":
        blk[L] |= (self.X < edge) | (self.X > self.geo["w"] - edge) | (self.Y < edge) | (self.Y > self.geo["h"] - edge)
    for k in self.geo.get("keepouts", []):
        inside = (self.X > k["x0"] - w / 2) & (self.X < k["x1"] + w / 2) & (self.Y > k["y0"] - w / 2) & (self.Y < k["y1"] + w / 2)
        for L in "FB":
            blk[L] |= inside
    vblk |= blk["F"]
    for it in self.items:
        if it["net"] == net:
            continue
        cc = R.clearance(net, it["net"]) + R.MARGIN
        x0, x1, y0, y1 = self.extent(it)
        Rr = cc + max(w / 2, R.VIA_D / 2) + G
        d, (j0, j1, i0, i1) = self.dist(it, x0 - Rr, x1 + Rr, y0 - Rr, y1 + Rr)
        near_t = d < cc + w / 2
        near_v = d < cc + R.VIA_D / 2
        for L in "FB":
            if L in it["layers"]:
                blk[L][j0:j1, i0:i1] |= near_t
        vblk[j0:j1, i0:i1] |= near_v
    own = {L: np.zeros((self.ny, self.nx), bool) for L in "FB"}
    core = {L: np.zeros((self.ny, self.nx), bool) for L in "FB"}
    for it in self.items:
        if it["net"] == net and it["kind"] == "pad":
            x0, x1, y0, y1 = self.extent(it)
            d, (j0, j1, i0, i1) = self.dist(it, x0, x1, y0, y1)
            p = it["p"]
            if not p["drill"] and w > max(p["w"], p["h"]) + 0.01:  # a small pin never carries a wider track through it
                continue
            c = np.hypot(self.X[j0:j1, i0:i1] - it["p"]["x"], self.Y[j0:j1, i0:i1] - it["p"]["y"]) <= CORE_R
            for L in it["layers"]:
                own[L][j0:j1, i0:i1] |= d <= 0
                core[L][j0:j1, i0:i1] |= c
    for L in "FB":
        blk[L] &= ~core[L]
    return blk, vblk, own


R.Board.masks = board_masks


# Each leg's switch node is joined under the low-side gate pin on the bottom layer: the top layer of that strip (gate pin
# down to its two resistors) belongs to the gate and pull-down tracks. Filled in main().
LEG_NODES = {"Q1": ("Q2", "SW_A"), "Q3": ("Q4", "SW_B"), "Q5": ("Q6", "AC_N"), "Q20": ("Q21", "HB_SW")}
GATE_STRIPS = []
LANE_DEPTH = 9.5  # mm below the switch pads' lower edge: room for the join track and a via's clearance below it
LANE_POUR = 11.5  # mm: the join's bottom-layer pour reaches this far down, as far as other copper allows
LEG_TOP = 58.0  # mm: the drivers' top pin row is just below; the leg parts above it fan out first (route_all)
JOIN_LANES = []  # (node net, area): the bottom-layer lane joining a leg's two transistors, kept for that net. Filled in main().


def join_lanes(geo):
    out = []
    for hi, (lo, node) in LEG_NODES.items():
        a = [p for p in geo["pads"] if p["ref"] in (hi, lo) and p["net"] == node]
        xs, y = [p["x"] for p in a], max(p["y"] + p["h"] / 2 for p in a)
        out.append((node, (min(xs) - 1.0, y - 0.5, max(xs) + 1.0, y + LANE_DEPTH)))
    return out


def gate_strips(geo):
    out = []
    for hi, (lo, node) in LEG_NODES.items():
        g = [p for p in geo["pads"] if p["ref"] == lo and p["num"] == "1"][0]
        rs = [p for p in geo["pads"] if p["net"] == g["net"] and p["ref"] != lo]
        xs = [g["x"]] + [p["x"] for p in rs]
        ys = [p["y"] for p in rs]
        out.append((node, "F", (min(xs) - 1.6, g["y"] + 2.0, max(xs) + 1.6, max(ys) + 1.5)))
    return out


CARRIERS = {"U7"}  # parts whose small pins carry a power net's full current (the coil current sensor's primary)
POUR_EXT = 5.0     # each carrier pin group gets a copper pour this far out from its pins; the power track joins the pour


def carrier_pours(geo):
    """A rectangle of copper over each group of a carrier's pins on one power net, reaching POUR_EXT mm outwards. Added to
    the router as one wide pad (so the power track joins it at full width) and to the board as a pour."""
    out = []
    for ref in sorted(CARRIERS):
        ps = [p for p in geo["pads"] if p["ref"] == ref]
        cx = sum(p["x"] for p in ps) / len(ps)
        for net in sorted({p["net"] for p in ps if p["net"] in H.REQUIRED_WIDTH and p["net"] not in PLANE}):
            grp = [p for p in ps if p["net"] == net]
            sgn = 1 if grp[0]["x"] > cx else -1
            half = max(max(p["w"], p["h"]) for p in grp) / 2
            xs = [p["x"] - sgn * half for p in grp] + [p["x"] + sgn * (half + POUR_EXT) for p in grp]
            ys = [p["y"] - min(p["w"], p["h"]) / 2 for p in grp] + [p["y"] + min(p["w"], p["h"]) / 2 for p in grp]
            out.append(dict(ref=ref, net=net, x0=min(xs), y0=min(ys), x1=max(xs), y1=max(ys)))
    return out


def is_tap(net, pad):
    """A narrow branch to a small pin of a part that only senses or filters the net: it carries signal current."""
    p = pad["p"]
    small = not p["drill"] and min(p["w"], p["h"]) < 2.0  # (a through-hole power pin narrowed only by its neighbours is not)
    return small and WIDTH.get(net, SIGNAL) > NARROW and p["ref"] not in CARRIERS


_room = {}  # (ref, pin): widest track (mm) that fits centred on that pad, clear of other nets' pads (set in main)


def pad_room(geo):
    """For each through-hole pad: twice the distance from its centre to the nearest other-net pad's edge, less the
    clearance between the two nets, rounded down to the grid. A track leaving the pad is never wider."""
    out = {}
    pads = [p for p in geo["pads"] if p["net"]]
    for p in pads:
        if not p["drill"]:
            continue
        best = 1e9
        for q in pads:
            if q["net"] == p["net"] or abs(q["x"] - p["x"]) > 12 or abs(q["y"] - p["y"]) > 12:
                continue
            if q["shape"] == "circle":
                gap = math.hypot(q["x"] - p["x"], q["y"] - p["y"]) - q["w"] / 2
            else:  # the pad's rectangle (turned by a multiple of 90 degrees)
                hx, hy = (q["w"] / 2, q["h"] / 2) if round(q["rot"]) % 180 == 0 else (q["h"] / 2, q["w"] / 2)
                gap = math.hypot(max(abs(q["x"] - p["x"]) - hx, 0), max(abs(q["y"] - p["y"]) - hy, 0))
            best = min(best, gap - R.clearance(p["net"], q["net"]) - R.MARGIN)
        out[(p["ref"], p["num"])] = math.floor(2 * best / (2 * R.G)) * 2 * R.G
    return out


def pad_width(net, pad):
    w = WIDTH.get(net, SIGNAL)
    p = pad["p"]
    if not p["drill"] and min(p["w"], p["h"]) < 2.0:  # surface-mount pins: the pour widens the copper beyond them
        w = min(w, NARROW)
    room = _room.get((p["ref"], p["num"]))
    if room is not None and room < w:  # a through-hole pin with close neighbours: as wide as fits (never below NARROW)
        w = max(room, NARROW)
    return w


def fanout(B, net, pad):
    """A short track from a surface-mount pad to a new via into the net's inner plane. Returns False if no room."""
    _w["w"] = pad_width(net, pad)
    blk, vblk, own = B.masks(net)
    for lnet, (lx0, ly0, lx1, ly1) in JOIN_LANES:  # never in a leg's join lane
        lane = (B.X > lx0) & (B.X < lx1) & (B.Y > ly0) & (B.Y < ly1)
        blk["B"] |= lane & ~own["B"]
        vblk |= lane
    for sx0, sy0, sx1, sy1, snet, layer in _stubs:  # nor in another IC pin's escape stub
        if snet != net:
            blk[layer] |= (B.X > sx0) & (B.X < sx1) & (B.Y > sy0) & (B.Y < sy1) & ~own[layer]
            vblk |= (B.X > sx0 - VIA_KEEP) & (B.X < sx1 + VIA_KEEP) & (B.Y > sy0 - VIA_KEEP) & (B.Y < sy1 + VIA_KEEP)
    G = R.G
    px, py = pad["p"]["x"], pad["p"]["y"]
    n = int(FANOUT / G)
    cands = []
    for j in range(max(0, int(py / G) - n), min(B.ny, int(py / G) + n + 1)):
        for i in range(max(0, int(px / G) - n), min(B.nx, int(px / G) + n + 1)):
            d = math.hypot(i * G - px, j * G - py)
            if d <= FANOUT and not vblk[j, i] and not own["F"][j, i] and not own["B"][j, i]:
                cands.append((d, i, j))
    for d, i, j in sorted(cands)[:40]:
        v = dict(net=net, x=i * G, y=j * G)
        it = dict(kind="via", net=net, layers=["F", "B"], v=v)
        path = B.route(net, pad, [it], blk, vblk)
        if path is None:
            continue
        B.vias.append(v)
        B.items.append(it)
        for t in B.commit(net, path):  # a small part's return current: the width check skips it like a tap
            if t["kind"] == "track":
                t["t"]["tap"] = True
        return True
    # no room for a via of its own: a short track to copper that already reaches the plane (a via or a through-hole pad)
    plane = [it for it in B.items if it["net"] == net and (it["kind"] == "via" or (it["kind"] == "pad" and it["p"].get("drill")
                                                                                and not it["p"]["ref"].startswith("H")))
             and math.hypot((it["v"] if it["kind"] == "via" else it["p"])["x"] - px,
                            (it["v"] if it["kind"] == "via" else it["p"])["y"] - py) <= 2 * FANOUT]
    if plane:
        path = B.route(net, pad, plane, blk, vblk)
        if path is not None:
            for it in B.commit(net, path):  # a small part's return current: the width check skips it like a tap
                if it["kind"] == "track":
                    it["t"]["tap"] = True
            return True
    return False


# Areas kept for the nets of one part: the escape field round the control connector J5 (filled in from the geometry)
RESERVED = {"J5": (229.0, 0.5, 243.6, 82.0)}
# Between J5 and the drivers the inverter's switch node and the resonant nets keep to the top copper, so the control lines to
# J5 cross under them on the bottom layer (a wall on both layers boxed them in); net: (layer it may not use, area)
# (below y 58 only: under the switch row each leg's two transistors are joined past the gate pin between them, and that
# link must be free to use the bottom layer under the gate track)
NET_LAYER = {n: ("B", (196.0, 58.0, 250.0, 150.0)) for n in ("HB_SW", "COIL_B", "RES_MID")}
# ...and likewise the PFC switch nodes and the line nets in the driver band, so the signals that run along the drivers
# (the disable line, the PWM lines) cross under them
NET_LAYER.update({n: ("B", (70.0, 58.0, 230.0, 100.0)) for n in ("SW_A", "SW_B", "AC_L", "AC_N", "LA_IN", "LB_IN")})  # inside it each of J5's nets keeps to its own pin row (straight out sideways)
ROW = 1.0  # half-height of a pin row's lane, mm
_rows = {}
_reserved_nets = {}


def masks(B, net):
    blk, vblk, own = B.masks(net)
    for ref, (x0, y0, x1, y1) in RESERVED.items():
        inside = (B.X > x0) & (B.X < x1) & (B.Y > y0) & (B.Y < y1)
        if net in _reserved_nets[ref]:  # its own nets: only along their own pin rows, so none can ring round the others
            top = min(y for ys in _rows[ref].values() for y in ys)
            bottom = max(y for ys in _rows[ref].values() for y in ys)
            for y in _rows[ref].get(net, []):  # the end rows may also leave from the ends
                inside &= ~((B.Y > (y0 if y == top else y - ROW)) & (B.Y < (y1 if y == bottom else y + ROW)))
        for L in "FB":
            blk[L] |= inside & ~own[L]
        vblk |= inside
    for lnet, (lx0, ly0, lx1, ly1) in JOIN_LANES:
        if lnet != net:
            lane = (B.X > lx0) & (B.X < lx1) & (B.Y > ly0) & (B.Y < ly1)
            blk["B"] |= lane & ~own["B"]
            vblk |= lane
    for bnet, blayer, (bx0, by0, bx1, by1) in GATE_STRIPS:
        if bnet == net:
            blk[blayer] |= (B.X > bx0) & (B.X < bx1) & (B.Y > by0) & (B.Y < by1) & ~own[blayer]
    if net in NET_LAYER:
        layer, (x0, y0, x1, y1) = NET_LAYER[net]
        inside = (B.X > x0) & (B.X < x1) & (B.Y > y0) & (B.Y < y1)
        blk[layer] |= inside & ~own[layer]
        vblk |= inside
    for sx0, sy0, sx1, sy1, snet, layer in _stubs:
        if snet != net:
            blk[layer] |= (B.X > sx0) & (B.X < sx1) & (B.Y > sy0) & (B.Y < sy1) & ~own[layer]
    areas = (SIGNAL_ONLY if _w["w"] >= 1.5 else []) + (NO_MAINS if net in MAINS_NETS else [])
    if areas:  # full-width power and phase tracks go round the signal-only areas (narrow taps may enter)
        for x0, y0, x1, y1 in areas:
            inside = (B.X > x0) & (B.X < x1) & (B.Y > y0) & (B.Y < y1)
            for L in "FB":
                blk[L] |= inside & ~own[L]
            vblk |= inside
    return blk, vblk, own


def trapped(B, src, blk, vblk):
    """The area a failed connection can reach from its pin (both layers, through vias): where it is boxed in."""
    sx, sy = int(round(src["p"]["x"] / R.G)), int(round(src["p"]["y"] / R.G))
    free = {L: ~blk[L] for L in "FB"}
    reach = {L: np.zeros_like(free[L]) for L in "FB"}
    for L in src["layers"]:
        reach[L][sy, sx] = True
    for _ in range(4000):
        before = sum(int(r.sum()) for r in reach.values())
        for L in "FB":
            r = reach[L]
            g = r.copy()
            g[1:] |= r[:-1]; g[:-1] |= r[1:]; g[:, 1:] |= r[:, :-1]; g[:, :-1] |= r[:, 1:]
            reach[L] = g & free[L]
        via = (reach["F"] | reach["B"]) & ~vblk
        for L in "FB":
            reach[L] |= via & free[L]
        if sum(int(r.sum()) for r in reach.values()) == before:
            break
    area = reach["F"] | reach["B"]
    ys, xs = np.nonzero(area)
    return area, f"reaches x {xs.min() * R.G:.0f}-{xs.max() * R.G:.0f}, y {ys.min() * R.G:.0f}-{ys.max() * R.G:.0f} mm"


def pin_stubs(geo):
    """A short lane straight out from each signal pin of a surface-mount IC (6 pins or more), along the pad's long side."""
    by_ref = {}
    for p in geo["pads"]:
        by_ref.setdefault(p["ref"], []).append(p)
    out = []
    for ref, pads in by_ref.items():
        if len(pads) < 6 or any(p["drill"] for p in pads) or not ref.startswith("U"):
            continue
        cx, cy = sum(p["x"] for p in pads) / len(pads), sum(p["y"] for p in pads) / len(pads)
        for p in pads:
            if not p["net"] or p["net"] in PLANE or p["net"] in WIDTH and WIDTH[p["net"]] >= 1.5 or _unused(p["net"]):
                continue
            rot = math.radians(p["rot"])
            w, h = (p["w"], p["h"]) if abs(math.sin(rot)) < 0.5 else (p["h"], p["w"])
            layer = p["layers"][0]
            if h >= w:  # pad long in y: the lane goes up or down, away from the chip's centre
                sgn = 1 if p["y"] > cy else -1
                y0, y1 = sorted((p["y"] + sgn * h / 2, p["y"] + sgn * (h / 2 + STUB)))
                out.append((p["x"] - w / 2, y0, p["x"] + w / 2, y1, p["net"], layer))
            else:
                sgn = 1 if p["x"] > cx else -1
                x0, x1 = sorted((p["x"] + sgn * w / 2, p["x"] + sgn * (w / 2 + STUB)))
                out.append((x0, p["y"] - h / 2, x1, p["y"] + h / 2, p["net"], layer))
    return out


def routable(net):
    return not (net in PLANE or net in NC_LIVE.values() or _unused(net))  # planes join by their pins; unused contacts are not routed


def deferred(it):
    return it["kind"] == "pad" and it["p"]["ref"] == "J5" and it["net"] in DEFER


def route_net(B, net, late=False):
    """Joins all pads of one net. Returns its failures: dicts with the net, the pin and the area it was boxed into.
    The net's pins on J5 named in DEFER are left out; late=True joins just those to the net's copper already laid."""
    out = []
    if not routable(net):
        return out
    pads = [it for it in B.items if it["kind"] == "pad" and it["net"] == net and not it["p"].get("covered")]
    if late:
        connected = [it for it in B.items if it["net"] == net and not deferred(it)]
        rest = [it for it in pads if deferred(it)]
        if not rest or not any(c["kind"] == "pad" for c in connected):
            return out
    else:
        pads = [it for it in pads if not deferred(it)]
        if len(pads) < 2:
            return out
        # wide pads (through hole, large) first, so the power path is laid before the small pins join it
        pads.sort(key=lambda it: (pad_width(net, it) < WIDTH.get(net, SIGNAL), -max(it["p"]["w"], it["p"]["h"])))
        connected, rest = [pads[0]], pads[1:]
    while rest:
        rest.sort(key=lambda p: (pad_width(net, p) < WIDTH.get(net, SIGNAL),
                                 min(math.hypot(p["p"]["x"] - c["p"]["x"], p["p"]["y"] - c["p"]["y"]) for c in connected if c["kind"] == "pad")))
        src = rest.pop(0)
        _w["w"] = pad_width(net, src)
        blk, vblk, own = masks(B, net)
        path = B.route(net, src, connected, blk, vblk)
        # no room at full width: a tap may go narrow; a power path only down to FALLBACK, or it fails (and rip-up tries)
        low = NARROW if is_tap(net, src) else FALLBACK
        if path is None and _w["w"] > low:
            _w["w"] = low
            blk, vblk, own = masks(B, net)
            path = B.route(net, src, connected, blk, vblk)
        if path is None:
            area, where = trapped(B, src, blk, vblk)
            if area.mean() > 0.5:  # the pin itself is free: the copper it should join is the boxed-in end
                far = min((c for c in connected if c["kind"] == "pad"),
                          key=lambda c: math.hypot(c["p"]["x"] - src["p"]["x"], c["p"]["y"] - src["p"]["y"]))
                sx, sy = int(round(src["p"]["x"] / R.G)), int(round(src["p"]["y"] / R.G))
                if area[sy, sx] and area[int(round(far["p"]["y"] / R.G)), int(round(far["p"]["x"] / R.G))]:
                    where += "; both ends in one free area: the search ran out of steps"
                else:
                    area, w2 = trapped(B, far, blk, vblk)
                    where = f"{where}; its other end {far['p']['ref']}.{far['p']['num']} {w2}"
            out.append(dict(net=net, pin=f"{src['p']['ref']}.{src['p']['num']}", area=area, where=where))
            continue
        new = B.commit(net, path)
        if is_tap(net, src):  # the width check skips these
            for it in new:
                if it["kind"] == "track":
                    it["t"]["tap"] = True
        connected += new + [src]
    return out


DEFER = {"V18", "V5"}  # nets whose J5 pins are joined late (route_all)
RIP_ROUNDS = 2   # rip-up and reroute passes over the failed connections
RIP_MAX = 14     # at most this many nets taken up for one failed connection


def remove(B, nets):
    B.items = [it for it in B.items if not (it["kind"] in ("track", "via") and it["net"] in nets)]
    B.tracks = [t for t in B.tracks if t["net"] not in nets]
    B.vias = [v for v in B.vias if v["net"] not in nets]


def grow(area, steps=6):
    """The area widened by `steps` grid steps (6: 1.5 mm)."""
    near = area.copy()
    for _ in range(steps):
        g = near.copy()
        g[1:] |= near[:-1]; g[:-1] |= near[1:]; g[:, 1:] |= near[:, :-1]; g[:, :-1] |= near[:, 1:]
        near = g
    return near


def touches(B, it, near):
    x0, x1, y0, y1 = B.extent(it)
    i0, i1 = max(int(x0 / R.G), 0), min(int(x1 / R.G) + 1, B.nx)
    j0, j1 = max(int(y0 / R.G), 0), min(int(y1 / R.G) + 1, B.ny)
    return bool(near[j0:j1, i0:i1].any())


def plane_fanouts_near(B, area):
    """The plane fan-outs (via and short track) with copper bordering the area: whole fan-outs, followed from the copper
    that touches the area along shared track ends."""
    near = grow(area)
    seeds = [it for it in B.items if it["kind"] in ("track", "via") and it["net"] in PLANE and touches(B, it, near)]
    ends = lambda it: ([(it["t"]["x0"], it["t"]["y0"]), (it["t"]["x1"], it["t"]["y1"])] if it["kind"] == "track"
                       else [(it["v"]["x"], it["v"]["y"])])
    comp, todo = [], list(seeds)
    while todo:
        it = todo.pop()
        if any(c is it for c in comp):
            continue
        comp.append(it)
        pts = {(round(x, 3), round(y, 3)) for x, y in ends(it)}
        todo += [o for o in B.items if o["kind"] in ("track", "via") and o["net"] == it["net"]
                 and not any(c is o for c in comp) and pts & {(round(x, 3), round(y, 3)) for x, y in ends(o)}]
    return comp


def unfanned(B):
    """Surface-mount plane pads with no track end or via of their net on them."""
    pts = {}
    for it in B.items:
        if it["kind"] == "track" and it["net"] in PLANE:
            pts.setdefault(it["net"], []).extend([(it["t"]["x0"], it["t"]["y0"]), (it["t"]["x1"], it["t"]["y1"])])
        elif it["kind"] == "via" and it["net"] in PLANE:
            pts.setdefault(it["net"], []).append((it["v"]["x"], it["v"]["y"]))
    out = []
    for it in B.items:
        p = it["p"] if it["kind"] == "pad" else None
        if p is None or p["net"] not in PLANE or p["drill"]:
            continue
        r = min(p["w"], p["h"]) / 2 + 0.01
        R_ = max(p["w"], p["h"]) / 2 + 0.01
        if not any(abs(x - p["x"]) <= R_ and abs(y - p["y"]) <= R_ and math.hypot(x - p["x"], y - p["y"]) <= R_
                   for x, y in pts.get(p["net"], [])):
            out.append(it)
    return out


def neighbours(B, area, net):
    """Signal nets whose copper borders the area a failed connection was boxed into."""
    near = grow(area)
    found = {}
    for it in B.items:
        n = it["net"]
        if it["kind"] == "pad" or n == net or n in PLANE or WIDTH.get(n, SIGNAL) >= 1.5 or n in found:
            continue
        x0, x1, y0, y1 = B.extent(it)
        i0, i1 = max(int(x0 / R.G), 0), min(int(x1 / R.G) + 1, B.nx)
        j0, j1 = max(int(y0 / R.G), 0), min(int(y1 / R.G) + 1, B.ny)
        k = int(near[j0:j1, i0:i1].sum())
        if k:
            found[n] = k
    return sorted(found, key=lambda n: -found[n])[:RIP_MAX]


def reroute(B, order, mine):
    """Takes up the nets in `order` (and the plane fan-outs fencing in the failed pins `mine`), routes them again in that
    order and places the lifted fan-outs again. Returns the new failures and the board as it was, for the caller to put
    back if the result is not kept."""
    saved = (list(B.items), list(B.tracks), list(B.vias))
    already = {id(it) for it in unfanned(B)}
    remove(B, set(order))
    lifted = [it for f in mine for it in plane_fanouts_near(B, f["area"])]
    if lifted:
        gone = {id(it) for it in lifted}
        B.items = [it for it in B.items if id(it) not in gone]
        B.tracks = [t for t in B.tracks if not any(it["kind"] == "track" and it["t"] is t for it in lifted)]
        B.vias = [v for v in B.vias if not any(it["kind"] == "via" and it["v"] is v for it in lifted)]
    after = []
    for n in order:
        after += route_net(B, n)
    for n in order:
        if n in DEFER:
            after += route_net(B, n, late=True)
    for pad in [it for it in unfanned(B) if id(it) not in already]:
        if not fanout(B, pad["net"], pad):
            after.append(dict(net=pad["net"], pin=f"{pad['p']['ref']}.{pad['p']['num']}", area=None, where="no via room"))
    return after, saved


def rip_up(B, failed, rank):
    """For each failed connection: take up its net and the nets fencing it in, route the failed net first, then the others
    again. Kept only if fewer connections fail than before; otherwise the board goes back as it was."""
    for rnd in range(RIP_ROUNDS):
        if not failed:
            break
        for net in list(dict.fromkeys(f["net"] for f in failed)):
            mine = [f for f in failed if f["net"] == net and f["area"] is not None]  # (a fan-out without via room has none)
            if not mine:
                continue
            others = []
            for f in mine:
                others += [n for n in neighbours(B, f["area"], net) if n not in others]
            group = [net] + sorted(others, key=rank)
            # the failed net first; for J5's nets also all in row order (each row's exit is free only when routed in turn)
            orders = [group] + ([sorted(group, key=rank)] if net in _reserved_nets["J5"] else [])
            before = [f for f in failed if f["net"] in group]
            for order in orders:
                after, saved = reroute(B, order, mine)
                if len(after) < len(before):
                    failed = [f for f in failed if f["net"] not in group] + after
                    print(f"  rip-up round {rnd + 1}, {net}: rerouted {len(group)} nets, {len(before)} -> {len(after)} failed",
                          flush=True)
                    break
                B.items, B.tracks, B.vias = saved
    for f in failed:
        print(f"    {f['net']}: {f['pin']}: {f['where']}", flush=True)
    return [f"{f['net']}: {f['pin']}" for f in failed]


def route_all(geo, first):
    """One routing pass. Nets in `first` are routed straight after the power and gate nets. Returns the board and failures."""
    B = R.Board(geo)
    names = {p["net"] for p in geo["pads"] if p["net"]}
    # power, gate, the current-sense outputs (their amplifier pin sits between the 5 V pin and a mains-side row), then the
    # driver supplies V18 and V5; the rest after, failed nets first
    head = ORDER[:ORDER.index("V18")] + ["I_PFC_A", "I_PFC_B"] + ORDER[ORDER.index("V18"):]
    # then the other signals, shortest first, so local links are laid before the long runs that could box them in
    for ref in RESERVED:
        _reserved_nets[ref] = {p["net"] for p in geo["pads"] if p["ref"] == ref and p["net"]}
        _rows[ref] = {}
        for p in geo["pads"]:
            if p["ref"] == ref and p["net"]:
                _rows[ref].setdefault(p["net"], []).append(p["y"])
    span = {}
    for p in geo["pads"]:
        if p["net"]:
            x0, y0, x1, y1 = span.get(p["net"], (p["x"], p["y"], p["x"], p["y"]))
            span[p["net"]] = (min(x0, p["x"]), min(y0, p["y"]), max(x1, p["x"]), max(y1, p["y"]))
    size = lambda n: (span[n][2] - span[n][0]) + (span[n][3] - span[n][1])
    # nets to J5 last. Its left column leaves west, so its top row goes first and takes the lane nearest the heatsink, the rows
    # below passing outside; the right column leaves down the board edge, so its bottom row goes first
    j5pads = [p for p in geo["pads"] if p["ref"] == "J5" and p["net"]]
    xr = max(p["x"] for p in j5pads)
    j5 = {p["net"]: (0, p["y"]) if p["x"] < xr - 1 else (1, -p["y"]) for p in j5pads}
    rank = lambda n: (n in LAST, head.index(n) if n in head else len(head) + (0 if n in first else 1 if n not in j5 else 2),
                      j5[n] if n in j5 else (0, size(n)), n)
    # J5's supply pins join the 5 V and 18 V nets (routed early, they feed every driver) only after J5's left column is
    # routed: their tracks would otherwise cross the left column's exit, below its lowest signal rows
    left = [n for n in j5 if j5[n][0] == 0 and n not in DEFER and n not in PLANE and routable(n)]
    j5_last_before_supply = max(left, key=rank) if left else None
    _stubs[:] = pin_stubs(geo)
    # no full-width power or switch-node track over a gate driver or its logic side (the PWM inputs, supplies and dead-time
    # parts below it); only the narrow tap to its switch-node pin goes in
    SIGNAL_ONLY[:] = SIGNAL_ONLY[:1]
    for ref in sorted({p["ref"] for p in geo["pads"] if (p["net"] or "").startswith("PWM_") and p["ref"].startswith("U")}):
        ps = [p for p in geo["pads"] if p["ref"] == ref]
        SIGNAL_ONLY.append((min(p["x"] for p in ps) - 5.0, min(p["y"] for p in ps) - 1.0,  # room for the 2.6 mm spacing
                            max(p["x"] for p in ps) + 5.0, max(p["y"] for p in ps) + 10.0))
    nets = sorted(names, key=rank)
    failed, fan_failed = [], []
    # the plane pads of the legs' own small parts (gate pull-downs, supply capacitors) fan out first, then the gate nets
    # are routed, then the other plane pads: otherwise those vias crowd the gate resistors, or the gate tracks wall the
    # small parts in. (Each leg's switch-node join has its own reserved lane, JOIN_LANES, so it can wait its turn.)
    early = set(GATE)
    # (only those between the switch row and the drivers' top pins: pull-downs and the 18 V capacitors; the parts below a
    # driver fan out in the usual turn, or their vias crowd the passage under it that J5's lines use)
    leg_parts = {it["p"]["ref"] for it in B.items if it["kind"] == "pad" and it["net"] in set(GATE) | {"V18"}}
    above = lambda it: it["p"]["ref"] in leg_parts and it["p"]["y"] < LEG_TOP
    smd = sorted((it for it in B.items if it["kind"] == "pad" and it["net"] in PLANE and not it["p"]["drill"]),
                 key=lambda it: (not above(it), it["net"], it["p"]["ref"], it["p"]["num"]))

    def fan(pads):
        for pad in pads:
            if not fanout(B, pad["net"], pad):
                fan_failed.append(f"{pad['net']}: {pad['p']['ref']}.{pad['p']['num']}")
                print(f"  FAILED {pad['net']}: {pad['p']['ref']}.{pad['p']['num']} (no via room)", flush=True)
    fan([it for it in smd if above(it)])
    power_first = [n for n in nets if n in early and routable(n)]
    for net in power_first:
        failed += route_net(B, net)
    nets = [n for n in nets if n not in power_first]
    fan([it for it in smd if not above(it)])
    for net in nets:
        failed += route_net(B, net)
        if net == j5_last_before_supply:
            for n in sorted(DEFER):
                failed += route_net(B, n, late=True)
    failed = fan_failed + rip_up(B, failed, rank)
    return B, failed


def merge_vias(B):
    """Two vias of one net a step apart, joined by one short track, are a path that changed layer and came straight back:
    the short track moves to the other layer and both vias go (their holes would be too close to drill)."""
    merged = 0
    while True:
        pair = next(((v, w) for i, v in enumerate(B.vias) for w in B.vias[i + 1:]
                     if v["net"] == w["net"] and math.hypot(v["x"] - w["x"], v["y"] - w["y"]) < 1.0), None)
        if pair is None:
            return merged
        v, w = pair
        ends = {(v["x"], v["y"]), (w["x"], w["y"])}
        segs = [t for t in B.tracks if t["net"] == v["net"] and {(t["x0"], t["y0"]), (t["x1"], t["y1"])} == ends]
        if len(segs) == 1:
            segs[0]["layer"] = "F" if segs[0]["layer"] == "B" else "B"
            B.vias = [u for u in B.vias if u is not v and u is not w]
        else:  # otherwise keep one via and join the other's place to it on both layers
            # as wide as the narrowest track that met the removed via (no wider: it sits where only that track fitted)
            met = [t for t in B.tracks if t["net"] == w["net"] and (w["x"], w["y"]) in ((t["x0"], t["y0"]), (t["x1"], t["y1"]))]
            wd = min((t["w"] for t in met), default=NARROW)
            tap = any(t.get("tap") for t in met)
            B.tracks += [dict(net=v["net"], layer=L, x0=w["x"], y0=w["y"], x1=v["x"], y1=v["y"], w=wd, **({"tap": True} if tap else {}))
                         for L in "FB"]
            B.vias = [u for u in B.vias if u is not w]
        merged += 1


PASSES = 1  # promoting failed nets to the front was tried: it moves the jam elsewhere (7 -> 19 -> 17 failures)


def main():
    geo = json.loads((HERE / "geometry.json").read_text())
    pours = carrier_pours(geo)
    GATE_STRIPS[:] = gate_strips(geo)
    _room.update(pad_room(geo))
    JOIN_LANES[:] = join_lanes(geo)
    lane_pours = [dict(ref=None, net=n, x0=a[0], y0=a[1], x1=a[2], y1=a[1] + 0.5 + LANE_POUR, layers=["B"], join=True)
                  for n, a in JOIN_LANES]
    for q in pours:
        geo["pads"].append(dict(ref=q["ref"], num=f"{q['net']} pour", net=q["net"], x=(q["x0"] + q["x1"]) / 2,
                                y=(q["y0"] + q["y1"]) / 2, w=q["x1"] - q["x0"], h=q["y1"] - q["y0"], rot=0.0,
                                shape="rect", layers=["F"], drill=None))
        for p in geo["pads"]:  # the pins under their own pour are joined by it
            if p["ref"] == q["ref"] and p["net"] == q["net"] and not p["num"].endswith("pour"):
                p["covered"] = True
    for p in geo["pads"]:
        if _unused(p["net"]) and (p["ref"], p["num"]) in NC_LIVE:
            p["net"] = NC_LIVE[(p["ref"], p["num"])]
    for k in geo["keepouts"]:
        for c, sgn in (("x0", -1), ("y0", -1), ("x1", 1), ("y1", 1)):
            k[c] += sgn * KEEPOUT_MARGIN
    first, best = [], None
    for k in range(PASSES):  # a net that failed is routed earlier in the next pass, before the nets that took its way
        B, failed = route_all(geo, first)
        print(f"  pass {k + 1}: {len(failed)} connections failed" + (f" ({', '.join(failed)})" if failed else ""), flush=True)
        if best is None or len(failed) < len(best[1]):
            best = (B, failed)
        if not failed:
            break
        first = list(dict.fromkeys([f.split(":")[0] for f in failed] + first))
    B, failed = best  # the pass with the fewest failures
    n = merge_vias(B)
    if n:
        print(f"  {n} via pairs merged (a layer change and straight back)")
    (HERE / "routes.json").write_text(json.dumps(dict(tracks=B.tracks, vias=B.vias, failed=failed, pours=pours + lane_pours, via=dict(d=R.VIA_D, drill=R.VIA_DRILL),
                                                      classes=R.CLASSES), indent=0))
    print(f"{len(B.tracks)} segments, {len(B.vias)} vias, {len(failed)} connections failed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
