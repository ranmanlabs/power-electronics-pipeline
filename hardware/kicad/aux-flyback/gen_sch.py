"""Writes aux-flyback.kicad_sch (and a project file) from design.json, using the symbols in KiCad's own libraries.

Every pin gets a short wire and a net label, so connectivity is exact and easy to check; the drawing is grouped by
function and can be tidied by hand afterwards (re-running this script overwrites hand edits: tidy only once the
design is frozen, or change design.py instead).

  python3 gen_sch.py [--symbols <KiCad symbols dir>]
Then: kicad-cli sch erc aux-flyback.kicad_sch ; python3 check_netlist.py
"""
import argparse
import json
import re
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAME = "aux-flyback"
SYMDIRS = [Path("/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols"),  # make.sh passes --symbols (tools/kicad-env.sh)
           Path("C:/Program Files/KiCad/10.0/share/kicad/symbols"), Path("/usr/share/kicad/symbols")]
GRID = 1.27
# drawing settings another board can override when it reuses this generator (hardware/kicad/power-stage/gen_sch.py)
TITLE = "Auxiliary flyback, 18 V non-isolated"
COMMENTS = ("Generated from hardware/kicad/aux-flyback/design.json; values and reasons in design.json", "NOT ISOLATED: every node is at mains potential")
FLAGS = ("BUS-", "VDD", "BUS+")  # nets driven only from connectors: ERC needs a power flag on each
FLAG_AT = (190.5, 264.16)
NOTES_AT = (25.4, 236.22)
PAPER = "A3"


# ---- minimal S-expression reader and writer (enough for KiCad files)
def parse(text):
    tok = re.compile(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+')
    stack, cur = [], []
    for m in tok.finditer(text):
        t = m.group(0)
        if t == "(":
            stack.append(cur)
            cur = []
        elif t == ")":
            done = cur
            cur = stack.pop()
            cur.append(done)
        else:
            cur.append(t)
    return cur[0]


def dump(x, ind=0):
    if not isinstance(x, list):
        return x
    if all(not isinstance(e, list) for e in x):
        return "(" + " ".join(x) + ")"
    pad = "\t" * (ind + 1)
    head = [e for e in x if not isinstance(e, list)]
    return "(" + " ".join(head) + "".join("\n" + pad + dump(e, ind + 1) for e in x if isinstance(e, list)) + "\n" + "\t" * ind + ")"


def q(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def unq(s):
    return s[1:-1].replace('\\"', '"').replace("\\\\", "\\") if s.startswith('"') else s


NS = uuid.UUID("6f1d2c3a-0b7e-4c55-9a51-7a3c2f0e9b10")  # fixed: the same design gives the same UUIDs every run
_n = [0]


def U(key=None):
    """Deterministic UUID: from the key (symbols: their reference, so the board's links survive a regeneration),
    otherwise from the order of creation."""
    if key is None:
        _n[0] += 1
        key = f"item:{_n[0]}"
    return ["uuid", q(uuid.uuid5(NS, key))]


def find(node, key):
    return [e for e in node if isinstance(e, list) and e and e[0] == key]


# ---- libraries
class Libs:
    def __init__(self, symdir):
        self.dir = symdir
        self.cache = {}

    def lib(self, name):
        if name not in self.cache:
            p = self.dir / f"{name}.kicad_sym"
            self.cache[name] = {unq(s[1]): s for s in find(parse(p.read_text()), "symbol")}
        return self.cache[name]

    def get(self, lib_id):
        lib, name = lib_id.split(":")
        syms = self.lib(lib)
        s = syms[name]
        ext = find(s, "extends")
        if ext:  # flatten a derived symbol: parent's drawing and pins, child's properties
            parent = self.get(f"{lib}:{unq(ext[0][1])}")
            pname = unq(parent[1]).split(":")[-1]
            body = [e for e in parent[2:] if not (isinstance(e, list) and e[0] == "property")]
            body = [[e[0], q(unq(e[1]).replace(pname, name, 1))] + e[2:] if isinstance(e, list) and e[0] == "symbol" else e for e in body]
            s = [s[0], s[1]] + [e for e in s[2:] if not (isinstance(e, list) and e[0] == "extends")] + [e for e in body if not (isinstance(e, list) and e[0] in ("property",))]
        s = [s[0], q(lib_id)] + s[2:]
        return s


def pins(sym):
    """{number: (name, x, y, angle)} from all units (unit 1 / common only)."""
    out = {}
    for sub in find(sym, "symbol"):
        m = re.search(r"_(\d+)_(\d+)$", unq(sub[1]))
        if m and m.group(1) not in ("0", "1"):
            continue
        for p in find(sub, "pin"):
            at = find(p, "at")[0]
            name = unq(find(p, "name")[0][1])
            num = unq(find(p, "number")[0][1])
            out[num] = (name, float(at[1]), float(at[2]), float(at[3]) if len(at) > 3 else 0.0)
    return out


def snap(v):
    return round(round(v / GRID) * GRID, 4)


def fx(v):
    return f"{v:.4f}".rstrip("0").rstrip(".")


# ---- placement by function: (x, y) in mm on an A3 sheet, per reference
PLACE = {
    "J1": (25.4, 60.96), "RF1": (45.72, 60.96), "C1": (66.04, 76.2), "C2": (86.36, 76.2),
    "R1": (114.3, 58.42), "R2": (114.3, 81.28), "R3": (114.3, 104.14),
    "C3": (91.44, 129.54), "C4": (106.68, 129.54), "D4": (121.92, 129.54), "R4": (137.16, 116.84), "D3": (157.48, 116.84),
    "U1": (190.5, 152.4), "R5": (139.7, 172.72), "C5": (139.7, 198.12), "C6": (124.46, 172.72),
    "R6": (271.78, 172.72), "R7": (271.78, 198.12), "R8": (215.9, 190.5), "C7": (233.68, 210.82), "C8": (198.12, 203.2),
    "T1": (190.5, 71.12), "D1": (233.68, 50.8), "R13": (254.0, 45.72), "R14": (269.24, 45.72), "C10": (284.48, 45.72),
    "Q1": (241.3, 114.3), "R9": (223.52, 121.92), "R10": (228.6, 139.7), "R11": (256.54, 139.7), "R12": (238.76, 157.48), "C9": (238.76, 177.8),
    "D2": (297.18, 63.5), "C11": (317.5, 78.74), "C12": (332.74, 78.74), "R15": (347.98, 78.74), "J2": (373.38, 63.5),
    "TP1": (66.04, 264.16), "TP2": (88.9, 264.16), "TP3": (111.76, 264.16), "TP4": (134.62, 264.16), "TP5": (157.48, 264.16),
}

# reference and value positions for symbols whose body would cover the default ones
LABEL_AT = {"U1": ((-5.08, -16.51), (3.81, 15.24)), "T1": ((-3.81, -10.16), (-3.81, 10.16)), "Q1": ((5.08, -5.08), (5.08, 7.62))}


def build(design, libs):
    _n[0] = 0
    root = str(uuid.uuid5(NS, "root"))
    lib_ids = sorted({p["symbol"] if ":" in p["symbol"] else CONTROLLER for p in design["parts"]} | {"power:PWR_FLAG"})
    lib_syms = {i: libs.get(i) for i in lib_ids}
    net_of = {}
    for net, conns in design["nets"].items():
        for ref, pin in conns:
            net_of[(ref, pin)] = net
    sch = ["kicad_sch", ["version", "20260306"], ["generator", q("workbench_gen_sch")], ["generator_version", q("10.0")], ["uuid", q(root)], ["paper", q(PAPER)],
           ["title_block", ["title", q(TITLE)], ["date", q("2026-12-18")], ["rev", q("A draft")],
            ["company", q("Velankani")]] + [["comment", str(i + 1), q(c)] for i, c in enumerate(COMMENTS)],
           ["lib_symbols"] + [lib_syms[i] for i in lib_ids]]
    used = set()
    missing = []
    items = []

    def place(ref, lib_id, value, fp, at, extra=None):
        sym = lib_syms[lib_id]
        X, Y = at
        pn = pins(sym)
        (rx, ry), (vx, vy) = LABEL_AT.get(ref, ((2.54, -5.08), (2.54, 5.08)))
        node = ["symbol", ["lib_id", q(lib_id)], ["at", fx(X), fx(Y), "0"], ["unit", "1"], ["body_style", "1"], ["exclude_from_sim", "no"], ["in_bom", "no" if lib_id == "Connector:TestPoint" else "yes"], ["on_board", "yes"], ["in_pos_files", "yes"], ["dnp", "no"], U(f"symbol:{ref}"),
                ["property", q("Reference"), q(ref), ["at", fx(X + rx), fx(Y + ry), "0"], ["effects", ["font", ["size", "1.27", "1.27"]], ["justify", "left"]]],
                ["property", q("Value"), q(value), ["at", fx(X + vx), fx(Y + vy), "0"], ["effects", ["font", ["size", "1.27", "1.27"]], ["justify", "left"]]],
                ["property", q("Footprint"), q(fp), ["at", fx(X), fx(Y), "0"], ["hide", "yes"], ["effects", ["font", ["size", "1.27", "1.27"]]]],
                ["property", q("Datasheet"), q((extra or {}).pop("Datasheet", None) or "~"), ["at", fx(X), fx(Y), "0"], ["hide", "yes"], ["effects", ["font", ["size", "1.27", "1.27"]]]]]
        for k, v in (extra or {}).items():
            node.append(["property", q(k), q(v), ["at", fx(X), fx(Y), "0"], ["hide", "yes"], ["effects", ["font", ["size", "1.27", "1.27"]]]])
        for num in pn:
            node.append(["pin", q(num), U()])
        node.append(["instances", ["project", q(NAME), ["path", q("/" + root), ["reference", q(ref)], ["unit", "1"]]]])
        items.append(node)
        return pn

    for p in design["parts"]:
        lib_id = p["symbol"] if ":" in p["symbol"] else CONTROLLER
        X, Y = PLACE[p["ref"]]
        extra = {k: v for k, v in (("Rating", p.get("rating")), ("Manufacturer", p.get("manufacturer")), ("MPN", p.get("mpn")),
                                   ("Supplier", p.get("supplier")), ("Supplier PN", p.get("supplier_pn")), ("Approved by", p.get("approved_by")),
                                   ("Datasheet", p.get("datasheet")), ("Role", p.get("role")), ("Basis", p["basis"])) if v}
        pn = place(p["ref"], lib_id, p["value"], p["footprint"], (X, Y), extra)
        by_name = {v[0]: k for k, v in pn.items()}
        for num, (name, px, py, ang) in pn.items():
            key = (p["ref"], num) if (p["ref"], num) in net_of else (p["ref"], name)
            net = net_of.get(key)
            if net is None:
                missing.append(f"{p['ref']} pin {num} ({name}) unconnected")
                items.append(["no_connect", ["at", fx(X + px), fx(Y - py)], U()])
                continue
            used.add(key)
            sx, sy = X + px, Y - py
            import math
            dx, dy = -math.cos(math.radians(ang)), math.sin(math.radians(ang))
            ex, ey = snap(sx + 2.54 * dx), snap(sy + 2.54 * dy)
            items.append(["wire", ["pts", ["xy", fx(sx), fx(sy)], ["xy", fx(ex), fx(ey)]], ["stroke", ["width", "0"], ["type", "default"]], U()])
            la = 180 if dx < -0.5 else 0 if dx > 0.5 else 90 if dy < 0 else 270
            just = "right" if la in (180, 270) else "left"
            items.append(["label", q(net), ["at", fx(ex), fx(ey), str(la)], ["fields_autoplaced", "yes"],
                          ["effects", ["font", ["size", "1.27", "1.27"]], ["justify", just, "bottom"]], U()])
        del by_name
    unused = [k for k in net_of if k not in used]
    # power flags on nets driven only from connectors (ERC needs a driver for power inputs)
    for i, net in enumerate(FLAGS):
        X, Y = FLAG_AT[0] + 20.32 * i, FLAG_AT[1]
        pn = place(f"#FLG0{i + 1}", "power:PWR_FLAG", "PWR_FLAG", "", (X, Y))
        for num, (name, px, py, ang) in pn.items():
            sx, sy = X + px, Y - py
            items.append(["wire", ["pts", ["xy", fx(sx), fx(sy)], ["xy", fx(sx), fx(sy + 2.54)]], ["stroke", ["width", "0"], ["type", "default"]], U()])
            items.append(["label", q(net), ["at", fx(sx), fx(sy + 2.54), "270"], ["fields_autoplaced", "yes"], ["effects", ["font", ["size", "1.27", "1.27"]], ["justify", "right", "bottom"]], U()])
    notes = "\n".join(["Notes (from design.py):"] + [f"{i + 1}. {n}" for i, n in enumerate(design["notes"])])
    items.append(["text", q(notes), ["exclude_from_sim", "no"], ["at", fx(NOTES_AT[0]), fx(NOTES_AT[1]), "0"], ["effects", ["font", ["size", "1.27", "1.27"]], ["justify", "left", "bottom"]], U()])
    sch += items
    sch.append(["sheet_instances", ["path", q("/"), ["page", q("1")]]])
    return sch, missing, unused


CONTROLLER = None


def main():
    global CONTROLLER
    ap = argparse.ArgumentParser()
    ap.add_argument("--symbols", help="KiCad symbol library folder")
    ap.add_argument("--controller", default="Regulator_Controller:UCC28C44D", help="library symbol for U1")
    a = ap.parse_args()
    symdir = Path(a.symbols) if a.symbols else next((d for d in SYMDIRS if d.exists()), None)
    if not symdir:
        raise SystemExit("KiCad symbol libraries not found: pass --symbols")
    CONTROLLER = a.controller
    design = json.loads((HERE / "design.json").read_text())
    sch, missing, unused = build(design, Libs(symdir))
    (HERE / f"{NAME}.kicad_sch").write_text(dump(sch) + "\n")
    pro = HERE / f"{NAME}.kicad_pro"
    if not pro.exists():
        pro.write_text(json.dumps({"meta": {"filename": f"{NAME}.kicad_pro", "version": 1}, "sheets": [["", ""]]}, indent=2))
    print(f"Wrote {NAME}.kicad_sch with {len(design['parts'])} parts and {len(design['nets'])} nets.")
    for m in missing:
        print("  open pin (no-connect marked):", m)
    for u in unused:
        print("  WARNING: design names a pin the symbol does not have:", u)


if __name__ == "__main__":
    main()
