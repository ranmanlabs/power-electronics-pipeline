"""Tests for the auxiliary flyback bring-up plan and its results check.

  uv run --no-project --with pytest python -m pytest bringup/tests -q
"""
import csv
import importlib.util
import json
import math
from pathlib import Path

import pytest

PLAN = Path(__file__).resolve().parents[1] / "aux-flyback" / "plan.py"
spec = importlib.util.spec_from_file_location("plan", PLAN)
plan = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plan)


@pytest.fixture(scope="module")
def m():
    return plan.Model()


@pytest.fixture(scope="module")
def tests(m):
    return plan.build_tests(m)


def write(tmp_path, name, rows):
    p = tmp_path / name
    with open(p, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "value", "unit", "conditions", "by", "date", "notes"])
        for k, v in rows.items():
            w.writerow([k, v, "", "", "test", "2026-12-18", ""])
    return p


def nominal_results(tests):
    out = {}
    for t in tests:
        if t["kind"] == "check":
            out[t["id"]] = "ok"
        elif t["kind"] == "record":
            out[t["id"]] = 50
        elif t["nominal"] is not None:
            out[t["id"]] = round(t["nominal"], 6)
        elif t["max"] is not None:
            out[t["id"]] = t["max"] * 0.5
        else:
            out[t["id"]] = t["min"] * 2
    return out


def test_windows_contain_the_expected_value(tests):
    for t in tests:
        if t["kind"] == "value" and t["nominal"] is not None:
            assert t["min"] is None or t["min"] <= t["nominal"], t["id"]
            assert t["max"] is None or t["nominal"] <= t["max"], t["id"]


def test_ids_unique_and_template_complete(tests):
    ids = [t["id"] for t in tests]
    assert len(ids) == len(set(ids))
    plan.doc()
    with open(PLAN.parent / "results-template.csv") as fh:
        assert [r["id"] for r in csv.DictReader(fh)] == ids


def test_datasheet_limits_in_order(tests):
    by = {t["id"]: t for t in tests}
    assert (by["ctl.vref"]["min"], by["ctl.vref"]["nominal"], by["ctl.vref"]["max"]) == (4.9, 5.0, 5.1)
    assert (by["ctl.vdd_on"]["min"], by["ctl.vdd_on"]["max"]) == (13.5, 15.5)
    assert (by["ctl.cs_trip"]["min"], by["ctl.cs_trip"]["max"]) == (0.9, 1.1)


def test_nominal_board_passes_with_nothing_to_change(tmp_path, tests):
    p = write(tmp_path, "nominal.csv", nominal_results(tests))
    assert plan.check(p) == 0
    fb = json.loads(p.with_suffix(".feedback.json").read_text())
    assert fb["failed"] == []
    assert set(fb["updates"]) <= {"design.k_osc", "study.p.llkPct", "study.p.eta", "t1.measured_loss_W"}  # echoes, no part changes
    assert fb["counts"].get("missing", 0) == 0


def test_missing_and_unknown_ids_reported(tmp_path):
    p = write(tmp_path, "partial.csv", {"t1.Lp": 2.44, "t1.Lpp": 1})
    plan.check(p)
    fb = json.loads(p.with_suffix(".feedback.json").read_text())
    assert fb["unknown_ids"] == ["t1.Lpp"]
    assert fb["counts"]["missing"] > 30


def test_low_inductance_asks_for_the_gap_tdk_gives(tmp_path, m):
    p = write(tmp_path, "lp.csv", {"t1.Lp": 2.20})
    assert plan.check(p) == 1
    fb = json.loads(p.with_suffix(".feedback.json").read_text())
    # the target AL (103 nH) is TDK's 0.50 mm gap in the datasheet table
    assert fb["updates"]["t1.gap_mm"] == pytest.approx(0.50, abs=0.01)


def test_oscillator_and_divider_corrections_hit_target(tmp_path, m):
    p = write(tmp_path, "trim.csv", {"ctl.f_osc": 121.0, "lv.vout_nl": 18.45})
    plan.check(p)
    up = json.loads(p.with_suffix(".feedback.json").read_text())["updates"]
    r5 = plan.parse_value(up["design.R5"].replace("Ω", ""))
    k = 121e3 * m.R5 * m.C5
    assert k / (r5 * m.C5) == pytest.approx(2 * m.f, rel=0.01)
    r6 = plan.parse_value(up["design.R6"].replace("Ω", ""))
    vfb = 18.45 / (1 + m.R6 / m.R7)
    assert vfb * (1 + r6 / m.R7) == pytest.approx(18.0, rel=0.005)


def test_high_clamp_infers_leakage_and_resizes_resistors(tmp_path, m):
    vcl = 240.0
    p = write(tmp_path, "clamp.csv", {"lv.vclamp": vcl})
    assert plan.check(p) == 1  # above the design-case window
    up = json.loads(p.with_suffix(".feedback.json").read_text())["updates"]
    llk = up["study.p.llkPct"] / 100 * m.Lp
    assert plan.clamp_voltage(llk, m.Ipk_full, m.f, m.Vr, m.R13) == pytest.approx(vcl, rel=0.01)  # inverse is consistent
    each = plan.parse_value(up["design.R13"].replace("Ω", ""))
    assert plan.clamp_voltage(llk, m.Ipk_full, m.f, m.Vr, 2 * each) == pytest.approx(m.Vcl_design, rel=0.06)


def test_low_efficiency_fails_and_feeds_the_study(tmp_path, m):
    p = write(tmp_path, "eff.csv", {"lv.eff": 66.0, "hv.vds_pk": 690})
    assert plan.check(p) == 1
    fb = json.loads(p.with_suffix(".feedback.json").read_text())
    assert "lv.eff" in fb["failed"]
    assert fb["updates"]["study.p.eta"] == pytest.approx(0.66)
    assert any("workbench" in n for n in fb["notes"])
    assert "hv.vds_pk" not in fb["failed"]  # 690 V: warn (above the 675 V design), not fail (80 % of the switch rating)


def test_switch_limit_follows_the_chosen_part(m, tests):
    by = {t["id"]: t for t in tests}
    chosen = json.loads((plan.BOARD / "chosen-parts.json").read_text())["parts"]["aux.q1"]
    assert by["hv.vds_pk"]["max"] == pytest.approx(chosen["values"]["vds_V"] * m.derate)
    assert by["hv.vds_pk"]["nominal"] < by["hv.vds_pk"]["max"]


def test_t1_temperature_inverts_the_model(m):
    bx, by = m.t1["former"]["body"]
    h = m.t1["former"]["height"]
    a_cm2 = (2 * bx * by + 2 * (bx + by) * h - bx * by) * 1e4
    p = a_cm2 * (m.t1["dT"] / 450) ** (1 / 0.826)
    assert p == pytest.approx(m.t1["P_total_worst"], rel=0.01)


def test_clamp_model_matches_design_case(m):
    # at the design leakage (2 % of Lp) and the study's peak current, the clamp sits at the design's 225 V
    ipk = max(x["Ipk"] for x in m.study["outputs"]["ops"])
    p_cl = 0.5 * m.Llk_design * ipk ** 2 * m.f * m.Vcl_design / (m.Vcl_design - m.study["p"]["Vr"])
    r = m.Vcl_design ** 2 / p_cl
    assert plan.clamp_voltage(m.Llk_design, ipk, m.f, m.study["p"]["Vr"], r) == pytest.approx(m.Vcl_design, rel=1e-6)
    assert math.isclose(plan.leakage_from_clamp(m.Vcl_design, ipk, m.f, m.study["p"]["Vr"], r), m.Llk_design, rel_tol=1e-6)


def test_clamp_note_quotes_bench_leakage_in_microhenry(tmp_path):
    p = write(tmp_path, "both.csv", {"t1.Llk": 31, "lv.vclamp": 214})
    plan.check(p)
    notes = json.loads(p.with_suffix(".feedback.json").read_text())["notes"]
    assert any("(bench: 31 µH)" in n for n in notes)
