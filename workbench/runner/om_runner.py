#!/usr/bin/env python3
"""Runs a workbench job file through PyOpenMagnetics and writes a result file.

    pip install PyOpenMagnetics
    python om_runner.py job.json                # writes job.result.json next to it
    python om_runner.py job.json -o out.json --no-advise     # skip the (slow) core and winding search

Tested against PyOpenMagnetics 1.7.44. The adviser step takes about a minute per magnetic on a normal laptop.

A job can hold several magnetics ("flyback" for the auxiliary supply and "pfc" for the boost inductor of one PFC phase). OpenMagnetics
designs the magnetic component for each converter specification and returns its waveforms and loss estimates; it does not model the
switches, the control loop, the clamp, the thermal design or EMI, which stay with the workbench.

When this file is made by the workbench ("single-file package"), the job is embedded below as EMBEDDED_JOB and the script runs with no arguments.
"""
import argparse, json, platform, re, sys, time
from importlib import metadata

JOB_SCHEMA = "aux-workbench/om-job/1"
RES_SCHEMA = "aux-workbench/om-result/1"
# EMBEDDED_JOB_HERE


def name_of(x):
    return x.get("name") if isinstance(x, dict) else x


def winding_row(w):
    return {"name": w.get("name"), "turns": w.get("numberTurns"), "parallels": w.get("numberParallels"), "wire": name_of(w.get("wire"))}


def candidates(om, inputs, adv):
    out = []
    processed = om.process_inputs(inputs)
    res = om.calculate_advised_magnetics(processed, int(adv.get("maxResults", 3)), adv.get("coreMode", "standard cores"))
    for rank, item in enumerate(res.get("data", []), 1):
        mg = item["mas"]["magnetic"]
        core = mg["core"]["functionalDescription"]
        outs = item["mas"].get("outputs") or [{}]
        o = outs[0] if isinstance(outs, list) else outs
        out.append({
            "rank": rank, "score": item.get("scoring"),
            "core": {"shape": name_of(core["shape"]), "material": name_of(core["material"]), "gaps": len(core.get("gapping", []))},
            "windings": [winding_row(w) for w in mg["coil"]["functionalDescription"]],
            "losses": {"core_W": (o.get("coreLosses") or {}).get("coreLosses"), "winding_W": (o.get("windingLosses") or {}).get("windingLosses")},
            "Lmag_H": ((o.get("inductance") or {}).get("magnetizingInductance") or {}).get("nominal"),
            "temperature_C": (o.get("coreLosses") or {}).get("temperature"),
            "scoringPerFilter": item.get("scoringPerFilter"),
        })
    return out


def run_pfc(om, spec, adv, no_advise):
    inputs = om.process_boost(spec)
    dr = inputs["designRequirements"]
    ind = inputs["operatingPoints"][0]["excitationsPerWinding"][0]
    c = ind["current"]["processed"]
    res = {
        "designRequirements": {"L_nominal_H": dr["magnetizingInductance"]["nominal"], "L_min_H": dr["magnetizingInductance"].get("minimum"), "L_max_H": dr["magnetizingInductance"].get("maximum")},
        "operatingPoint": {"frequency": ind.get("frequency"), "current": {"peak": c.get("peak"), "rms": c.get("rms"), "average": c.get("average"), "peakToPeak": c.get("peakToPeak"), "duty": c.get("dutyCycle")}},
        "candidates": [],
    }
    if not no_advise:
        res["candidates"] = candidates(om, inputs, adv)
    return res


def ask_install():
    print("PyOpenMagnetics is not installed.")
    if sys.stdin.isatty() and input("Install it now with pip? [y/N] ").strip().lower() == "y":
        import subprocess
        subprocess.check_call([sys.executable, "-m", "pip", "install", "PyOpenMagnetics"])
        return True
    return False


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("job", nargs="?" if "EMBEDDED_JOB" in globals() else None)
    ap.add_argument("-o", "--out")
    ap.add_argument("--no-advise", action="store_true", help="only size the inductance and currents")
    a = ap.parse_args()

    if a.job:
        job = json.load(open(a.job, encoding="utf-8"))
        base = a.job.rsplit(".", 1)[0]
    else:
        job = EMBEDDED_JOB  # noqa: F821  (defined by the workbench when it writes the single-file package)
        import os
        base = os.path.join(os.path.dirname(os.path.abspath(__file__)), re.sub(r"[^A-Za-z0-9._-]+", "_", job.get("study") or "workbench"))
    if job.get("schema") != JOB_SCHEMA:
        sys.exit("Not a workbench job file (schema %r)." % job.get("schema"))
    try:
        import PyOpenMagnetics as om
    except ImportError:
        if not ask_install():
            sys.exit("Install it with:  pip install PyOpenMagnetics   and run this again.")
        import PyOpenMagnetics as om

    t0 = time.time()
    inputs = om.process_flyback(job["flyback"])
    dr = inputs["designRequirements"]
    ex = inputs["operatingPoints"][0]["excitationsPerWinding"]
    prim = next(e for e in ex if str(e.get("name", "")).lower().startswith("primary"))
    sec = next(e for e in ex if not str(e.get("name", "")).lower().startswith("primary"))

    def cur(e):
        c = e["current"]["processed"]
        return {"peak": c.get("peak"), "rms": c.get("rms"), "average": c.get("average"), "duty": c.get("dutyCycle")}

    result = {
        "schema": RES_SCHEMA,
        "jobCreated": job.get("created"),
        "study": job.get("study"),
        "job": {"flyback": job["flyback"], "analytic": job.get("analytic"), "pfc": job.get("pfc")},
        "runner": {"PyOpenMagnetics": metadata.version("PyOpenMagnetics"), "python": platform.python_version(), "finished": None},
        "flyback": {
            "designRequirements": {
                "Lp_nominal_H": dr["magnetizingInductance"]["nominal"],
                "Lp_min_H": dr["magnetizingInductance"].get("minimum"),
                "Lp_max_H": dr["magnetizingInductance"].get("maximum"),
                "n": dr["turnsRatios"][0]["nominal"],
            },
            "operatingPoint": {
                "Vin": prim["voltage"]["processed"].get("peak"),
                "frequency": prim.get("frequency"),
                "primary": cur(prim),
                "secondary": cur(sec),
            },
            "candidates": [],
        },
    }
    adv = job.get("advise", {})
    if not a.no_advise:
        result["flyback"]["candidates"] = candidates(om, inputs, adv)
    if job.get("pfc"):
        try:
            result["pfc"] = run_pfc(om, job["pfc"], adv, a.no_advise)
        except Exception as e:  # a failure in one magnetic must not lose the other
            result["pfc"] = {"error": str(e)}
    result["runner"]["finished"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    result["runner"]["seconds"] = round(time.time() - t0, 1)
    out = a.out or base + ".result.json"
    json.dump(result, open(out, "w", encoding="utf-8"), indent=1)
    print("wrote", out, "(%.0f s)" % (time.time() - t0))
    print("Now open the workbench, go to Auxiliary supply > Magnetics hand-off, and load this file.")


if __name__ == "__main__":
    main()
