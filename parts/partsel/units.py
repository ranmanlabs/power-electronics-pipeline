"""Reading values out of catalogue parameter text such as '650 V', '60A (Tc)', '25mOhm @ 20A, 10V', '0.47 µF', '±5%'."""
import re

PREFIX = {"p": 1e-12, "n": 1e-9, "u": 1e-6, "µ": 1e-6, "μ": 1e-6, "m": 1e-3, "": 1.0, "k": 1e3, "K": 1e3, "M": 1e6, "G": 1e9}
# unit spellings found in catalogues, mapped to a canonical unit
UNIT = {
    "V": "V", "VAC": "V", "VDC": "V", "Vac": "V", "Vdc": "V", "Vrms": "V", "VRMS": "V",
    "A": "A", "Arms": "A",
    "F": "F", "H": "H", "W": "W", "J": "J", "s": "s",
    "Ohm": "ohm", "Ohms": "ohm", "ohm": "ohm", "ohms": "ohm", "Ω": "ohm", "R": "ohm",
}
NUM = r"(\d+(?:\.\d+)?)"
_si = re.compile(NUM + r"\s*([pnuµμmkKMG]?)\s*(VAC|VDC|Vac|Vdc|Vrms|VRMS|Arms|Ohms|Ohm|ohms|ohm|Ω|V|A|F|H|W|J|s)(?![a-zA-Z/])")
_pct = re.compile(r"±?\s*" + NUM + r"\s*%")
_slew = re.compile(NUM + r"\s*([kM]?)V/[µuμ]s")


def values(text, unit):
    """All values in canonical SI units of the given unit ('V', 'A', 'F', 'H', 'W', 'J', 'ohm'), in order of appearance."""
    out = []
    for num, pre, u in _si.findall(text or ""):
        if UNIT.get(u) == unit:
            # 'm' before 'Ohm' is milli; 'M' before 'Ohm' is mega; both fine through PREFIX.
            # Catalogues write '500MW' for 500 mW: no component is rated in megawatts, so M before W is milli.
            out.append(float(num) * (1e-3 if (pre == "M" and u == "W") else PREFIX[pre]))
    return out


def first(text, unit):
    v = values(text, unit)
    return v[0] if v else None


def mm(text):
    """Millimetre figures in catalogue text such as '0.709" L x 0.197" W (18.00mm x 5.00mm)', in order."""
    return [float(x) for x in re.findall(r"(\d+(?:\.\d+)?)\s*mm", text or "")]


def dims(text):
    """Labelled sizes: '0.177" Dia x 0.472" L (4.50mm x 12.00mm)' -> {'Dia': 4.5, 'L': 12.0}."""
    labels = re.findall(r'"\s*(Dia|L|W|H)\b', text or "")
    vals = mm(text)
    return dict(zip(labels, vals)) if len(labels) == len(vals) else {}


def percent(text):
    m = _pct.search(text or "")
    return float(m.group(1)) if m else None


def slew_kV_us(text):
    m = _slew.search(text or "")
    if not m:
        return None
    return float(m.group(1)) * {"": 1e-3, "k": 1.0, "M": 1e3}[m.group(2)]


def hours(text):
    m = re.search(NUM + r"\s*(?:Hrs|Hours|hrs|h)\b", (text or "").replace(",", ""))
    return float(m.group(1)) if m else None


def plain(text):
    """A bare catalogue number such as '1331.2' (Digi-Key lists melting I²t in A²s without the unit)."""
    m = re.search(r"\d+(?:\.\d+)?", (text or "").replace(",", ""))
    return float(m.group(0)) if m else None


def count(text):
    m = re.search(r"\d+", text or "")
    return int(m.group(0)) if m else None


def standard_rating(v, series=(25, 30, 40, 60, 80, 100, 150, 200, 250, 300, 400, 450, 500, 600, 630, 650, 700, 750, 800, 900, 1000, 1200, 1500, 1700, 2000)):
    """The smallest standard voltage class at or above v."""
    for s in series:
        if s >= v:
            return s
    return series[-1]


def eng(v, unit=""):
    """Short engineering notation for reports: 4.3e-07 -> '430n'."""
    if v is None:
        return "–"
    if v == 0:
        return "0" + unit
    for p, s in ((1e9, "G"), (1e6, "M"), (1e3, "k"), (1, ""), (1e-3, "m"), (1e-6, "µ"), (1e-9, "n"), (1e-12, "p")):
        if abs(v) >= p:
            return f"{v / p:.4g}{s}{unit}"
    return f"{v:.3g}{unit}"
