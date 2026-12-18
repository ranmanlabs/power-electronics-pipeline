"""Checks catalogue parts against a role's requirements and ranks them.

A part is 'meets' only when every requirement was read from the catalogue and satisfied; 'unverified' when nothing
failed but some value is missing from the catalogue (read it from the datasheet); 'fails' otherwise. Lifecycle other
than active counts as a failure. Within a status, parts are ranked by cost per board at the build quantity, then stock.
"""
import math
import re
from dataclasses import dataclass, field

from . import units as U
from .categories import CATEGORIES, keywords

BAD_STATUS = ("obsolete", "discontinued", "not for new design", "last time buy", "end of life", "nrnd")
PARALLEL_KEYS = ("total_cap_F", "total_ripple_A")


@dataclass
class Candidate:
    product: object
    status: str = "meets"
    fails: list = field(default_factory=list)
    unverified: list = field(default_factory=list)
    values: dict = field(default_factory=dict)
    n_board: int = 1
    n_total: int = 1
    unit_price: float = None
    cost_board: float = None
    stock_short: bool = False
    moq: int = 1  # smallest quantity the vendor sells this packaging in
    moq_over: bool = False  # more than the build needs: a full reel, for example

    def key(self):
        order = {"meets": 0, "unverified": 1, "fails": 2}[self.status]
        return (order, self.stock_short, self.moq_over, len(self.unverified), self.cost_board if self.cost_board is not None else math.inf, -self.product.stock)


def _check(name, val, lim, out):
    if "match" in lim:  # text: one of these regular expressions must match (case-insensitive)
        if not any(re.search(m, str(val), re.I) for m in lim["match"]):
            out.append(f"{name} is '{val}', needs {lim.get('say') or ' or '.join(lim['match'])}")
        if lim.get("not") and any(re.search(m, str(val), re.I) for m in lim["not"]):
            out.append(f"{name} is '{val}', excluded ({' or '.join(lim['not'])})")
        return
    if "oneOf" in lim:
        got = set(str(val).split(","))
        if not got & set(lim["oneOf"]):
            out.append(f"{name} is {val}, needs one of {', '.join(lim['oneOf'])}")
        return
    if lim.get("min") is not None and val < lim["min"] * (1 - 1e-9):
        out.append(f"{name} {U.eng(val)} below the {U.eng(lim['min'])} needed")
    if lim.get("max") is not None and val > lim["max"] * (1 + 1e-9):
        out.append(f"{name} {U.eng(val)} above the {U.eng(lim['max'])} allowed")


def _parallel_count(role, c, vals):
    """Number of identical parts in parallel that meets the bank's capacitance and ripple-current totals."""
    req = role["require"]
    cap = vals.get("cap_F")
    ripple = vals.get("ripple_low_A" if role.get("ripple_freq") == "low" else "ripple_high_A") if role["category"] == "elco" else vals.get("ripple_A")
    cmin, cmax = (req.get("total_cap_F") or {}).get("min"), (req.get("total_cap_F") or {}).get("max")
    imin = (req.get("total_ripple_A") or {}).get("min")
    if cap is None:
        c.unverified.append("cap_F")
        return 1
    n = 1
    if cmin:
        n = max(n, math.ceil(cmin / cap - 1e-9))
    if imin:
        if ripple is None:
            c.unverified.append("ripple current")
        else:
            n = max(n, math.ceil(imin / ripple - 1e-9))
    if n > 12:
        c.fails.append(f"needs {n} in parallel (more than 12)")
    if cmax and n * cap > cmax * (1 + 1e-9):
        c.fails.append(f"{n} × {U.eng(cap, 'F')} = {U.eng(n * cap, 'F')} outside the {U.eng(cmin, 'F')} to {U.eng(cmax, 'F')} window")
    if ripple is not None:
        vals["bank_ripple_A"] = n * ripple
    esr = vals.get("esr_ohm")
    if (req.get("esr_ohm") or {}).get("max") is not None:
        if esr is None:
            c.unverified.append("esr_ohm")
        elif esr / n > req["esr_ohm"]["max"]:
            c.fails.append(f"bank ESR {U.eng(esr / n)}Ω above {U.eng(req['esr_ohm']['max'])}Ω")
    vals["bank_cap_F"] = n * cap
    return n


def evaluate(role, product, build_qty):
    fields = CATEGORIES[role["category"]]
    c = Candidate(product)
    vals = {k: f(product) for k, f in fields.items()}
    c.values = vals
    for name, lim in role.get("require", {}).items():
        if name in PARALLEL_KEYS or (role.get("parallel") and name == "esr_ohm"):
            continue
        if name not in fields:
            c.unverified.append(name)  # no catalogue field for it: datasheet check
            continue
        if vals.get(name) is None:
            c.unverified.append(name)
            continue
        _check(name, vals[name], lim, c.fails)
    if role.get("mpn") and not re.match(role["mpn"], product.mpn or "", re.I):
        c.fails.append(f"part number {product.mpn} is not {role['mpn']}")
    c.n_board = _parallel_count(role, c, vals) if role.get("parallel") else int(role.get("qty", 1))
    st = (product.status or "").lower()
    if any(b in st for b in BAD_STATUS):
        if any(a.lower() in st for a in role.get("accept_lifecycle", [])):
            c.unverified.append(f"lifecycle: {product.status} (accepted for prototypes: {role.get('accept_reason', 'see the requirement')})")
        else:
            c.fails.append(f"lifecycle: {product.status}")
    c.n_total = c.n_board * build_qty
    c.unit_price = product.unit_price(c.n_total)
    c.cost_board = None if c.unit_price is None else c.unit_price * c.n_board
    c.stock_short = product.stock < c.n_total
    c.moq = min((q for q, _ in product.price_breaks), default=1)
    c.moq_over = c.moq > max(c.n_total, 10)  # up to 10 is a normal cut-tape minimum
    c.status = "fails" if c.fails else ("unverified" if c.unverified else "meets")
    return c


def candidates(role, vendor, build_qty, max_results=100, log=print):
    """Searches one vendor for a role and returns its candidates, best first (duplicates by part number removed)."""
    seen, found = set(), []
    for kw in keywords(role):
        for off in range(0, max_results, 50):
            got = vendor.search(kw, limit=50, offset=off, category=role["category"])
            for p in got:
                k = (p.manufacturer, p.mpn)
                if p.mpn and k not in seen:
                    seen.add(k)
                    found.append(p)
            if len(got) < 50:
                break
    log(f"  {role['role']}: {len(found)} parts from {len(keywords(role))} searches")
    return sorted((evaluate(role, p, build_qty) for p in found), key=Candidate.key)
