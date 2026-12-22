"""Exports the netlist with kicad-cli and checks that it matches design.json exactly: same nets, same pins on each.

  python3 check_netlist.py [--cli <path to kicad-cli>]
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from gen_sch import find, parse, unq

HERE = Path(__file__).resolve().parent
SCH = "aux-flyback.kicad_sch"  # another board reuses this check with its own HERE and SCH (power-stage/check_netlist.py)
CLI = ["kicad-cli", "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli",  # make.sh passes --cli (tools/kicad-env.sh)
       "C:/Program Files/KiCad/10.0/bin/kicad-cli.exe", "/usr/bin/kicad-cli"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cli")
    a = ap.parse_args()
    cli = a.cli or next((c for c in CLI if shutil.which(c) or Path(c).exists()), None)
    if not cli:
        sys.exit("kicad-cli not found")
    with tempfile.TemporaryDirectory() as t:
        out = Path(t) / "n.net"
        subprocess.run([cli, "sch", "export", "netlist", "--format", "kicadsexpr", "-o", str(out), str(HERE / SCH)], check=True, capture_output=True)
        net = parse(out.read_text())
    comps = {unq(find(c, "ref")[0][1]): c for c in find(find(net, "components")[0], "comp")}
    got = {}
    for n in find(find(net, "nets")[0], "net"):
        name = unq(find(n, "name")[0][1]).lstrip("/")
        nodes = {(unq(find(x, "ref")[0][1]), unq(find(x, "pin")[0][1]), unq((find(x, "pinfunction") or [[None, '""']])[0][1])) for x in find(n, "node")}
        nodes = {x for x in nodes if not x[0].startswith("#")}
        if nodes:
            got[name] = nodes
    design = json.loads((HERE / "design.json").read_text())
    bad = 0
    for name, conns in design["nets"].items():
        have = got.get(name)
        if have is None:
            print(f"MISSING net {name}")
            bad += 1
            continue
        want = {(r, p) for r, p in conns}
        seen = {(r, p) for r, p, _ in have} | {(r, f) for r, _, f in have}
        lost = [c for c in want if c not in seen]
        extra = [(r, p, f) for r, p, f in have if (r, p) not in want and (r, f) not in want]
        if lost or extra:
            bad += 1
            print(f"net {name}: missing {lost} extra {extra}")
    for name in got:
        if name not in design["nets"] and not name.startswith("unconnected"):
            print(f"EXTRA net {name}: {sorted(got[name])}")
            bad += 1
    refs = {p["ref"] for p in design["parts"]}
    if set(comps) - refs or refs - set(comps):
        print("component mismatch:", set(comps) ^ refs)
        bad += 1
    print(f"{len(got)} nets, {len(comps)} components in the netlist: " + ("matches design.json" if not bad else f"{bad} differences"))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
