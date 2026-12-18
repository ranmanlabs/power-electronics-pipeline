/* Half-bridge series-resonant inverter for induction heating, first-harmonic approximation (FHA).
   The coil and workpiece are a series R-L (coil resistance plus the resistance the workpiece reflects), tuned by a series capacitor.
   The bridge leg swings 0 to Vdc; its fundamental has peak 2 Vdc / pi. The frequency is solved for the target power and kept above
   resonance so the load current lags (needed for zero-voltage turn-on). Draft: the load is one fixed R, and the harmonic content,
   the change of R and L with temperature and workpiece, and the layout parasitics are not modelled. */
(function (root) {
  'use strict';
  const AUX = root.AUX, TWO_PI = 2 * Math.PI;
  // Coil and device values are PLACEHOLDERS until the coil is measured (LCR meter with the workpiece in place) and the devices are chosen.
  const defaults = {
    Pwork: 2000, Vdc_nom: 400, busTol: 5,
    L_uH: 120, Rwork: 4.7, Rcoil: 0.3, C_uF: 0.5, tolC: 5,
    fLoRatio: 1.05, fmax: 60,
    td_ns: 300, Qoss_nC: 100, tf_ns: 30, Rds: 0.04, ESRc_mohm: 10,
    VdsRating: 650, derate: 80, overshoot: 10,
    IdRating: undefined, VcRating: undefined, IcRating: undefined, Vcoil_limit: undefined
  };
  const fund = V => 2 * V / Math.PI;
  const X = (f, L, C) => TWO_PI * f * L - 1 / (TWO_PI * f * C);
  function power(f, V, p) { const R = p.Rwork + p.Rcoil, x = X(f, p.L_uH * 1e-6, p.C_uF * 1e-6), Vf = fund(V); return Vf * Vf / 2 * p.Rwork / (R * R + x * x); }
  // frequency above resonance that delivers P, or null when even resonance cannot
  function solveF(P, V, p) {
    const f0 = 1 / (TWO_PI * Math.sqrt(p.L_uH * 1e-6 * p.C_uF * 1e-6));
    if (power(f0, V, p) < P) return null;
    let lo = f0, hi = f0 * 20;
    if (power(hi, V, p) > P) return hi;
    for (let i = 0; i < 80; i++) { const m = (lo + hi) / 2; if (power(m, V, p) > P) lo = m; else hi = m; }
    return (lo + hi) / 2;
  }
  function opPoint(V, f, p) {
    const L = p.L_uH * 1e-6, C = p.C_uF * 1e-6, R = p.Rwork + p.Rcoil, x = X(f, L, C), Z = Math.hypot(R, x), w = TWO_PI * f;
    const Ipk = fund(V) / Z, phi = Math.atan2(x, R), Ioff = Ipk * Math.sin(phi), Irms = Ipk / Math.SQRT2, Isw = Ipk / 2;
    const Pwork = Irms * Irms * p.Rwork, Pcoil = Irms * Irms * p.Rcoil;
    const Pcond = 2 * Isw * Isw * p.Rds, Poff = 2 * 0.5 * V * Math.max(Ioff, 0) * p.tf_ns * 1e-9 * f, Pcap = Irms * Irms * p.ESRc_mohm / 1000;
    return { V: V, f: f, Ipk: Ipk, Irms: Irms, Isw: Isw, phi: phi, Ioff: Ioff, Vc: Ipk / (w * C), Vcoil: Ipk * w * L, Pwork: Pwork, Pcoil: Pcoil, Pcond: Pcond, Poff: Poff, Pcap: Pcap, Pin: Pwork + Pcoil + Pcond + Poff + Pcap };
  }
  function solve(p) {
    const checks = [], L = p.L_uH * 1e-6, C = p.C_uF * 1e-6, R = p.Rwork + p.Rcoil, tol = p.tolC / 100;
    const f0 = 1 / (TWO_PI * Math.sqrt(L * C)), f0hi = 1 / (TWO_PI * Math.sqrt(L * C * (1 - tol))), f0lo = 1 / (TWO_PI * Math.sqrt(L * C * (1 + tol)));
    const fLo = p.fLoRatio * f0hi, fHi = p.fmax * 1e3, Q = TWO_PI * f0 * L / R;
    const corners = [['low bus', p.Vdc_nom * (1 - p.busTol / 100)], ['nominal bus', p.Vdc_nom], ['high bus', p.Vdc_nom * (1 + p.busTol / 100)]];
    const ops = corners.map(c => { const f = solveF(p.Pwork, c[1], p); return { name: c[0], V: c[1], f: f, op: f ? opPoint(c[1], f, p) : null }; });
    const nom = ops[1], Pmax_lo = power(fLo, corners[0][1], p);
    const missing = ops.filter(o => !o.f);
    const Pin = nom.op ? nom.op.Pin : NaN;
    const out = { f0: f0, f0lo: f0lo, f0hi: f0hi, Q: Q, fLo: fLo, fHi: fHi, ops: ops, Pmax_lo: Pmax_lo, Pin: Pin, Vds: p.Vdc_nom * (1 + p.busTol / 100) * (1 + p.overshoot / 100) };
    if (missing.length) {
      checks.push(AUX.check('bad', 'hb.power', 'The load cannot take ' + AUX.num(p.Pwork, 4) + ' W even at resonance with the ' + missing.map(m => m.name).join(', ') + ' (a total resistance of ' + AUX.num(R, 3) + ' Ω limits the current).', 'Lower the total load resistance (fewer coil turns or a matching transformer), or raise the bus voltage.'));
      return { outputs: out, checks: checks, notes: [] };
    }
    const lim = p.VdsRating * p.derate / 100;
    checks.push(AUX.check(Pmax_lo >= p.Pwork ? 'ok' : 'bad', 'hb.auth', 'Power available at the lowest operating frequency (' + AUX.si(fLo, 'Hz') + ', above the tuned frequency with capacitor tolerance) and low bus is ' + AUX.num(Pmax_lo, 4) + ' W against ' + AUX.num(p.Pwork, 4) + ' W needed.', 'Retune the capacitor or the coil so that the frequency needed for the target power is higher than the lowest allowed frequency.'));
    const fr = ops.map(o => o.f), fmin = Math.min.apply(null, fr), fmaxN = Math.max.apply(null, fr);
    checks.push(AUX.check(fmin < fLo ? 'bad' : (fmaxN > fHi ? 'bad' : 'ok'), 'hb.freq', 'Operating frequency from ' + AUX.si(fmin, 'Hz') + ' (low bus) to ' + AUX.si(fmaxN, 'Hz') + ' (high bus), against the allowed ' + AUX.si(fLo, 'Hz') + ' to ' + AUX.si(fHi, 'Hz') + '.', fmin < fLo ? 'Raise the resonant frequency margin: reduce the capacitor or coil inductance, or lower the lowest-allowed ratio.' : 'Raise the allowed top frequency or retune the tank so less frequency swing is needed.'));
    const ioffMin = Math.min.apply(null, ops.map(o => o.op.Ioff)), need = 2 * p.Qoss_nC * 1e-9 / (p.td_ns * 1e-9), zr = ioffMin / need;
    checks.push(AUX.check(zr >= 1.5 ? 'ok' : (zr >= 1 ? 'warn' : 'bad'), 'hb.zvs', 'Switching current at turn-off is at least ' + AUX.num(ioffMin, 3) + ' A; zero-voltage turn-on needs ' + AUX.num(need, 3) + ' A for the ' + p.Qoss_nC + ' nC output charge in ' + p.td_ns + ' ns (margin ' + AUX.num(zr, 3) + 'x).', 'Raise the operating frequency above resonance, lengthen the dead time, or choose devices with a lower output charge.'));
    checks.push(AUX.check(out.Vds > p.VdsRating ? 'bad' : (out.Vds > lim ? 'warn' : 'ok'), 'hb.vds', 'Switch voltage ' + AUX.num(out.Vds, 4) + ' V (high bus plus ' + p.overshoot + '% overshoot) against a ' + AUX.num(lim, 4) + ' V derated limit.', 'Choose a higher voltage rating or reduce the overshoot with a lower-inductance power loop.'));
    const maxOf = k => Math.max.apply(null, ops.map(o => o.op[k]));
    const rate = (id, label, applied, unit, rating, fix) => {
      if (rating == null || !isFinite(rating) || rating <= 0) checks.push(AUX.check('warn', id, label + ': ' + AUX.num(applied, 4) + ' ' + unit + ' applied; rating not entered.', fix));
      else { const l = rating * p.derate / 100; checks.push(AUX.check(applied > rating ? 'bad' : (applied > l ? 'warn' : 'ok'), id, label + ': ' + AUX.num(applied, 4) + ' ' + unit + ' against a derated limit of ' + AUX.num(l, 4) + ' ' + unit + '.', 'Choose a part with a higher rating or reduce the stress.')); }
    };
    rate('hb.id', 'Switch peak current', maxOf('Ipk'), 'A', p.IdRating, 'Enter the switch current rating from its datasheet.');
    rate('hb.vc', 'Resonant capacitor peak voltage', maxOf('Vc'), 'V', p.VcRating, 'Enter the capacitor voltage rating.');
    rate('hb.ic', 'Resonant capacitor rms current', maxOf('Irms'), 'A', p.IcRating, 'Enter the capacitor rms current rating at the operating frequency.');
    rate('hb.vcoil', 'Coil peak voltage', maxOf('Vcoil'), 'V', p.Vcoil_limit, 'Enter the coil insulation limit.');
    const eta = nom.op.Pwork / nom.op.Pin;
    checks.push(AUX.check('warn', 'hb.model', 'Efficiency ' + AUX.num(eta * 100, 4) + '% (workpiece power over link power) comes from a model with a fixed load and placeholder device values. A time-domain check of the ideal circuit gave 12% more turn-off current than this model, so turn-off loss is probably understated.', 'Measure the coil and workpiece (L, R at the working frequency), then replace the placeholders.'));
    out.eta = eta;
    return { outputs: out, checks: checks, notes: ['First-harmonic model: the bridge square wave is represented by its fundamental.'] };
  }
  AUX.register({ id: 'hbres', title: 'Half-bridge series-resonant inverter', status: AUX.STATUS.draft, validity: 'First-harmonic approximation, fixed load resistance, operation above resonance', defaults: defaults, solve: solve, power: power, solveF: solveF, opPoint: opPoint });
})(typeof window !== 'undefined' ? window : globalThis);
