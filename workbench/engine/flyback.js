/* Isolated flyback, discontinuous (DCM) or boundary (BCM) conduction, fixed-frequency, peak-current style.
   Valid only while D + D2 <= 1 at the lowest input voltage; CCM is NOT modelled and is flagged as invalid.
   Loss terms are first-pass estimates for a loss budget. Core and winding loss come from the OpenMagnetics hand-off. */
(function (root) {
  'use strict';
  const AUX = root.AUX;
  const defaults = {
    Vin_min: 300, Vin_nom: 400, Vin_max: 450,      // V DC, requirements document (300 to 450 V on the 400 V link)
    Pout: 30,                                       // W at the main rail; the Requirements tab overrides this
    Vo: 18, Vf: 0.8, eta: 0.80,                     // V, V, overall efficiency target (proposal)
    fsw: 100,                                       // kHz (starting value)
    Dmax: 0.20,                                     // duty at Vin_min
    Vr: 100,                                        // V reflected output voltage (starting value)
    clampFactor: 1.5,                               // clamp voltage / reflected voltage
    llkPct: 2,                                      // leakage inductance, % of Lp (placeholder)
    VdsRating: 1200, derate: 80,                    // V, % (1200 V SiC as on the SRM board; derating rule)
    Rds_hot: 0.12, tsw: 30, Coss: 40,               // ohm (placeholder: SRM part is an 80 mohm 25 C device), ns, pF
    ripple_mV: 100, ESR_mohm: 50, ambient: 40      // 18 V ripple target, output capacitor ESR (placeholder), deg C
  };
  // Operating point at a given input voltage for fixed Lp and turns ratio n (Np/Ns).
  function opPoint(p, Vin, Lp, n) {
    const f = p.fsw * 1e3, Pin = p.Pout / p.eta, Vr = n * (p.Vo + p.Vf);
    const Ipk = Math.sqrt(2 * Pin / (Lp * f));
    const D = Ipk * Lp * f / Vin, D2 = Ipk * Lp * f / Vr;
    const Isec_pk = n * Ipk;
    const sum = D + D2;
    // D2 above is the slope-limited conduction time (full energy transfer): used for the DCM boundary check.
    // The secondary average is the load current, so the real conduction time is shorter: D2eff = 2 Iout / Isec_pk.
    const Iout = p.Pout / p.Vo, D2eff = Math.min(D2, 2 * Iout / Isec_pk);
    return {
      Vin: Vin, D: D, D2: D2, D2eff: D2eff, sum: sum, mode: sum > 1 ? 'CCM (invalid)' : (sum > 0.98 ? 'BCM' : 'DCM'),
      Ipk: Ipk, Irms_p: Ipk * Math.sqrt(D / 3), Iavg_p: Ipk * D / 2,
      Isec_pk: Isec_pk, Isec_rms: Isec_pk * Math.sqrt(D2eff / 3), Isec_avg: Isec_pk * D2eff / 2, Vr: Vr, Pin: Pin
    };
  }
  function losses(p, op, Lp) {
    const f = p.fsw * 1e3, Vr = op.Vr, Vcl = p.clampFactor * Vr;
    const Pcond = op.Irms_p * op.Irms_p * p.Rds_hot;
    const Poff = 0.5 * (op.Vin + Vr) * op.Ipk * (p.tsw * 1e-9) * f;      // turn-off overlap, no snubber
    const Pcoss = 0.5 * (p.Coss * 1e-12) * op.Vin * op.Vin * f;           // hard turn-on, no valley switching assumed
    const Pdiode = p.Vf * op.Isec_avg;
    const Llk = p.llkPct / 100 * Lp;
    const Pclamp = 0.5 * Llk * op.Ipk * op.Ipk * f * (Vcl / Math.max(Vcl - Vr, 1e-9));
    return { Pcond: Pcond, Poff: Poff, Pcoss: Pcoss, Pdiode: Pdiode, Pclamp: Pclamp, total: Pcond + Poff + Pcoss + Pdiode + Pclamp };
  }
  function solve(p) {
    const checks = [], f = p.fsw * 1e3, Pin = p.Pout / p.eta;
    const Lp = p.Vin_min * p.Vin_min * p.Dmax * p.Dmax / (2 * Pin * f);
    const n = p.Vr / (p.Vo + p.Vf);
    const ops = [p.Vin_min, p.Vin_nom, p.Vin_max].map(v => opPoint(p, v, Lp, n));
    const lo = ops[0];
    const Vcl = p.clampFactor * p.Vr, VdsPk = p.Vin_max + Vcl, PIV = p.Vo + p.Vin_max / n;
    const lossList = ops.map(o => losses(p, o, Lp));
    const budget = Pin - p.Pout;
    const Iout = p.Pout / p.Vo;
    // output capacitor: charge removed while the diode is off, plus ESR step; approximate
    const dVc = p.ripple_mV / 1000 - p.ESR_mohm / 1000 * lo.Isec_pk;
    const Cmin = dVc > 0 ? Iout * (1 - lo.D2eff) / (f * dVc) : Infinity;
    const ESRmax = p.ripple_mV / 1000 / lo.Isec_pk * 1000; // mohm at which ESR alone uses the whole ripple budget
    const outputs = {
      Pin: Pin, Iout: Iout, Lp: Lp, n: n, Vr: p.Vr, Vcl: Vcl, ops: ops, loss: lossList, budget: budget,
      Vds_pk: VdsPk, VdsRatio: VdsPk / p.VdsRating, PIV: PIV, Cmin: Cmin, ESRmax: ESRmax,
      energyCheck: 0.5 * Lp * lo.Ipk * lo.Ipk * f / Pin   // must be 1: stored energy per cycle times frequency = input power
    };
    if (lo.sum >= 1) checks.push(AUX.check('bad', 'fb.dcm', 'D + D2 = ' + AUX.num(lo.sum, 3) + ' at ' + p.Vin_min + ' V: the converter would be in CCM, which this model does not cover. Lower Dmax or raise the reflected voltage.'));
    else if (lo.sum > 0.9) checks.push(AUX.check('warn', 'fb.dcm', 'D + D2 = ' + AUX.num(lo.sum, 3) + ' at ' + p.Vin_min + ' V: close to the DCM/CCM boundary. Component tolerances can push it into CCM (see the Monte Carlo tab).'));
    else checks.push(AUX.check('ok', 'fb.dcm', 'D + D2 = ' + AUX.num(lo.sum, 3) + ' at ' + p.Vin_min + ' V: DCM with margin.'));
    const lim = p.VdsRating * p.derate / 100;
    checks.push(AUX.check(VdsPk > p.VdsRating ? 'bad' : (VdsPk > lim ? 'warn' : 'ok'), 'fb.vds', 'Switch peak Vds ' + AUX.num(VdsPk, 4) + ' V against a ' + AUX.num(lim, 4) + ' V derated limit (' + p.derate + '% of ' + p.VdsRating + ' V). Excludes leakage ringing above the clamp.'));
    if (p.clampFactor < 1.3) checks.push(AUX.check('warn', 'fb.clamp', 'Clamp factor below 1.3: the clamp will dissipate a large share of the leakage energy.'));
    const worstLoss = Math.max.apply(null, lossList.map(l => l.total));
    checks.push(AUX.check(worstLoss > budget ? 'bad' : (worstLoss > 0.7 * budget ? 'warn' : 'ok'), 'fb.loss', 'Switch, diode and clamp losses up to ' + AUX.num(worstLoss, 3) + ' W against a total loss budget of ' + AUX.num(budget, 3) + ' W (Pout/eta - Pout). Core and winding loss still to be added from OpenMagnetics.'));
    if (!isFinite(Cmin)) checks.push(AUX.check('warn', 'fb.cout', 'Peak secondary current is ' + AUX.num(lo.Isec_pk, 3) + ' A, so the ESR must be below ' + AUX.num(ESRmax, 3) + ' mohm to meet ' + p.ripple_mV + ' mV (' + p.ESR_mohm + ' mohm entered). Use parallel low-ESR capacitors, relax the target, or add an LC post filter.'));
    else checks.push(AUX.check('ok', 'fb.cout', 'Output capacitance of at least ' + AUX.si(Cmin * 1e-0, 'F', 3) + ' meets ' + p.ripple_mV + ' mV (first-order estimate).'));
    if (Math.abs(outputs.energyCheck - 1) > 1e-9) checks.push(AUX.check('bad', 'fb.energy', 'Internal energy balance failed.'));
    return { outputs: outputs, checks: checks, notes: ['Turns ratio n is Np/Ns; integer turns will move it slightly.', 'Conduction mode: DCM/BCM only.'] };
  }
  function sweepFsw(p, freqs) {
    return freqs.map(function (fk) {
      const q = Object.assign({}, p, { fsw: fk }), r = solve(q).outputs;
      return { fsw: fk, Lp: r.Lp, Ipk: r.ops[0].Ipk, Irms: r.ops[0].Irms_p, loss: Math.max.apply(null, r.loss.map(l => l.total)), sum: r.ops[0].sum };
    });
  }
  AUX.register({ id: 'flyback', title: 'Flyback transformer sizing', status: AUX.STATUS.draft, validity: 'DCM/BCM, fixed frequency, D + D2 <= 1 at the lowest input', defaults: defaults, solve: solve, opPoint: opPoint, losses: losses, sweepFsw: sweepFsw });
})(typeof window !== 'undefined' ? window : globalThis);
