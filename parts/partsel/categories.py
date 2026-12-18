"""Per part category: how to read each required quantity out of a catalogue record, and what to search for.

Parameter names are matched loosely (case-insensitive regular expressions on the vendor's parameter name), so the
same table serves Digi-Key's names and close variants. A requirement whose parameter is not found is reported as
'unverified' for that part, never as met.
"""
import math
import re

from . import units as U


def _param(prod, patterns):
    """The first pattern wins, whatever order the vendor lists its parameters in."""
    for pat in patterns:
        for name, text in prod.params.items():
            if re.search(pat, name, re.I):
                return text
    return None


def num(patterns, unit):
    def get(prod):
        t = _param(prod, patterns)
        if t is None:
            return None
        if unit == "%":
            return U.percent(t)
        if unit == "kV/us":
            return U.slew_kV_us(t)
        if unit == "h":
            return U.hours(t)
        if unit == "count":
            return U.count(t)
        if unit == "plain":
            return U.plain(t)
        return U.first(t, unit)
    return get


def text(patterns, classify, also_description=False):
    """Text parameter mapped to a class name by classify(text) -> str or None."""
    def get(prod):
        t = _param(prod, patterns)
        if t is None and also_description:
            t = prod.description
        return classify(t) if t is not None else None
    return get


def fet_tech(t):
    s = t.lower()
    if "gan" in s or "gallium" in s:
        return "GaN"
    if "sic" in s or "silicon carbide" in s:
        return "SiC"
    if "mosfet" in s or "metal oxide" in s or "si" in s:
        return "Si"
    return None


def safety_classes(t):
    """'X1, Y2' -> 'X1,Y2' (all classes found; a requirement matches if any is allowed)."""
    found = re.findall(r"\b([XY][12])\b", t or "")
    return ",".join(dict.fromkeys(found)) or None


def dielectric(t):
    s = (t or "").lower()
    if "polypropylene" in s:
        return "Polypropylene"
    if "polyester" in s or "polyethylene terephthalate" in s:
        return "Polyester"
    return t.strip() or None


def diode_type(t):
    s = (t or "").lower()
    if "schottky" in s:
        return "Schottky"
    if "fast" in s or "ultrafast" in s or "recovery" in s or "standard" in s:
        return "Fast recovery"
    return None


def raw(patterns):
    """Parameter text as the vendor gives it (several patterns: all found, joined with ' | ')."""
    def get(prod):
        found = []
        for pat in patterns:
            for name, t in prod.params.items():
                if re.search(pat, name, re.I) and t and t != "-" and t not in found:
                    found.append(t)
        return " | ".join(found) or None
    return get


def size(label):
    """One labelled size in mm from 'Size / Dimension' ('Dia', 'L', 'W')."""
    def get(prod):
        return U.dims(_param(prod, [r"^size / dimension$"]) or "").get(label)
    return get


def mm_of(patterns):
    def get(prod):
        v = U.mm(_param(prod, patterns) or "")
        return v[0] if v else None
    return get


# where a part sits on the board: checked against the footprint it has to fit
GEOMETRY = {
    "package": raw([r"^package / case$", r"^supplier device package$"]),
    "mounting": raw([r"^mounting type$"]),
    "pitch_mm": mm_of([r"^lead spacing$", r"^pitch$"]),
    "dia_mm": size("Dia"),
    "length_mm": size("L"),
    "width_mm": size("W"),
    "height_mm": mm_of([r"^height - seated", r"^height$", r"^thickness"]),
    "features": raw([r"^features$", r"^composition$", r"^ratings$", r"^applications$"]),
}

CAP = num([r"^capacitance$"], "F")
CATEGORIES = {
    "mosfet": {
        "vds_V": num([r"drain to source voltage", r"vdss"], "V"),
        "id_A": num([r"current - continuous drain", r"^id\b"], "A"),
        "rds_ohm": num([r"^rds on"], "ohm"),  # anchored: "Drive Voltage (Max Rds On, Min Rds On)" also contains "rds on"
        "technology": text([r"^technology$"], fet_tech, also_description=True),
    },
    "zener": {
        "vz_V": num([r"voltage - zener"], "V"),
        "power_W": num([r"^power - max"], "W"),
        "tolerance_pct": num([r"^tolerance$"], "%"),
    },
    "mlcc": {
        "cap_F": CAP,
        "voltage_V": num([r"^voltage - rated"], "V"),
        "dielectric": raw([r"^temperature coefficient$"]),
        "tolerance_pct": num([r"^tolerance$"], "%"),
    },
    "connector": {
        "positions": num([r"positions per level", r"number of positions"], "count"),
        "voltage_V": num([r"^voltage"], "V"),
        "current_A": num([r"^current"], "A"),
        "orientation": raw([r"mating orientation"]),
    },
    "magnetics_part": {
        "core": raw([r"supplier device package"]),
        "material": raw([r"^material$"]),
    },
    "ic": {
        "duty_max": raw([r"duty cycle"]),
    },
    "diode": {
        "vrrm_V": num([r"voltage - dc reverse", r"vrrm", r"reverse voltage"], "V"),
        "if_A": num([r"current - average rectified", r"average rectified"], "A"),
        "type": text([r"^technology$", r"diode type", r"^speed$"], diode_type, also_description=True),
        "trr_s": num([r"reverse recovery time"], "s"),
        "ifsm_A": num([r"surge", r"ifsm"], "A"),
    },
    "elco": {
        "cap_F": CAP,
        "voltage_V": num([r"voltage - rated", r"rated voltage"], "V"),
        "ripple_low_A": num([r"ripple current @ low", r"ripple current.*120", r"ripple current.*100"], "A"),
        "ripple_high_A": num([r"ripple current @ high", r"ripple current.*k"], "A"),
        "esr_ohm": num([r"^esr", r"equivalent series resistance"], "ohm"),
        "life_h": num([r"lifetime"], "h"),
    },
    "film_cap": {
        "cap_F": CAP,
        "voltage_V": num([r"voltage rating - dc", r"voltage - rated.*dc", r"^voltage rating$", r"voltage - rated"], "V"),
        "voltage_ac_V": num([r"voltage rating - ac", r"voltage - rated.*ac"], "V"),
        "tolerance_pct": num([r"^tolerance$"], "%"),
        "dielectric": text([r"dielectric"], dielectric, also_description=True),
        "ripple_A": num([r"ripple", r"current - rms", r"rms current"], "A"),
        "esr_ohm": num([r"^esr"], "ohm"),
    },
    "safety_cap": {
        "cap_F": CAP,
        "voltage_Vac": num([r"voltage rating - ac", r"voltage - rated.*ac", r"voltage - rated", r"^voltage rating$"], "V"),
        "safety_class": text([r"^ratings$", r"safety"], safety_classes, also_description=True),
    },
    "fuse": {
        "current_A": num([r"current rating"], "A"),
        "voltage_Vac": num([r"voltage rating - ac", r"voltage rating"], "V"),
        "i2t_A2s": num([r"melting i"], "plain"),
        "speed": text([r"response time"], lambda t: "slow" if re.search(r"slow|time.?lag|delay", t, re.I) else ("fast" if re.search(r"fast|quick", t, re.I) else None)),
    },
    "varistor": {
        "vac_V": num([r"maximum ac", r"max ac", r"voltage - ac"], "V"),
        "surge_A": num([r"current - surge", r"surge current", r"peak current"], "A"),
    },
    "ntc": {
        "r25_ohm": num([r"resistance @ 25", r"resistance in ohms @ 25", r"^r @ 25", r"^resistance$"], "ohm"),
        "energy_J": num([r"energy"], "J"),
    },
    "relay": {
        "contact_A": num([r"contact rating"], "A"),
        "contact_Vac": num([r"switching voltage", r"contact rating"], "V"),
    },
    "resistor": {
        "resistance_ohm": num([r"^resistance$"], "ohm"),
        "power_W": num([r"^power"], "W"),
        "voltage_V": num([r"voltage - rated", r"working voltage", r"voltage rating"], "V"),
        "tolerance_pct": num([r"^tolerance$"], "%"),
    },
    "inductor": {
        "inductance_H": num([r"^inductance$"], "H"),
        "current_A": num([r"current rating", r"current - rated"], "A"),
        "dcr_ohm": num([r"dc resistance", r"dcr"], "ohm"),
    },
    "gate_driver": {
        "channels": num([r"number of channels", r"number of drivers"], "count"),
        "cmti_kV_us": num([r"common mode transient"], "kV/us"),
    },
}

E6 = (1.0, 1.5, 2.2, 3.3, 4.7, 6.8)
E12 = (1.0, 1.2, 1.5, 1.8, 2.2, 2.7, 3.3, 3.9, 4.7, 5.6, 6.8, 8.2)


def e_values(lo, hi, series=E12):
    out = []
    d = 10 ** math.floor(math.log10(lo)) if lo > 0 else 1
    while d <= hi * 10:
        for m in series:
            v = m * d
            if lo * 0.999 <= v <= hi * 1.001:
                out.append(v)
        d *= 10
    return out


def capword(v):
    return U.eng(v, "F").replace("µ", "u")


for _fields in CATEGORIES.values():
    for _k, _f in GEOMETRY.items():
        _fields.setdefault(_k, _f)


def lim(req, k, side):
    return (req.get(k) or {}).get(side)


def keywords(role):
    """Search strings for a role. Vendors rank by relevance, so several narrow searches beat one broad one."""
    if role.get("keywords"):
        return list(role["keywords"])  # the requirements file names its own searches (board BOMs, exact part numbers)
    req, cat = role.get("require", {}), role["category"]
    kws = []
    if cat == "mosfet":
        v = U.standard_rating(lim(req, "vds_V", "min") or 0)
        techs = (req.get("technology") or {}).get("oneOf") or ["Si"]
        for t in techs:
            kws.append({"GaN": f"GaN FET {v}V", "SiC": f"SiC MOSFET N-Channel {v}V", "Si": f"MOSFET N-Channel {v}V"}[t])
        if techs == ["Si"]:
            kws.append(f"superjunction MOSFET {v}V")
    elif cat == "diode":
        v = U.standard_rating(lim(req, "vrrm_V", "min") or 0)
        kws += [f"Schottky diode {v}V", f"ultrafast rectifier diode {v}V"]
    elif cat in ("elco", "film_cap"):
        v = U.standard_rating(lim(req, "voltage_V", "min") or 0)
        tot = lim(req, "total_cap_F", "min") or lim(req, "cap_F", "min")
        word = "aluminum electrolytic capacitor" if cat == "elco" else "polypropylene film capacitor"
        if tot:
            for c in e_values(tot / 8, tot, E6)[-4:]:
                kws.append(f"{capword(c)} {v}V {word}")
        kws.append(f"{v}V {word}")
    elif cat == "safety_cap":
        cls = (req.get("safety_class") or {}).get("oneOf", ["X2"])[0]
        lo, hi = lim(req, "cap_F", "min"), lim(req, "cap_F", "max")
        for c in e_values(lo, hi, E12)[-2:] or [hi]:
            kws.append(f"{cls} capacitor {capword(c)} 310VAC")
            kws.append(f"{cls} safety capacitor {capword(c)}")
    elif cat == "fuse":
        a = next((s for s in (1, 2, 3.15, 4, 5, 6.3, 8, 10, 12, 15, 16, 20, 25, 30, 32, 40) if s >= (lim(req, "current_A", "min") or 0)), 40)
        # Mains fuses are catalogued at 250 V or at 400 V and above: nothing at 16 A is listed at 277 or 300 V, so search the
        # classes at or above the mains voltage (a 250 V fuse fails the 277 V rating and is rightly refused).
        v = lim(req, "voltage_Vac", "min") or 250
        kws += [f"fuse {a:g}A {c}VAC" for c in (250, 300, 400, 500, 600) if c >= v][:3]
    elif cat == "varistor":
        kws += [f"varistor {int(lim(req, 'vac_V', 'max') or 320)}VAC", f"varistor {int(lim(req, 'vac_V', 'min') or 275)}VAC"]
    elif cat == "ntc":
        r = lim(req, "r25_ohm", "min") / 0.8 if lim(req, "r25_ohm", "min") else 10
        kws += [f"inrush current limiter {r:g} ohm", f"NTC thermistor inrush {r:g}R"]
    elif cat == "relay":
        a = next((s for s in (5, 8, 10, 12, 16, 20, 25, 30, 40) if s >= (lim(req, "contact_A", "min") or 0)), 40)
        kws += [f"power relay {a}A 277VAC", f"power relay SPST-NO {a}A"]
    elif cat == "resistor":
        r = (lim(req, "resistance_ohm", "min") + lim(req, "resistance_ohm", "max")) / 2
        w = next((s for s in (0.125, 0.25, 0.5, 1, 2, 3, 5) if s >= (lim(req, "power_W", "min") or 0)), 5)
        kws += [f"{U.eng(r).replace('µ', 'u')} ohm resistor {w:g}W", f"high voltage resistor {U.eng(r).replace('µ', 'u')}"]
    elif cat == "inductor":
        L = lim(req, "inductance_H", "min") or 1e-4
        kws += [f"{U.eng(L, 'H').replace('µ', 'u')} {math.ceil(lim(req, 'current_A', 'min') or 1)}A power inductor", "differential mode choke"]
    elif cat == "gate_driver":
        kws += ["isolated half-bridge gate driver", "isolated gate driver 2 channel"]
    return list(dict.fromkeys(kws))
