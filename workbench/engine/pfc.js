/* Boost-derived PFC stage (totem-pole, interleaved): first-order sizing of inductance, bulk capacitance, stresses.
   Draft: continuous-conduction maths at a chosen ripple ratio; zero-crossing behaviour, loss and EMI are not modelled. */
(function (root) {
  'use strict';
  const AUX = root.AUX, TWO_PI = 2 * Math.PI;
  const defaults = {
    Pout: 5000, eta: 0.985, pf: 0.99,                // W at the DC link (overridden by the system), efficiency estimate, power factor at low line
    Vac_min: 180, Vac_max: 277, fline: 50, Vbulk: 400,
    fsw: 65, phases: 2, rippleRatio: 30,             // kHz, interleaved phases, per-phase ripple as % of peak phase current at low line
    Cbulk_mF: 3.4, tolC: 20, ripple_V: 20, holdMs: 20, Vhold_min: 300,
    VdsRating: 650, derate: 80, overshoot: 5          // switch rating (V), derating limit (%), bus overshoot (%)
  };
  function solve(p) {
    const checks = [], Pin = p.Pout / p.eta;
    const Iin_rms = Pin / (p.Vac_min * p.pf), Iin_pk = Math.SQRT2 * Iin_rms, Ipk_ph = Iin_pk / p.phases;
    const dI = p.rippleRatio / 100 * Ipk_ph, f = p.fsw * 1e3;
    const L = p.Vbulk / (4 * f * dI), Ipk_L = Ipk_ph + dI / 2, Irms_L = Ipk_ph / Math.SQRT2;
    const Crip = Pin / (TWO_PI * p.fline * p.ripple_V * p.Vbulk);
    const Chold = 2 * Pin * p.holdMs * 1e-3 / (p.Vbulk * p.Vbulk - p.Vhold_min * p.Vhold_min);
    const Creq = Math.max(Crip, Chold), C = p.Cbulk_mF * 1e-3, Clow = C * (1 - p.tolC / 100);
    const ripple = Pin / (TWO_PI * p.fline * C * p.Vbulk), rippleLow = Pin / (TWO_PI * p.fline * Clow * p.Vbulk);
    const holdOK = 2 * Pin * p.holdMs * 1e-3 / (p.Vbulk * p.Vbulk - p.Vhold_min * p.Vhold_min) <= Clow;
    const Vds = p.Vbulk * (1 + p.overshoot / 100), lim = p.VdsRating * p.derate / 100;
    const Vlow = p.Vac_min * Math.SQRT2;
    if (Vlow >= p.Vbulk) checks.push(AUX.check('bad', 'pfc.boost', 'Peak of the lowest mains (' + AUX.num(Vlow, 4) + ' V) is not below the bus (' + p.Vbulk + ' V): a boost stage cannot regulate.', 'Raise the DC bus voltage or raise the minimum mains voltage.'));
    else if (p.Vac_max * Math.SQRT2 > p.Vbulk) checks.push(AUX.check('warn', 'pfc.hiline', 'Peak of the highest mains (' + AUX.num(p.Vac_max * Math.SQRT2, 4) + ' V) is above the ' + p.Vbulk + ' V bus: the boost stage cannot regulate near the peak.', 'Raise the bus voltage above the highest mains peak plus margin, or accept pass-through at high line.'));
    else checks.push(AUX.check('ok', 'pfc.boost', 'Bus (' + p.Vbulk + ' V) is above the mains peak (' + AUX.num(p.Vac_max * Math.SQRT2, 4) + ' V at maximum).'));
    checks.push(AUX.check(rippleLow > p.ripple_V ? 'bad' : (ripple > p.ripple_V ? 'warn' : 'ok'), 'pfc.ripple', 'Bulk ripple ' + AUX.num(ripple, 3) + ' V pk-pk, ' + AUX.num(rippleLow, 3) + ' V with capacitance ' + p.tolC + '% low, against a ' + p.ripple_V + ' V target.', 'Raise the bulk capacitance to at least ' + AUX.si(Crip / (1 - p.tolC / 100), 'F') + ' or relax the ripple target.'));
    checks.push(AUX.check(holdOK ? 'ok' : 'bad', 'pfc.hold', 'Hold-up for ' + p.holdMs + ' ms to ' + p.Vhold_min + ' V needs ' + AUX.si(Chold, 'F') + ' (ideal energy formula; the ' + AUX.si(Clow, 'F') + ' available at -' + p.tolC + '% is ' + (holdOK ? 'enough' : 'not enough') + ').', 'Raise the bulk capacitance to at least ' + AUX.si(Chold / (1 - p.tolC / 100), 'F') + ', shorten the hold-up time, or lower the minimum bus voltage the load accepts.'));
    checks.push(AUX.check(Vds > p.VdsRating ? 'bad' : (Vds > lim ? 'warn' : 'ok'), 'pfc.vds', 'Switch voltage ' + AUX.num(Vds, 4) + ' V (bus plus ' + p.overshoot + '% overshoot) against a ' + AUX.num(lim, 4) + ' V derated limit.', 'Choose switches with a higher voltage rating or lower the bus voltage.'));
    if (L < 20e-6) checks.push(AUX.check('warn', 'pfc.L', 'Inductance of ' + AUX.si(L, 'H') + ' per phase is small: the ripple ratio is hard to hold with real parts.', 'Lower the switching frequency or raise the ripple ratio, or add phases.'));
    return { outputs: { Pin: Pin, Iin_rms: Iin_rms, Iin_pk: Iin_pk, Ipk_ph: Ipk_ph, dI: dI, L: L, Ipk_L: Ipk_L, Irms_L: Irms_L, Crip: Crip, Chold: Chold, Creq: Creq, ripple: ripple, rippleLow: rippleLow, Vds: Vds }, checks: checks, notes: ['Inductor rms current ignores the ripple term.', 'Ripple ratio is set at the lowest mains and full load.'] };
  }
  AUX.register({ id: 'pfc', title: 'Totem-pole PFC', status: AUX.STATUS.draft, validity: 'Continuous-conduction sizing at a set ripple ratio', defaults: defaults, solve: solve });
})(typeof window !== 'undefined' ? window : globalThis);
