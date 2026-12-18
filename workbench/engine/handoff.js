/* File hand-off to OpenMagnetics. The workbench writes a job file; runner/om_runner.py runs PyOpenMagnetics on
   your computer and writes a result file; the workbench reads it back and compares it with its own analytic model
   evaluated at the same inductance and turns ratio (two independent routes). */
(function (root) {
  'use strict';
  const AUX = root.AUX;
  const JOB = 'aux-workbench/om-job/1', RES = 'aux-workbench/om-result/1';
  function buildJob(study, fbOut, pfc) {
    const p = study.flyback, d = fbOut;
    const job = {
      schema: JOB, study: study.name || 'untitled', created: new Date().toISOString(),
      flyback: {
        inputVoltage: { minimum: p.Vin_min, maximum: p.Vin_max },
        diodeVoltageDrop: p.Vf, efficiency: p.eta,
        maximumDrainSourceVoltage: p.VdsRating * p.derate / 100,
        currentRippleRatio: 1.0,
        operatingPoints: [{ outputVoltages: [p.Vo], outputCurrents: [Number(d.Iout.toFixed(4))], switchingFrequency: p.fsw * 1e3, mode: 'Discontinuous Conduction Mode', ambientTemperature: p.ambient }]
      },
      analytic: { Lp_H: d.Lp, n: d.n, Ipk_A: d.ops[0].Ipk, Irms_A: d.ops[0].Irms_p, Pin_W: d.Pin },
      advise: { maxResults: 3, coreMode: 'standard cores' }
    };
    if (pfc) job.pfc = pfc;
    return job;
  }
  // One PFC phase as a DC-equivalent boost at the lowest mains peak: the worst case for the inductor current.
  function pfcSpec(pp, po) {
    const Vmin = pp.Vac_min * Math.SQRT2, Vmax = Math.min(pp.Vac_max * Math.SQRT2, pp.Vbulk * 0.97);
    return { inputVoltage: { minimum: Number(Vmin.toFixed(2)), maximum: Number(Vmax.toFixed(2)) }, diodeVoltageDrop: 0, efficiency: pp.eta, currentRippleRatio: pp.rippleRatio / 100,
      operatingPoints: [{ outputVoltages: [pp.Vbulk], outputCurrents: [Number((pp.Pout / pp.phases / pp.Vbulk).toFixed(4))], switchingFrequency: pp.fsw * 1e3, ambientTemperature: 40 }] };
  }
  // The single-file package: the runner with the job written into it, so that opening it is all that is needed.
  function packageText(job) {
    const lit = 'EMBEDDED_JOB = json.loads(r\'\'\'' + JSON.stringify(job).replace(/'/g, '\\u0027') + '\'\'\')';
    return AUX.RUNNER_SRC.replace('# EMBEDDED_JOB_HERE', lit);
  }
  function parseResult(text) {
    let r; try { r = JSON.parse(text); } catch (e) { throw new Error('Not valid JSON: ' + e.message); }
    if (!r || r.schema !== RES) throw new Error('Not an OpenMagnetics result file from om_runner.py (schema ' + (r && r.schema) + ').');
    if (!r.flyback || !r.flyback.designRequirements) throw new Error('Result file has no flyback section.');
    return r;
  }
  // compare OM's operating point with the analytic model evaluated at OM's Lp and n
  function compare(study, res) {
    const fb = res.flyback, R = fb.designRequirements, op = fb.operatingPoint;
    const j = res.job && res.job.flyback, an = res.job && res.job.analytic;
    if (!j) throw new Error('This result file does not echo its job (made by an older runner). Run the job again with the current om_runner.py.');
    const o0 = j.operatingPoints[0];
    // rebuild the conditions the job was made under, so the comparison does not move when the study is edited later
    const q = Object.assign({}, AUX.modules.flyback.defaults, { Vo: o0.outputVoltages[0], Pout: o0.outputVoltages[0] * o0.outputCurrents[0], Vf: j.diodeVoltageDrop, eta: j.efficiency, fsw: o0.switchingFrequency / 1e3 });
    const a = AUX.modules.flyback.opPoint(q, op.Vin, R.Lp_nominal_H, R.n);
    const rows = [];
    const add = (name, mine, om, unit, tolPct) => {
      let diff = om ? (mine - om) / om * 100 : null; if (diff != null && Math.abs(diff) < 1e-6) diff = 0;
      rows.push({ name: name, analytic: mine, om: om, unit: unit, diffPct: diff, level: diff == null ? 'warn' : (Math.abs(diff) <= tolPct ? 'ok' : (Math.abs(diff) <= 2 * tolPct ? 'warn' : 'bad')) });
    };
    add('Primary peak current', a.Ipk, op.primary.peak, 'A', 2);
    add('Primary RMS current', a.Irms_p, op.primary.rms, 'A', 3);
    add('Primary duty', a.D, op.primary.duty, '', 3);
    add('Secondary peak current', a.Isec_pk, op.secondary.peak, 'A', 3);
    add('Secondary RMS current', a.Isec_rms, op.secondary.rms, 'A', 4);
    const design = an ? [
      { name: 'Magnetizing inductance', mine: an.Lp_H, om: R.Lp_nominal_H, unit: 'H' },
      { name: 'Turns ratio Np/Ns', mine: an.n, om: R.n, unit: '' }
    ] : [];
    const cur = study.flyback, curOut = AUX.modules.flyback.solve(cur).outputs;
    const stale = an ? Math.abs(curOut.Lp - an.Lp_H) / an.Lp_H > 1e-3 || Math.abs(cur.Pout - q.Pout) / q.Pout > 1e-3 : false;
    return { rows: rows, design: design, Vin: op.Vin, mode: a.mode, Pout: q.Pout, stale: stale };
  }
  AUX.register({ id: 'handoff', title: 'OpenMagnetics hand-off', status: AUX.STATUS.draft, validity: 'Flyback transformer and one PFC boost inductor', JOB: JOB, RES: RES, buildJob: buildJob, pfcSpec: pfcSpec, packageText: packageText, parseResult: parseResult, compare: compare });
})(typeof window !== 'undefined' ? window : globalThis);
