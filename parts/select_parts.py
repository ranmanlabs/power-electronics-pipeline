"""Proposes parts for every role in a workbench parts-requirements file.

  uv run python select_parts.py requirements/<study>.parts.json            live search (needs keys in parts/.env)
  uv run python select_parts.py requirements/<study>.parts.json --offline  only what is already cached
  uv run python select_parts.py requirements/<study>.parts.json --fixtures fictional test catalogue, no network

Writes out/<study>.bom.csv, out/<study>.selection.md and out/<study>.selection.json. Every part is a PROPOSAL:
an engineer checks it against the datasheet and signs it off in the BOM's 'Approved by' column.
"""
import argparse
import csv
import json
import sys
from datetime import date
from pathlib import Path

from partsel import units as U
from partsel.categories import keywords
from partsel.select import candidates
from partsel.vendors import VendorError, load_env
from partsel.vendors.digikey import DigiKey
from partsel.vendors.fixture import Fixture
from partsel.vendors.lcsc import LCSC
from partsel.vendors.mouser import Mouser

HERE = Path(__file__).resolve().parent


def lim_text(lim):
    if "oneOf" in lim:
        return "one of " + ", ".join(lim["oneOf"])
    return ", ".join(s for s in [f"≥ {U.eng(lim['min'])}" if lim.get("min") is not None else "", f"≤ {U.eng(lim['max'])}" if lim.get("max") is not None else ""] if s)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("requirements")
    ap.add_argument("--fixtures", action="store_true", help="use the fictional test catalogue (no network)")
    ap.add_argument("--offline", action="store_true", help="use cached vendor responses only")
    ap.add_argument("--boards", type=int, help="number of boards to buy for (default: from the file)")
    ap.add_argument("--max-results", type=int, default=100, help="results read per search (50 per request)")
    ap.add_argument("--top", type=int, default=5, help="candidates listed per role in the report")
    ap.add_argument("--out", default=str(HERE / "out"))
    a = ap.parse_args(argv)

    req = json.loads(Path(a.requirements).read_text())
    if req.get("kind") not in ("workbench-parts-requirements", "board-parts-requirements"):
        sys.exit("Not a parts-requirements file (from the workbench, or a board's bom.py).")
    boards = a.boards or req.get("build_qty", 5)
    load_env()
    if a.fixtures:
        vendors, xcheck = [Fixture()], None
    else:
        vendors = [v for v in (LCSC(a.offline), DigiKey(a.offline)) if v.configured or a.offline]
        xcheck = Mouser(a.offline)
        if not vendors:
            sys.exit("No vendor configured. Copy parts/.env.example to parts/.env and add the Digi-Key keys "
                     "(or use --fixtures to try the selection on the fictional test catalogue).")
    stem = Path(a.requirements).name.replace(".parts.json", "").replace(".json", "") + (".fixtures" if a.fixtures else "")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    print(f"{req.get('study') or stem}: {len(req['parts'])} roles, buying for {boards} boards, vendors: {', '.join(v.name for v in vendors)}")

    results = []
    for role in req["parts"]:
        r = {"role": role, "candidates": [], "errors": []}
        if not role.get("custom"):
            for v in vendors:
                try:
                    r["candidates"] += candidates(role, v, boards, a.max_results)
                except VendorError as e:
                    r["errors"].append(f"{v.name}: {e}")
                    print(f"  {role['role']}: {v.name}: {e}")
            r["candidates"].sort(key=lambda c: c.key())
            top = r["candidates"][0] if r["candidates"] else None
            if top and xcheck and xcheck.configured and top.status != "fails":
                try:
                    m = [p for p in xcheck.by_mpn(top.product.mpn) if p.mpn.lower() == top.product.mpn.lower()]
                    r["second_source"] = m[0] if m else None
                except VendorError as e:
                    r["errors"].append(f"Mouser: {e}")
        results.append(r)

    write_bom(out / f"{stem}.bom.csv", results, boards)
    write_report(out / f"{stem}.selection.md", req, results, boards, a)
    (out / f"{stem}.selection.json").write_text(json.dumps([to_json(r, a.top) for r in results], indent=1, default=str))
    n_ok = sum(1 for r in results if r["candidates"] and r["candidates"][0].status == "meets")
    n_buy = sum(1 for r in results if not r["role"].get("custom"))
    print(f"Proposed parts that meet every catalogued requirement: {n_ok} of {n_buy} bought roles. Written to {out}/{stem}.*")


def pick(r):
    c = r["candidates"]
    return c[0] if c and c[0].status != "fails" else None


def write_bom(path, results, boards):
    cols = ["Ref", "Qty per board", "Description", "Manufacturer", "MPN", "Vendor", "Vendor PN", "Unit price", "Currency",
            "Cost per board", "Stock", f"Enough stock for {boards} boards", "Check status", "To check on datasheet", "Datasheet", "Approved by"]
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in results:
            role, c = r["role"], pick(r)
            if role.get("custom"):
                w.writerow([role["ref"], role.get("qty", 1), role["desc"], "made in-house", "", "", "", "", "", "", "", "", "custom", "", "", ""])
            elif c is None:
                w.writerow([role["ref"], role.get("qty", 1), role["desc"], "", "", "", "", "", "", "", "", "", "NO PART FOUND", "", "", ""])
            else:
                p = c.product
                w.writerow([role["ref"], c.n_board, role["desc"], p.manufacturer, p.mpn, p.vendor, p.vendor_pn,
                            "" if c.unit_price is None else f"{c.unit_price:.4g}", p.currency, "" if c.cost_board is None else f"{c.cost_board:.2f}",
                            p.stock, "no" if c.stock_short else "yes", "proposed, " + c.status, "; ".join(c.unverified + role.get("check", [])), p.datasheet, ""])


def write_report(path, req, results, boards, a):
    L = [f"# Parts proposal: {req.get('study') or Path(a.requirements).name.replace('.parts.json', '')}", "",
         f"Generated {date.today().isoformat()} from `{Path(a.requirements).name}` (requirements dated {req.get('generated')}), for {boards} boards."
         + (" **Fictional test catalogue: these are not real parts.**" if a.fixtures else ""), "",
         "Every part here is a **proposal**. An engineer checks it against its datasheet (and anything listed under 'to check') and signs it off in the BOM.", ""]
    if req.get("open_checks"):
        L += [f"The study still had {req['open_checks']} open checks when the requirements were written: some limits may change.", ""]
    L += ["| Ref | Part | Proposed | Status | Cost per board | Stock |", "|---|---|---|---|---|---|"]
    for r in results:
        role, c = r["role"], pick(r)
        if role.get("custom"):
            L.append(f"| {role['ref']} | {role['desc']} | made in-house | custom | | |")
        elif c is None:
            L.append(f"| {role['ref']} | {role['desc']} | **none found** | | | |")
        else:
            p = c.product
            L.append(f"| {role['ref']} | {role['desc']} | {c.n_board} × {p.manufacturer} {p.mpn} | {c.status} | "
                     f"{'' if c.cost_board is None else f'{c.cost_board:.2f} {p.currency}'} | {p.stock}{' (short)' if c.stock_short else ''} |")
    L.append("")
    for r in results:
        role = r["role"]
        L += [f"## {role['ref']}: {role['desc']}", ""]
        if role.get("require"):
            L += ["| Requirement | Limit | Basis |", "|---|---|---|"]
            L += [f"| {k} | {lim_text(v)} | {role.get('basis', {}).get(k, '')} |" for k, v in role["require"].items()]
            L.append("")
        for n in role.get("notes", []):
            L.append(f"- {n}")
        for n in role.get("check", []):
            L.append(f"- Check on the datasheet: {n}")
        if role.get("footprint"):
            L.append(f"- Must fit the board's footprint `{role['footprint']}`.")
        if role.get("rule"):
            L.append(f"- Rule: {req.get('rules', {}).get(role['rule'], role['rule'])}")
        if role.get("custom"):
            L += ["", "Made in-house: not searched.", ""]
            continue
        L += ["", "Searched for: " + "; ".join(f"`{k}`" for k in keywords(role)), ""]
        for e in r["errors"]:
            L.append(f"- Error: {e}")
        cs = r["candidates"][: a.top]
        if not cs:
            L += ["No candidates returned.", ""]
            continue
        L += ["| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |", "|---|---|---|---|---|---|---|"]
        for i, c in enumerate(cs, 1):
            p = c.product
            why = "; ".join(c.fails) or ("check: " + ", ".join(c.unverified) if c.unverified else "")
            if c.moq_over:
                why = (why + "; " if why else "") + f"sold in {c.moq} minimum"
            L.append(f"| {i} | [{p.manufacturer} {p.mpn}]({p.url or p.datasheet}) {p.package} | {c.status} | {c.n_board} | "
                     f"{'' if c.cost_board is None else f'{c.cost_board:.2f} {p.currency}'} | {p.stock} | {why} |")
        ss = r.get("second_source")
        if ss:
            L.append(f"\nMouser: {ss.vendor_pn}, {ss.stock} in stock, {ss.unit_price(cs[0].n_total)} {ss.currency} each.")
        n_meet = sum(1 for c in r["candidates"] if c.status == "meets")
        L += ["", f"{len(r['candidates'])} parts checked: {n_meet} meet every catalogued requirement.", ""]
    Path(path).write_text("\n".join(L))


def to_json(r, top):
    return {"role": r["role"]["role"], "ref": r["role"]["ref"], "errors": r["errors"], "candidates": [
        {"manufacturer": c.product.manufacturer, "mpn": c.product.mpn, "vendor": c.product.vendor, "vendor_pn": c.product.vendor_pn,
         "status": c.status, "fails": c.fails, "unverified": c.unverified, "values": c.values, "n_board": c.n_board,
         "unit_price": c.unit_price, "moq": c.moq, "moq_over": c.moq_over, "currency": c.product.currency, "cost_board": c.cost_board, "stock": c.product.stock,
         "lifecycle": c.product.status, "url": c.product.url, "datasheet": c.product.datasheet} for c in r["candidates"][:top]]}


if __name__ == "__main__":
    main()
