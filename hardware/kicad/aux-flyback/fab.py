"""Fabrication and review outputs of the checked board, with kicad-cli:
Gerbers, Excellon drill, pick-and-place, BOM from the schematic, a zip for the board house, and review renders.

  python3 fab.py --cli <kicad-cli>
Writes out/fab/ (the zip is out/aux-flyback-fab-revA.zip) and out/render-top.png, out/render-bottom.png.
"""
import argparse
import shutil
import subprocess
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAME = "aux-flyback"
REV = "revA"
LAYERS = "F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,B.Paste,Edge.Cuts"
BOM_FIELDS = "Reference,Value,Manufacturer,MPN,Supplier,Supplier PN,Footprint,Rating,${QUANTITY},${DNP},Approved by,Basis"
BOM_LABELS = "Refs,Value,Manufacturer,MPN,Supplier,Supplier PN,Footprint,Rating,Qty,DNP,Approved by,Basis"


def run(cli, *args):
    r = subprocess.run([cli, *args], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"kicad-cli {' '.join(args[:3])} failed:\n{r.stdout}\n{r.stderr}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cli", required=True)
    a = ap.parse_args()
    pcb, sch = str(HERE / f"{NAME}.kicad_pcb"), str(HERE / f"{NAME}.kicad_sch")
    fab = HERE / "out" / "fab"
    shutil.rmtree(fab, ignore_errors=True)
    fab.mkdir(parents=True)
    run(a.cli, "pcb", "export", "gerbers", "--layers", LAYERS, "--subtract-soldermask", "--use-drill-file-origin", "-o", str(fab) + "/", pcb)
    run(a.cli, "pcb", "export", "drill", "--format", "excellon", "--excellon-separate-th", "--generate-map", "--map-format", "pdf",
        "--drill-origin", "absolute", "-o", str(fab) + "/", pcb)
    run(a.cli, "pcb", "export", "pos", "--side", "both", "--format", "csv", "--units", "mm", "--exclude-dnp", "-o", str(fab / f"{NAME}-pos.csv"), pcb)
    run(a.cli, "sch", "export", "bom", "--fields", BOM_FIELDS, "--labels", BOM_LABELS, "--group-by", "Value,Footprint,MPN",
        "--exclude-dnp", "-o", str(fab / f"{NAME}-bom.csv"), sch)
    z = HERE / "out" / f"{NAME}-fab-{REV}.zip"
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(fab.iterdir()):  # Gerbers (Protel extensions), drill files and maps, job file, BOM, placement
            zf.write(f, f.name)
    for side in ("top", "bottom"):
        run(a.cli, "pcb", "render", "--side", side, "--width", "1600", "--height", "1100", "--quality", "basic",
            "-o", str(HERE / "out" / f"render-{side}.png"), pcb)
    n = sum(1 for f in fab.iterdir())
    print(f"  {n} files in out/fab, zip {z.name} ({z.stat().st_size // 1024} kB), renders out/render-top.png, out/render-bottom.png")


if __name__ == "__main__":
    main()
