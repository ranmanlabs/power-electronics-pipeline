import csv
import json
from pathlib import Path

import pytest

from partsel import units as U
from partsel.select import candidates, evaluate
from partsel.vendors.digikey import parse as dk_parse
from partsel.vendors.fixture import Fixture
from partsel.vendors.mouser import parse as ms_parse

HERE = Path(__file__).parent
REQ = json.loads((HERE / "fixtures" / "requirements.json").read_text())
ROLE = {r["role"]: r for r in REQ["parts"]}


def best(role, boards=5):
    return candidates(ROLE[role], Fixture(), boards, log=lambda *_: None)


@pytest.mark.parametrize("text,unit,want", [
    ("650 V", "V", 650), ("60A (Tc)", "A", 60), ("25mOhm @ 20A, 10V", "ohm", 0.025), ("0.47 µF", "F", 0.47e-6), ("4.7uF", "F", 4.7e-6),
    ("1.2 kV", "V", 1200), ("310VAC", "V", 310), ("115 kOhms", "ohm", 115e3), ("2.5mH", "H", 2.5e-3), ("6500A", "A", 6500), ("0.6 W, 3/5W", "W", 0.6)])
def test_units(text, unit, want):
    assert U.first(text, unit) == pytest.approx(want)


def test_units_other():
    assert U.percent("±5%") == 5
    assert U.slew_kV_us("100kV/µs") == 100 and U.slew_kV_us("50 V/ns") is None
    assert U.standard_rating(577.5) == 600 and U.standard_rating(725) == 750


def test_inverter_switch_ranking():
    c = best("hb.sw")
    top = c[0]
    # 600 V part meets 577.5 V and has the lowest price among parts meeting everything
    assert top.product.mpn == "FX-SI600-10" and top.status == "meets"
    by = {x.product.mpn: x for x in c}
    assert by["FX-SI650-40"].status == "fails" and "rds_ohm" in by["FX-SI650-40"].fails[0]
    assert by["FX-SI650-NR"].status == "unverified" and by["FX-SI650-NR"].unverified == ["rds_ohm"]
    assert by["FX-SI650-OB"].status == "fails" and any("lifecycle" in f for f in by["FX-SI650-OB"].fails)
    assert by["FX-SI650-LS"].stock_short
    assert by["FX-GAN650-50"].status == "fails"  # 30 A < 33.8 A
    order = [x.product.mpn for x in c]
    assert order.index("FX-SI650-18") < order.index("FX-SI650-15")  # both meet: cheaper first
    assert order.index("FX-SI650-LS") > order.index("FX-SI650-15")  # meets but short of stock ranks after


def test_discontinued_part_accepted_only_when_the_role_says_so():
    """A part the requirement explicitly accepts in a discontinued state (bought for prototypes) is flagged, not failed."""
    role = dict(ROLE["hb.sw"], accept_lifecycle=["obsolete"], accept_reason="prototype stock")
    by = {x.product.mpn: x for x in candidates(role, Fixture(), 5, log=lambda *_: None)}
    ob = by["FX-SI650-OB"]
    assert not any("lifecycle" in f for f in ob.fails)
    assert any("lifecycle" in u and "prototype stock" in u for u in ob.unverified)


def test_pfc_fast_leg_needs_wide_bandgap():
    c = best("pfc.fast")
    assert c[0].product.mpn == "FX-SIC650-60" and c[0].status == "meets"
    assert all(x.status == "fails" for x in c if x.values["technology"] == "Si")
    assert c[0].n_board == 4 and c[0].n_total == 20


def test_resonant_capacitor_bank():
    by = {x.product.mpn: x for x in best("hb.cres")}
    ok = by["FX-PP-224-1200"]
    assert ok.status == "meets" and ok.n_board == 2 and ok.values["bank_cap_F"] == pytest.approx(0.44e-6)
    assert by["FX-PP-154-1200"].status == "fails"   # 3 × 0.15 = 0.45 µF, outside ±3%
    assert by["FX-PP-474-800"].status == "fails"    # 0.47 µF alone, outside
    assert by["FX-PP-224-630"].status == "fails"    # voltage
    assert by["FX-PP-224-1200-10"].status == "fails"  # tolerance
    assert by["FX-PET-224-1200"].status == "fails"  # dielectric
    assert by["FX-PP-224-1200-NR"].status == "unverified"
    assert best("hb.cres")[0].product.mpn == "FX-PP-224-1200"


def test_line_leg_needs_low_on_resistance():
    c = best("pfc.slow")
    by = {x.product.mpn: x for x in c}
    assert by["FX-SI650-NR"].status == "unverified" and by["FX-SI650-40"].status == "fails"
    assert c[0].status == "meets" and c[0].values["rds_ohm"] <= ROLE["pfc.slow"]["require"]["rds_ohm"]["max"]


def test_fuse_voltage():
    c = best("emi.fuse")
    assert c[0].product.mpn == "FX-F16-300"
    assert {x.product.mpn: x.status for x in c}["FX-F16-250"] == "fails"


def test_digikey_parse_prefers_small_quantity_packaging():
    p = Fixture().search("x", category="fuse")[0]
    assert p.vendor_pn.endswith("-ND") and p.unit_price(1) == 0.8 and p.unit_price(10) == 0.8


def test_price_breaks():
    p = dk_parse({"ManufacturerProductNumber": "X", "ProductVariations": [{"DigiKeyProductNumber": "X-ND", "PackageType": {"Name": "Cut Tape (CT)"},
                  "StandardPricing": [{"BreakQuantity": 1, "UnitPrice": 2.0}, {"BreakQuantity": 10, "UnitPrice": 1.5}, {"BreakQuantity": 100, "UnitPrice": 1.0}]}]})
    assert (p.unit_price(1), p.unit_price(9), p.unit_price(10), p.unit_price(500)) == (2.0, 2.0, 1.5, 1.0)


def test_mouser_parse():
    p = ms_parse({"ManufacturerPartNumber": "ABC", "MouserPartNumber": "123-ABC", "Manufacturer": "M", "Availability": "1,234 In Stock",
                  "PriceBreaks": [{"Quantity": 1, "Price": "₹1,234.50", "Currency": "INR"}, {"Quantity": 10, "Price": "₹1,000.00", "Currency": "INR"}]})
    assert p.stock == 1234 and p.unit_price(10) == 1000.0 and p.currency == "INR"


def test_cli_end_to_end(tmp_path):
    import select_parts
    select_parts.main([str(HERE / "fixtures" / "requirements.json"), "--fixtures", "--out", str(tmp_path)])
    rows = list(csv.DictReader(open(tmp_path / "requirements.fixtures.bom.csv")))
    assert len(rows) == len(REQ["parts"])
    by = {r["Ref"]: r for r in rows}
    assert by["Q20, Q21"]["MPN"] == "FX-SI600-10"
    assert by["L20"]["Manufacturer"] == "made in-house"
    assert by["RV1"]["Check status"] == "NO PART FOUND"  # no varistor in the fixture catalogue
    assert all(r["Approved by"] == "" for r in rows)
    assert "FICTIONAL" in (tmp_path / "requirements.fixtures.selection.md").read_text() or "Fictional" in (tmp_path / "requirements.fixtures.selection.md").read_text()
