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
STUB = 2.6  # mm reserved straight out from each signal pin of an IC, so another net's track cannot seal the pin in
_stubs = []
KEEPOUT_MARGIN = 0.5  # the router keeps vias (0.45 mm radius) as well as tracks out of the keep-outs


POWER = [n for n in H.REQUIRED_WIDTH if n not in H.PLANES]
CORE = {**{n: 2.0 for n in POWER}, **{n: 1.5 for n in ("LA_IN", "LB_IN", "SW_A", "SW_B")}, **{n: 0.6 for n in H.PLANES}}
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


CARRIERS = {"U7"}  # parts whose small pins carry a power net's full current (the coil current sensor's primary)


def is_tap(net, pad):
    """A narrow branch to a small pin of a part that only senses or filters the net: it carries signal current."""
    return pad_width(net, pad) < WIDTH.get(net, SIGNAL) and pad["p"]["ref"] not in CARRIERS


def pad_width(net, pad):
    w = WIDTH.get(net, SIGNAL)
    p = pad["p"]
    if not p["drill"] and min(p["w"], p["h"]) < 2.0:  # surface-mount pins: the pour widens the copper beyond them
        w = min(w, NARROW)
    return w


def fanout(B, net, pad):
    """A short track from a surface-mount pad to a new via into the net's inner plane. Returns False if no room."""
    _w["w"] = pad_width(net, pad)
    blk, vblk, own = B.masks(net)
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
        B.commit(net, path)
        return True
    return False


# Areas kept for the nets of one part: the escape field round the control connector J5 (filled in from the geometry)
RESERVED = {"J5": (229.0, 0.5, 243.6, 82.0)}
# Between J5 and the drivers the inverter's switch node and the resonant nets keep to the top copper, so the control lines to
# J5 cross under them on the bottom layer (a wall on both layers boxed them in); net: (layer it may not use, area)
NET_LAYER = {n: ("B", (196.0, 36.0, 250.0, 150.0)) for n in ("HB_SW", "COIL_B", "RES_MID")}
# ...and likewise the PFC switch nodes and the line nets in the driver band, so the signals that run along the drivers
# (the disable line, the PWM lines) cross under them
NET_LAYER.update({n: ("B", (70.0, 36.0, 230.0, 100.0)) for n in ("SW_A", "SW_B", "AC_L", "AC_N", "LA_IN", "LB_IN")})  # inside it each of J5's nets keeps to its own pin row (straight out sideways)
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


def route_net(B, net):
    """Joins all pads of one net. Returns its failures: dicts with the net, the pin and the area it was boxed into."""
    out = []
    if not routable(net):
        return out
    pads = [it for it in B.items if it["kind"] == "pad" and it["net"] == net]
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
        if path is None and _w["w"] > NARROW:  # no room at full width: try narrow, the pour widens it where it can
            _w["w"] = NARROW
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


RIP_ROUNDS = 2   # rip-up and reroute passes over the failed connections
RIP_MAX = 14     # at most this many nets taken up for one failed connection


def remove(B, nets):
    B.items = [it for it in B.items if not (it["kind"] in ("track", "via") and it["net"] in nets)]
    B.tracks = [t for t in B.tracks if t["net"] not in nets]
    B.vias = [v for v in B.vias if v["net"] not in nets]


def neighbours(B, area, net):
    """Signal nets whose copper borders the area a failed connection was boxed into."""
    near = area.copy()
    for _ in range(6):  # 1.5 mm
        g = near.copy()
        g[1:] |= near[:-1]; g[:-1] |= near[1:]; g[:, 1:] |= near[:, :-1]; g[:, :-1] |= near[:, 1:]
        near = g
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


def rip_up(B, failed, rank):
    """For each failed connection: take up its net and the nets fencing it in, route the failed net first, then the others
    again. Kept only if fewer connections fail than before; otherwise the board goes back as it was."""
    for rnd in range(RIP_ROUNDS):
        if not failed:
            break
        for net in list(dict.fromkeys(f["net"] for f in failed)):
            mine = [f for f in failed if f["net"] == net]
            if not mine:
                continue
            others = []
            for f in mine:
                others += [n for n in neighbours(B, f["area"], net) if n not in others]
            group = [net] + sorted(others, key=rank)
            before = [f for f in failed if f["net"] in group]
            saved = (list(B.items), list(B.tracks), list(B.vias))
            remove(B, set(group))
            after = []
            for n in group:
                after += route_net(B, n)
            if len(after) < len(before):
                failed = [f for f in failed if f["net"] not in group] + after
                print(f"  rip-up round {rnd + 1}, {net}: rerouted {len(group)} nets, {len(before)} -> {len(after)} failed", flush=True)
            else:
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
    for net in sorted(PLANE):
        smd = [it for it in B.items if it["kind"] == "pad" and it["net"] == net and not it["p"]["drill"]]
        for pad in sorted(smd, key=lambda it: (it["p"]["ref"], it["p"]["num"])):
            if not fanout(B, net, pad):
                fan_failed.append(f"{net}: {pad['p']['ref']}.{pad['p']['num']}")
                print(f"  FAILED {net}: {pad['p']['ref']}.{pad['p']['num']} (no via room)", flush=True)
    for net in nets:
        failed += route_net(B, net)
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
            wd = WIDTH.get(v["net"], SIGNAL)
            B.tracks += [dict(net=v["net"], layer=L, x0=w["x"], y0=w["y"], x1=v["x"], y1=v["y"], w=wd) for L in "FB"]
            B.vias = [u for u in B.vias if u is not w]
        merged += 1


PASSES = 1  # promoting failed nets to the front was tried: it moves the jam elsewhere (7 -> 19 -> 17 failures)


def main():
    geo = json.loads((HERE / "geometry.json").read_text())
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
    (HERE / "routes.json").write_text(json.dumps(dict(tracks=B.tracks, vias=B.vias, failed=failed, via=dict(d=R.VIA_D, drill=R.VIA_DRILL),
                                                      classes=R.CLASSES), indent=0))
    print(f"{len(B.tracks)} segments, {len(B.vias)} vias, {len(failed)} connections failed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
