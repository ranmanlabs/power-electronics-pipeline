"""The auxiliary flyback's purchasing BOM: requirements for every part on the board, and the chosen parts back into the design.

  python3 bom.py req                       writes parts/requirements/aux-flyback.parts.json from design.json, the study and T1
  cd ../../../parts && uv run python select_parts.py requirements/aux-flyback.parts.json      (live Digi-Key search)
  python3 bom.py apply                     reads parts/out/aux-flyback.selection.json, writes chosen-parts.json

Each requirement holds the part's value (exact, from design.py), its ratings (from the design's working voltages and
powers), and the package its footprint on this board accepts, so a part that does not fit the board is rejected, not
proposed. chosen-parts.json is committed: design.py reads it to put manufacturer, part number and supplier number on the
schematic and the fabrication BOM, and the bring-up plan reads the chosen switch's voltage rating. Re-running the search
only proposes; `apply` keeps a part an engineer has approved (approved_by set) and reports any new proposal beside it.
Standard library only.
"""
import json
import math
import re
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REQ = ROOT / "parts" / "requirements" / "aux-flyback.parts.json"
SEL = ROOT / "parts" / "out" / "aux-flyback.selection.json"
CHOSEN = HERE / "chosen-parts.json"

MULT = {"p": 1e-12, "n": 1e-9, "µ": 1e-6, "u": 1e-6, "m": 1e-3, "k": 1e3, "M": 1e6}


def val(s):
    s = s.replace("Ω", "").replace("F", "").strip()
    return float(s[:-1]) * MULT[s[-1]] if s and s[-1] in MULT else float(s)


def window(x, tol=0.001):
    return {"min": x * (1 - tol), "max": x * (1 + tol)}


def at_least(x):
    return {"min": x}


def at_most(x):
    return {"max": x}


def match(*rx, say=None, no=None):
    d = {"match": list(rx)}
    if say:
        d["say"] = say
    if no:
        d["not"] = list(no)
    return d


# ---------------------------------------------------------------- footprint -> what fits it
def fit(footprint):
    """The geometry a part must have to sit on this footprint."""
    fp = footprint.split(":")[1]
    chip = re.match(r"[RC]_(0805|1206|2512)_", fp)
    if chip:
        return {"package": match(rf"\b{chip.group(1)}\b", say=f"{chip.group(1)} chip")}
    if fp == "D_SOD-123":
        return {"package": match(r"\bSOD-123\b(?!F)", say="SOD-123 (not the flat-lead SOD-123F)")}
    if fp == "D_SMA":
        return {"package": match(r"DO-214AC", say="SMA (DO-214AC)")}
    if fp == "D_SMB":
        return {"package": match(r"DO-214AA", say="SMB (DO-214AA)")}
    if fp.startswith("SOIC-8_3.9x4.9mm"):
        return {"package": match(r"8-SOIC \(0\.154", say="SOIC-8, 3.9 mm body")}
    if fp.startswith("TO-247-3"):
        return {"package": match(r"TO-247-3\b|TO-247AD|TO-247AC", no=[r"TO-247-4", r"Variant"], say="TO-247-3")}
    m = re.match(r"CP_Radial_D([\d.]+)mm_P([\d.]+)mm", fp)
    if m:
        return {"dia_mm": at_most(float(m.group(1))), "pitch_mm": window(float(m.group(2)), 0.03),
                "package": match(r"radial", no=[r"SMD"], say="radial, through hole")}
    m = re.match(r"CP_Elec_([\d.]+)x([\d.]+)", fp)
    if m:
        return {"dia_mm": at_most(float(m.group(1))), "height_mm": at_most(float(m.group(2)) + 0.4),
                "package": match(r"SMD", say="SMD can")}
    m = re.match(r"C_Rect_L([\d.]+)mm_W([\d.]+)mm_P([\d.]+)mm", fp)
    if m:
        return {"pitch_mm": window(float(m.group(3)), 0.01), "length_mm": at_most(float(m.group(1)) + 0.5), "width_mm": at_most(float(m.group(2)) + 0.5)}
    m = re.match(r"R_Axial_DIN\d+_L([\d.]+)mm_D([\d.]+)mm_P([\d.]+)mm", fp)
    if m:
        # the body must fit between the holes with room for the lead bends
        return {"package": match(r"axial", say="axial"), "length_mm": at_most(float(m.group(3)) - 3.0), "dia_mm": at_most(float(m.group(2)) + 0.5)}
    return {}


def chip_kw(fp):
    m = re.search(r"_(0805|1206|2512)_", fp)
    return m.group(1) if m else ""


def res_kw(ohm, fp, tol, watt=None):
    s = f"{ohm / 1e6:g}M" if ohm >= 1e6 else f"{ohm / 1e3:g}K" if ohm >= 1e3 else f"{ohm:g}"
    w = {0.125: "1/8W", 0.25: "1/4W", 0.5: "1/2W", 1: "1W"}.get(watt, "")
    kws = [f"RES {s} OHM {tol}% {w} {chip_kw(fp)}".replace("  ", " "), f"RES {s} OHM {chip_kw(fp)}"]
    return list(dict.fromkeys(kws))


def cap_kw(f, v, diel, fp):
    s = f"{f * 1e12:g}PF" if f < 1e-8 else f"{f * 1e6:g}UF"
    return [f"CAP CER {s} {v}V {diel} {chip_kw(fp)}".replace("  ", " "), f"CAP CER {s} {v}V {chip_kw(fp)}"]


def build():
    design = json.loads((HERE / "design.json").read_text())
    study = json.loads((HERE / "study-aux.json").read_text())
    t1 = json.loads((ROOT / "magnetics" / "flyback" / "t1.json").read_text())
    p, o = study["p"], study["outputs"]
    derate = p["derate"] / 100
    vbus = p["Vin_max"]
    ops = o["ops"]
    ipk = max(x["Ipk"] for x in ops)
    parts = {x["ref"]: x for x in design["parts"]}
    roles = []

    def role(refs, desc, category, require, keywords, notes=(), check=(), mpn=None, qty=None, basis=None):
        fp = parts[refs[0]]["footprint"]
        req = dict(fit(fp))
        req.update(require)
        r = {"role": "aux." + refs[0].lower(), "ref": ", ".join(refs), "refs": list(refs), "qty": qty or len(refs), "category": category,
             "desc": desc, "footprint": fp, "require": req, "keywords": keywords, "notes": list(notes), "check": list(check),
             "basis": basis or {k: v for k, v in (("value", parts[refs[0]]["value"]), ("design", parts[refs[0]]["basis"])) if v}}
        if mpn:
            r["mpn"] = mpn
        roles.append(r)

    def R(refs, watt, tol=5, v=None, extra=None, kw_watt=None, check=()):
        x = parts[refs[0]]
        ohm = val(x["value"])
        req = {"resistance_ohm": window(ohm), "power_W": at_least(watt), "tolerance_pct": at_most(tol)}
        req.update(extra or {})
        chk = list(check) + ([f"working voltage ≥ {v:.0f} V (not in the catalogue: datasheet)"] if v else [])
        role(refs, f"Resistor {x['value']}Ω, {chip_kw(x['footprint'])}", "resistor", req, res_kw(ohm, x["footprint"], tol, kw_watt or watt), check=chk)

    def C(refs, volt, diel, kw_diel):
        x = parts[refs[0]]
        f = val(x["value"])
        rx = {"C0G": r"C0G|NP0", "X7R": r"X7R|X7S|X8R|X8L"}[diel]
        role(refs, f"Ceramic capacitor {x['value']}, {volt:g} V {diel}, {chip_kw(x['footprint'])}", "mlcc",
             {"cap_F": window(f), "voltage_V": at_least(volt), "dielectric": match(rx, say=diel + " or better")},
             cap_kw(f, int(volt), kw_diel, x["footprint"]))

    # ---------------- input
    role(["J1"], "Bus input terminal block, 2 way, 7.5 mm, 600 V", "connector",
         {"positions": window(2), "voltage_V": at_least(vbus), "current_A": at_least(1), "pitch_mm": window(7.5, 0.01),
          "orientation": match(r"horizontal", say="horizontal with the board")},
         ["691404910002B", "terminal block 2 position 7.50mm"], mpn=r"691404910002B?$",
         notes=[f"Carries the bus, up to {vbus} V DC: the catalogue voltage rating (usually the UL rating) must cover it. "
                "The 7.5 mm screw blocks with KiCad footprints (MetzConnect Type 171 and 175) are listed at 300 V; the in-stock 600 V blocks "
                "have no KiCad footprint. The board's footprint is drawn for this Würth part (gen_fp.py), so only it fits."],
         check=["footprint against a sample: the drawing's PCB-layout view is not to scale (gen_fp.py j1_footprint)"])
    x = parts["RF1"]
    role(["RF1"], "Fusible input resistor 10 Ω, 1 W, axial", "resistor",
         {"resistance_ohm": window(val(x["value"].split()[0])), "power_W": at_least(1.0), "features": match(r"fusible", say="fusible")},
         ["fusible resistor 10 ohm 1W", "RES 10 OHM 1W AXIAL fusible"],
         check=[f"opens safely at {vbus} V DC on a fault (fusing characteristic and voltage on the datasheet)"])
    role(["C1"], "Input bulk capacitor 4.7 µF 450 V", "elco",
         {"cap_F": window(4.7e-6, 0.01), "voltage_V": at_least(vbus)},
         ["CAP ALUM 4.7UF 20% 450V RADIAL", "CAP ALUM 4.7UF 450V RADIAL 10X"],
         check=["life at 105 °C ≥ 2000 h"])
    role(["C2"], "Film capacitor 100 nF 630 V, 15 mm pitch", "film_cap",
         {"cap_F": window(100e-9, 0.01), "voltage_V": at_least(630), "dielectric": match(r"polypropylene|polyester", say="PP or PET film")},
         ["CAP FILM 0.1UF 630VDC RADIAL", "0.1uF 630V film capacitor 15mm"])
    # ---------------- start-up and supply
    n_st = 3
    R(["R1", "R2", "R3"], 0.25, 5, v=vbus / n_st * 1.25)
    role(["C3"], "VDD capacitor 22 µF 25 V, SMD can 5 × 5.4", "elco",
         {"cap_F": window(22e-6, 0.01), "voltage_V": at_least(25)}, ["CAP ALUM 22UF 20% 25V SMD", "22uF 25V aluminum electrolytic SMD 5x5.4"])
    C(["C4"], 50, "X7R", "X7R")
    role(["D3"], "Signal diode 1N4148W, SOD-123", "diode", {"vrrm_V": at_least(75)}, ["1N4148W", "1N4148W SOD-123"], mpn=r"1N4148W")
    R(["R4"], 0.1, 5, kw_watt=0.125)
    role(["D4"], "Zener 15 V 500 mW, SOD-123", "zener",
         {"vz_V": window(15, 0.001), "power_W": at_least(0.5), "tolerance_pct": at_most(5)},
         ["DIODE ZENER 15V 500MW SOD123", "zener 15V SOD-123"])
    role(["U1"], "PWM controller UCC28C44, SOIC-8", "ic", {}, ["UCC28C44D", "UCC28C44DR", "UCC28C44QDRQ1"], mpn=r"UCC28C44(Q)?DR?(Q1)?$",
         notes=["UCC28C44D (tube) is obsolete. The automotive UCC28C44QDRQ1 is the same die and pinout, rated −40 to 125 °C. "
                "The commercial UCC38C44 is rated to 70 °C junction only: not for a 40 °C ambient."],
         check=["for the Q1 part: its own datasheet's UVLO, VREF, oscillator and current-sense limits against SLUS458I (the bring-up windows use SLUS458I)"])
    # ---------------- controller passives
    R(["R5"], 0.1, 1, kw_watt=0.125)
    C(["C5"], 50, "C0G", "C0G/NP0")
    C(["C6"], 25, "X7R", "X7R")
    R(["R6"], 0.1, 1, kw_watt=0.125)
    R(["R7"], 0.1, 1, kw_watt=0.125)
    R(["R8"], 0.1, 5, kw_watt=0.125)
    C(["C7"], 25, "X7R", "X7R")
    C(["C8"], 25, "C0G", "C0G/NP0")
    R(["R9"], 0.1, 5, kw_watt=0.125)
    R(["R10"], 0.1, 5, kw_watt=0.125)
    R(["R11"], 0.5, 1)
    R(["R12"], 0.1, 5, kw_watt=0.125)
    C(["C9"], 25, "C0G", "C0G/NP0")
    # ---------------- power stage
    role(["Q1"], "Flyback switch, N-channel MOSFET, TO-247", "mosfet",
         {"vds_V": at_least(o["Vds_pk"] / derate), "id_A": at_least(ipk / 0.8), "technology": {"oneOf": ["Si"]}},
         [f"MOSFET N-CH {v}V TO247" for v in (900, 1000, 1200)],
         notes=["Silicon only: the controller drives the gate from VDD (about 14 V), below the 15 to 18 V SiC parts are specified at.",
                f"Peak drain voltage {o['Vds_pk']} V (450 V bus plus the clamp) at {derate:.0%} derating; peak current {ipk:.3f} A. "
                "The bring-up plan's drain-voltage limit follows the chosen part's rating."],
         check=["gate charge at 10 V ≤ 30 nC (the controller drives it directly)", "Vgs(th) and Rds(on) at 10 V gate drive"],
         basis={"vds_V": f"{o['Vds_pk']} V / {derate:.0%}", "id_A": f"peak primary current {ipk:.3f} A / 0.8"})
    vd1 = vbus + o["Vcl"]
    role(["D1"], "Clamp diode, ultrafast 1000 V, SMA", "diode",
         {"vrrm_V": at_least(vd1 / derate), "if_A": at_least(1.0), "trr_s": at_most(75e-9)},
         ["US1M", "DIODE GEN PURP 1KV 1A SMA ultrafast", "RS1M", "ES1M"],
         check=["reverse recovery ≤ 75 ns if the catalogue does not give it"],
         basis={"vrrm_V": f"{vd1} V blocked / {derate:.0%}"})
    R(["R13", "R14"], 1.0, 5, v=o["Vcl"] / 2 * 1.25)
    C(["C10"], 630, "X7R", "X7R")
    roles[-1]["require"]["dielectric"] = match(r"C0G|NP0|X7R", say="C0G or X7R")
    roles[-1]["keywords"] = ["CAP CER 2200PF 630V 1206", "CAP CER 2200PF 630V C0G/NP0 1206"]
    piv = o["PIV"]
    role(["D2"], "Output rectifier, Schottky 100 V, SMB", "diode",
         {"vrrm_V": at_least(piv / derate), "if_A": at_least(2 * o["Iout"]), "type": {"oneOf": ["Schottky"]}},
         ["DIODE SCHOTTKY 100V 2A SMB", "DIODE SCHOTTKY 100V 3A SMB"],
         check=[f"forward drop at the {max(x['Ipk'] for x in ops) * t1['n']:.1f} A secondary peak"],
         basis={"vrrm_V": f"{piv} V reverse / {derate:.0%}", "if_A": f"twice the {o['Iout']:.2f} A average"})
    n_out = 2
    role(["C11", "C12"], "Output capacitor 470 µF 25 V low ESR, 10 mm", "elco",
         {"cap_F": window(470e-6, 0.01), "voltage_V": at_least(25), "esr_ohm": at_most(p["ESR_mohm"] / 1e3 * n_out),
          "ripple_high_A": at_least(max(x["Isec_rms"] for x in ops) / n_out)},
         ["CAP ALUM 470UF 20% 25V RADIAL", "CAP ALUM 470UF 25V RADIAL low ESR"],
         basis={"esr_ohm": f"bank of {n_out}: {p['ESR_mohm']} mΩ each × {n_out}", "ripple_high_A": "secondary RMS current shared by two"})
    R(["R15"], 0.25, 5)
    role(["J2"], "Output terminal block, 2 way, 5.08 mm (Phoenix MKDS 1,5/2-5,08)", "connector", {"positions": window(2)},
         ["1715721"], mpn=r"1715721$")
    # ---------------- T1: bought parts (it is wound in-house)
    core = t1["core"]
    for i, (code, what, n) in enumerate(((core["order_core_gapped"], "T1 core half, gapped 0.50 mm, N87", 1),
                                         (core["order_core_ungapped"], "T1 core half, ungapped, N87", 1),
                                         (t1["former"]["code"], "T1 coil former, 10 pin horizontal", 1),
                                         (t1["yoke"].split("×")[1].split()[0], "T1 clip", int(t1["yoke"].split("×")[0])))):
        roles.append({"role": f"aux.t1.{i}", "ref": "T1", "refs": [], "qty": n, "category": "magnetics_part", "desc": what, "require": {},
                      "keywords": [code], "mpn": re.escape(code) + "$", "notes": ["for winding T1 (magnetics/flyback/T1-winding-spec.md)"], "check": []})
    covered = {r for x in roles for r in x["refs"]}
    skipped = {r: parts[r]["footprint"] for r in parts if r not in covered}
    expected_skips = {"T1"} | {r for r in parts if r.startswith("TP")}
    if set(skipped) != expected_skips:
        sys.exit(f"bom.py: parts without a requirement: {sorted(set(skipped) - expected_skips)}")
    return {"kind": "board-parts-requirements", "version": 1, "study": "aux-flyback", "board": "hardware/kicad/aux-flyback",
            "generated": date.today().isoformat(), "build_qty": 5, "rules": {}, "parts": roles,
            "not_bought": {"T1": "wound in-house from the parts listed under T1; wire: 0.20 mm and 0.56 mm grade 2 enamelled copper",
                           **{r: "test point: a bare pad, nothing to fit" for r in sorted(skipped) if r.startswith("TP")}}}


def req():
    d = build()
    REQ.parent.mkdir(parents=True, exist_ok=True)
    REQ.write_text(json.dumps(d, indent=1, ensure_ascii=False))
    print(f"wrote {REQ.relative_to(ROOT)}: {len(d['parts'])} lines for {sum(len(r['refs']) for r in d['parts'])} placed parts plus T1's parts")


def apply():
    """Chosen parts into chosen-parts.json, keyed by reference. An approved choice stays; a new proposal is noted beside it."""
    sel = json.loads(SEL.read_text())
    rq = {r["role"]: r for r in json.loads(REQ.read_text())["parts"]}
    old = json.loads(CHOSEN.read_text()) if CHOSEN.exists() else {"parts": {}}
    out, problems = {}, []
    for r in sel:
        role = rq[r["role"]]
        top = next((c for c in r["candidates"] if c["status"] != "fails"), None)
        key = role["role"]
        prev = old["parts"].get(key)
        if prev and prev.get("approved_by"):
            if top and top["mpn"] != prev["mpn"]:
                prev["new_proposal"] = top["mpn"]
            out[key] = prev
            continue
        if top and top.get("moq_over"):
            problems.append(f"{role['ref'] or key}: {top['mpn']} is sold in {top['moq']} minimum (no cut tape in the results)")
        if top is None:
            problems.append(f"{role['ref'] or key}: no part fits ({r['candidates'][0]['fails'][0] if r['candidates'] else 'nothing returned'})")
            continue
        v = top["values"]
        out[key] = {"refs": role["refs"], "desc": role["desc"], "qty": top["n_board"], "manufacturer": top["manufacturer"], "mpn": top["mpn"],
                    "vendor": top["vendor"], "vendor_pn": top["vendor_pn"], "unit_price": top["unit_price"], "moq": top.get("moq", 1), "currency": top["currency"],
                    "stock": top["stock"], "status": top["status"], "to_check": top["unverified"] + role.get("check", []), "datasheet": top["datasheet"],
                    "url": top["url"], "values": {k: v[k] for k in v if v[k] is not None and k not in ("features",)}, "approved_by": ""}
    CHOSEN.write_text(json.dumps({"kind": "aux-flyback-chosen-parts", "from": SEL.name, "date": date.today().isoformat(),
                                  "note": "Proposals until an engineer fills in approved_by. Regenerate with bom.py apply after a parts search.",
                                  "parts": out}, indent=1, ensure_ascii=False))
    total = sum((x["unit_price"] or 0) * x["qty"] for x in out.values())
    cur = next((x["currency"] for x in out.values() if x.get("currency")), "")
    print(f"wrote {CHOSEN.name}: {len(out)} lines chosen, {total:.0f} {cur} per board at 5 boards")
    for pr in problems:
        print("  NO PART:", pr)
    return 1 if problems else 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "req":
        req()
    elif cmd == "apply":
        sys.exit(apply())
    else:
        sys.exit(__doc__)
