"""The power board's purchasing BOM: one requirement per line, from the workbench's ratings and this board's footprints.

  python3 bom.py req      writes parts/requirements/power-stage.parts.json from design.json and study-power.json
  cd ../../../parts && uv run python select_parts.py requirements/power-stage.parts.json      (live Digi-Key search)
  python3 bom.py apply    reads parts/out/power-stage.selection.json, writes chosen-parts.json

Ratings come from the workbench's parts requirements (study-power.json "parts", the same limits and reasons as the study's
BOM); the board adds the exact value and the package its footprint accepts, so a part that does not fit is refused.
Helpers (footprint fit, chip resistor and capacitor searches, apply) are the aux board's, in hardware/kicad/aux-flyback/bom.py.
"""
import importlib.util
import json
import re
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
_spec = importlib.util.spec_from_file_location("aux_bom", HERE.parent / "aux-flyback" / "bom.py")
A = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(A)
window, at_least, at_most, match, val, chip_kw, res_kw, cap_kw = A.window, A.at_least, A.at_most, A.match, A.val, A.chip_kw, A.res_kw, A.cap_kw
REQ = ROOT / "parts" / "requirements" / "power-stage.parts.json"
SEL = ROOT / "parts" / "out" / "power-stage.selection.json"
CHOSEN = HERE / "chosen-parts.json"


def fit(footprint):
    """The aux board's footprint rules, plus the footprints only this board uses."""
    lib, fp = footprint.split(":")
    if lib == "power-stage":
        return {}  # in-house magnetics: no catalogue part
    m = re.match(r"CP_Radial_D([\d.]+)mm_P([\d.]+)mm_SnapIn", fp)
    if m:
        return {"dia_mm": at_most(float(m.group(1))), "pitch_mm": window(float(m.group(2)), 0.03),
                "package": match(r"snap", say="snap-in can")}
    m = re.match(r"(?:RV|C)_Disc_D([\d.]+)mm_W([\d.]+)mm_P([\d.]+)mm", fp)
    if m:
        return {"pitch_mm": window(float(m.group(3)), 0.04), "package": match(r"disc|radial", say="disc, radial leads")}
    if fp.startswith("SOIC-16W_7.5x10.3mm"):
        return {"package": match(r"16-SOIC \(0\.295|SOIC-16W|16-SOIC.*7\.50mm", say="SOIC-16, 7.5 mm body")}
    if fp.startswith("SOT-23"):
        return {"package": match(r"SOT-23|TO-236", no=[r"SOT-23-[5-8]"], say="SOT-23-3")}
    return A.fit(footprint)


def build():
    design = json.loads((HERE / "design.json").read_text())
    study = json.loads((HERE / "study-power.json").read_text())
    wb = {r["role"]: r for r in study["parts"]}
    parts = {x["ref"]: x for x in design["parts"]}
    roles = []

    def role(refs, desc, category, require, keywords, notes=(), check=(), mpn=None, qty=None, basis=None, wbrole=None):
        fp = parts[refs[0]]["footprint"]
        req, bas = {}, {}
        if wbrole:  # the study's ratings for this part, with their reasons
            w = wb[wbrole]
            req.update({k: v for k, v in w["require"].items() if not k.startswith("total_")})
            bas.update(w.get("basis", {}))
            notes = list(w.get("notes", [])) + list(notes)
        req.update(fit(fp))
        req.update(require)
        bas.update(basis or {})
        bas.setdefault("design", parts[refs[0]]["basis"])
        r = {"role": "pwr." + refs[0].lower(), "ref": ", ".join(refs), "refs": list(refs), "qty": qty or len(refs), "category": category,
             "desc": desc, "footprint": fp, "require": req, "keywords": keywords, "notes": list(notes), "check": list(check), "basis": bas}
        if mpn:
            r["mpn"] = mpn
        roles.append(r)

    def refs_like(pred):
        return [p["ref"] for p in design["parts"] if pred(p)]

    # ---------------- mains input, EMI filter, inrush
    role(["J1"], "Mains terminal block, 3 way, 7.5 mm, Phoenix 1987960", "connector",
         {"positions": window(3), "voltage_V": at_least(277), "current_A": at_least(16), "pitch_mm": window(7.5, 0.01)},
         ["1987960", "TERM BLK 3P SIDE ENT 7.5MM PCB"], mpn=r"^1987960$",
         notes=["7.5 mm pitch, not 5.08 mm: 5.08 mm leaves 2.5 mm of copper between the earth and neutral pads, under the 3.2 mm "
                "creepage basic insulation needs (hvrules.py). TE 282854-3 (17.5 A, 1393 in stock) is the alternative."],
         check=["pin positions and hole size against the board's 7.5 mm land pattern (KiCad RND 205-00068)",
                "UL rating 300 V covers 277 V mains; wire 12-20 AWG takes 2.5 mm² mains leads"])
    role(["F1"], "Mains fuse 16 A time-delay, 6.3 × 32 mm", "fuse",
         {"package": match(r"3AB|3AG|1/4\" x 1-1/4\"|6\.3 ?x ?32", say="6.3 × 32 mm (1/4\" × 1-1/4\")")}, ["fuse 16A 400VAC", "fuse 16A 500VAC"],
         wbrole="emi.fuse", check=["breaking capacity against the installation's prospective short-circuit current"])
    role(["RV1"], "Mains varistor, 14 mm disc, 7.5 mm pitch", "varistor", {}, ["varistor 320VAC 14mm", "varistor 300VAC 14mm"], wbrole="emi.mov",
         check=["clamping voltage at the design surge: the study's check emi.clamp fails (OPEN, Aman)", "disc thickness fits the 6.4 mm footprint"])
    role(["CX1", "CX2"], "X2 capacitor 1.5 µF, 27.5 mm pitch", "safety_cap", {"cap_F": window(1.5e-6, 0.01)}, ["CAP FILM 1.5UF 10% 310VAC RADIAL", "155MKP275K"], wbrole="emi.cx")
    role(["CY1", "CY2", "CY3", "CY4"], "Y capacitor 3.3 nF, disc, 7.5 mm pitch", "safety_cap", {"cap_F": window(3.3e-9, 0.01)},
         ["CAP CER 3300PF 300VAC Y2 RADIAL", "3.3nF Y1 ceramic disc capacitor 7.5mm"], wbrole="emi.cy")
    role(["RT1"], "Inrush NTC 12 Ω, ≥ 108 J, 21 mm disc, 10 mm pitch", "ntc", {}, ["inrush current limiter 12 ohm", "NTC thermistor inrush 12R 21mm"], wbrole="emi.ntc",
         check=["steady current rating at least the 12 A line current is not needed (the relay bypasses it), but it must survive a start with the relay failed open"])
    role(["K1"], "NTC bypass relay, Omron G2RL-1-E, 12 V coil", "relay", {}, ["G2RL-1-E DC12", "G2RL-1-E 12VDC"], mpn=r"G2RL-1-E.*(DC12|12)", wbrole="emi.relay",
         check=["coil resistance 360 Ω at 12 V (R3 is sized from it)"])
    role(["R1", "R2"], f"X-capacitor discharge resistor {parts['R1']['value']}Ω, 2512", "resistor", {"resistance_ohm": window(val(parts["R1"]["value"])), "tolerance_pct": at_most(5)},
         res_kw(val(parts["R1"]["value"]), parts["R1"]["footprint"], 1, 1), wbrole="emi.rdis",
         check=["working voltage ≥ 245 V (not in the catalogue: datasheet)", "discharge standard: IEC 60335-1 asks 34 V within 1 s (OPEN, Aman)"])
    # ---------------- switches, all TO-247-3 on the edge heatsink
    role(["Q1", "Q2", "Q3", "Q4"], "PFC fast-leg switch, SiC MOSFET, TO-247-3", "mosfet", {}, ["SiC MOSFET N-CH 650V TO247-3", "SiC MOSFET 650V TO-247-3", "SiC MOSFET 750V TO-247-3"],
         wbrole="pfc.fast", check=["gate drive: 18 V on / 0 V off from the UCC21520 is within the part's recommended range", "body-diode reverse recovery charge (hard-commutated)"])
    role(["Q5", "Q6"], "PFC line-frequency leg switch, Si superjunction, TO-247-3", "mosfet", {"technology": {"oneOf": ["Si"]}},
         ["MOSFET N-CH 600V TO247-3 CoolMOS", "MOSFET N-CH 650V TO-247-3 superjunction"], wbrole="pfc.slow")
    role(["Q20", "Q21"], "Inverter switch, Si superjunction, TO-247-3", "mosfet", {"technology": {"oneOf": ["Si"]}},
         ["MOSFET N-CH 600V TO247-3 CoolMOS", "MOSFET N-CH 650V TO-247-3 superjunction"], wbrole="hb.sw",
         check=["output charge Qoss ≤ 100 nC (the study's zero-voltage switching check assumes it)"])
    # ---------------- capacitors
    cb = [r for r in refs_like(lambda p: p.get("role") == "pfc.cbulk")]
    w = wb["pfc.cbulk"]["require"]
    role(cb, "Bulk capacitor 470 µF 450 V, snap-in Ø30, 10 mm", "elco",
         {"cap_F": window(470e-6, 0.01), "voltage_V": at_least(450), "ripple_low_A": at_least(w["total_ripple_A"]["min"] / len(cb))},
         ["CAP ALUM 470UF 20% 450V SNAP", "470uF 450V snap-in 30x"], wbrole="pfc.cbulk",
         basis={"ripple_low_A": f"{w['total_ripple_A']['min']:.2f} A at 100 Hz shared by {len(cb)}"}, check=["life at 105 °C ≥ 3000 h", "height ≤ 49 mm (enclosure)"])
    role(["C14", "C15"], "Film capacitor 470 nF 630 V PP, 22.5 mm pitch", "film_cap",
         {"cap_F": window(470e-9, 0.01), "voltage_V": at_least(630), "dielectric": match(r"polypropylene", say="polypropylene")},
         ["CAP FILM 0.47UF 630VDC RADIAL", "0.47uF 630V polypropylene 22.5mm"])
    w = wb["hb.cdc"]["require"]
    role(["C30", "C31"], "DC-link film capacitor 6.8 µF, 27.5 mm pitch", "film_cap",
         {"cap_F": window(6.8e-6, 0.01), "ripple_A": at_least(w["total_ripple_A"]["min"] / 2)},
         ["CAP FILM 6.8UF 630VDC RADIAL", "6.8uF 600V film capacitor 27.5mm"], wbrole="hb.cdc",
         basis={"ripple_A": f"{w['total_ripple_A']['min']:.1f} A switching current shared by two"}, check=["ripple current rating at 27 kHz, if the catalogue does not give it"])
    w = wb["hb.cres"]["require"]
    role(["C20", "C21"], "Resonant capacitor 0.22 µF ≥ 725 V PP, 37.5 mm pitch", "film_cap",
         {"cap_F": window(0.22e-6, 0.01), "ripple_A": at_least(w["total_ripple_A"]["min"])},
         ["CAP FILM 0.22UF 5% 1.25KVDC RADIAL", "CAP FILM 0.22UF 5% 1.6KVDC RADIAL", "B32656A7224J000"], wbrole="hb.cres",
         basis={"ripple_A": f"{w['total_ripple_A']['min']:.1f} A rms in each capacitor of the split pair"},
         notes=["TDK B32656A7224J000 (high-pulse series for resonant circuits, 1250 V DC / 500 V AC, 42 × 14 mm, 2197 in stock) is the alternative if "
                "the proposal's datasheet does not give 9.7 A rms at 27 kHz."],
         check=["AC voltage rating at 27 kHz: 384 V peak resonant (272 V rms) on each", "rms current rating at 27 kHz"])
    # ---------------- drivers, sensors, small semiconductors
    role(["U1", "U2", "U3", "U4"], "Isolated dual gate driver UCC21520DW, SOIC-16W", "gate_driver", {}, ["UCC21520ADWR", "UCC21520DWR"], mpn=r"UCC21520A?DWR?$",
         notes=["One per leg: channel A high side (bootstrap), channel B low side. The study asked for one driver for the inverter; the PFC legs need three more."],
         check=["UVLO: the A version's output cut-out is lower than the standard part's 8 V; check it against each switch's minimum gate voltage, and that the "
                "control board holds PWM off below about 15 V on the 18 V rail"])
    role(["U5", "U6"], "Current sensor ACS724LLCTR-30AB, SOIC-8", "ic", {}, ["ACS724LLCTR-30AB-T"], mpn=r"ACS724LLCTR-30AB(-T)?$")
    role(["U7"], "Current sensor ACS732KLATR-40AB, SOIC-16W", "ic", {}, ["ACS732KLATR-40AB-T"], mpn=r"ACS732KLATR-40AB(-T)?$",
         notes=["Digi-Key lists it as discontinued but holds stock: bought for the prototypes. For production, replace it with a current transformer "
                "or a sensor in active supply with at least 1 MHz bandwidth."],
         check=["PROGRAM pin: tied to ground here; confirm on the datasheet", "fault threshold from VOC: set R36/R37 for the trip current"],
         )
    roles[-1].update(accept_lifecycle=["Discontinued at DigiKey"], accept_reason="prototype quantity in stock; production needs a replacement")
    boot = refs_like(lambda p: p["ref"].startswith("D") and p["value"] in ("1000V fast",) or "bootstrap diode" in p["basis"])
    role(boot, "Bootstrap diode, ultrafast 1000 V, SMA", "diode", {"vrrm_V": at_least(600), "if_A": at_least(1.0), "trr_s": at_most(75e-9)},
         ["US1M", "DIODE GEN PURP 1KV 1A SMA ultrafast", "RS1M"], check=["reverse recovery ≤ 75 ns if the catalogue does not give it"])
    role(["D30"], "Signal diode 1N4148W, SOD-123", "diode", {"vrrm_V": at_least(75)}, ["1N4148W", "1N4148W SOD-123"], mpn=r"1N4148W")
    role(["Q30"], "N-MOSFET 2N7002, SOT-23", "mosfet", {"vds_V": at_least(60)}, ["2N7002", "2N7002 SOT-23"], mpn=r"^2N7002(-7-F|LT1G|-TP|,215|K)?$")
    # ---------------- connectors
    role(["J3"], "Bus output terminal block to the aux board, Würth 691404910002B", "connector", {"positions": window(2), "voltage_V": at_least(450)},
         ["691404910002B"], mpn=r"691404910002B?$", check=["footprint against a sample (the aux board's open item)"])
    role(["J4"], "18 V input terminal block, 2 way, 5.08 mm (Phoenix MKDS 1,5/2-5,08)", "connector", {"positions": window(2)}, ["1715721"], mpn=r"1715721$")
    role(["J5"], "Box header 2 × 13, 2.54 mm, vertical", "connector", {"positions": window(26)},
         ["302-S261"], mpn=r"^302-S261$", check=["fits the KiCad IDC 2 × 13 box-header footprint"])
    role(["J6"], "JST XH 2 way header, vertical", "connector", {"positions": window(2)}, ["B2B-XH-A(LF)(SN)", "B2B-XH-A"], mpn=r"B2B-XH-A")
    # ---------------- chip resistors and capacitors, grouped by value and footprint
    chips = {}
    for p in design["parts"]:
        if p["symbol"] in ("Device:R", "Device:C") and p["footprint"].startswith(("Resistor_SMD", "Capacitor_SMD")) and p["ref"] not in ("R1", "R2"):
            chips.setdefault((p["symbol"], p["value"], p["footprint"], p.get("rating", "")), []).append(p["ref"])
    for (sym, value, fp, rating), refs in chips.items():
        if sym == "Device:R":
            ohm = val(value)
            watt = {"0805": 0.125, "1206": 0.25, "2512": 1.0}[chip_kw(fp)]
            tol = 1 if "1%" in rating else 5
            v = re.search(r"≥ (\d+) V", rating)
            role(refs, f"Resistor {value}Ω, {chip_kw(fp)}", "resistor", {"resistance_ohm": window(ohm), "power_W": at_least(watt), "tolerance_pct": at_most(tol)},
                 res_kw(ohm, fp, tol, watt), check=[f"working voltage ≥ {v.group(1)} V (not in the catalogue: datasheet)"] if v else [])
        else:
            f = val(value)
            volt = int(re.search(r"(\d+) V", rating).group(1)) if re.search(r"(\d+) V", rating) else 50
            role(refs, f"Ceramic capacitor {value}, {volt} V X7R, {chip_kw(fp)}", "mlcc",
                 {"cap_F": window(f), "voltage_V": at_least(volt), "dielectric": match(r"X7R|X7S|X8R|X8L", say="X7R or better")}, cap_kw(f, volt, "X7R", fp))
    # ---------------- bought for the board, not placed on it
    roles.append({"role": "pwr.f1.clip", "ref": "F1", "refs": [], "qty": 2, "category": "connector", "desc": "Fuse clip 6.3 mm (Littelfuse 102071 footprint)",
                  "require": {}, "keywords": ["01020071Z", "fuse clip 6.3mm PCB"], "mpn": r"0102007[01]Z?$", "notes": ["two clips hold F1"], "check": ["current rating ≥ 16 A"]})
    covered = {r for x in roles for r in x["refs"]}
    skipped = sorted(r for r in parts if r not in covered)
    made = {"L1": "differential-mode choke, wound in-house (no 150 µH / 15 A choke is stocked)", "L2": "differential-mode choke, wound in-house",
            "L3": "common-mode choke, wound in-house (not sized yet)", "L10": "PFC inductor, wound in-house", "L11": "PFC inductor, wound in-house",
            "H1": "earth bond: M4 screw, serrated washer and ring lug from the mechanical kit", "J20": "coil terminal: M4 screw and ring lug from the mechanical kit",
            "J21": "coil terminal: M4 screw and ring lug from the mechanical kit"}
    made.update({r: "test point: a bare pad, nothing to fit" for r in skipped if r.startswith("TP")})
    if set(skipped) != set(made):
        sys.exit(f"bom.py: parts without a requirement: {sorted(set(skipped) - set(made))}")
    return {"kind": "board-parts-requirements", "version": 1, "study": "power-stage", "board": "hardware/kicad/power-stage",
            "generated": date.today().isoformat(), "build_qty": 5, "rules": {}, "parts": roles, "not_bought": made,
            "mechanical": ["heatsink 150 × 40 × 45 mm extruded (study mech: ≤ 1.88 K/W needed)", "8 insulating pads and screws for TO-247",
                           f"fan ≥ {study['mech']['fan']['cfm_needed']:.0f} cfm free-air, 80 mm (not chosen)", "NTC on the heatsink, wired to J6"]}


def req():
    d = build()
    REQ.write_text(json.dumps(d, indent=1, ensure_ascii=False))
    print(f"wrote {REQ.relative_to(ROOT)}: {len(d['parts'])} lines for {sum(len(r['refs']) for r in d['parts'])} placed parts")


def apply():
    A.REQ, A.SEL, A.CHOSEN = REQ, SEL, CHOSEN
    rc = A.apply()
    d = json.loads(CHOSEN.read_text())
    d["kind"] = "power-stage-chosen-parts"
    CHOSEN.write_text(json.dumps(d, indent=1, ensure_ascii=False))
    return rc


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "req":
        req()
    elif cmd == "apply":
        sys.exit(apply())
    else:
        sys.exit(__doc__)
