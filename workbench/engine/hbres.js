/* Half-bridge series-resonant inverter for induction heating.
   The coil and workpiece are a series R-L (coil resistance plus the resistance the workpiece reflects), tuned by a series capacitor.
   The bridge leg is an ideal square wave from 0 to Vdc. Since 2026-12-18 the operating point is the EXACT periodic steady state of that
   ideal circuit (state-transition matrix over each half period), not the first-harmonic approximation: the harmonics of the square wave
   are included, so turn-off current, peak current and capacitor voltage agree with a time-domain simulation of the same circuit.
   The first-harmonic formulas are kept (powerFHA, phi) for the phase reading used by vessel detection and for the reference identity.
   Draft: the load is one fixed R, ideal switches with no dead time in the tank solution, and the change of R and L with temperature and
   workpiece and the layout parasitics are not modelled. */
(function (root) {
  'use strict';
  const AUX = root.AUX, TWO_PI = 2 * Math.PI;
  // Coil and device values are PLACEHOLDERS until the coil is measured (LCR meter with the workpiece in place) and the devices are chosen.
  // capTopology: 'single' = one series capacitor (DC-blocking, sits at Vdc/2); 'split' = two capacitors of C/2 each from the coil to the
  // + and - rails (C_uF is their sum). Either way each capacitor sees Vdc/2 DC plus the full resonant AC voltage; split halves the rms current per capacitor.
  const defaults = {
    Pwork: 2000, Vdc_nom: 400, busTol: 5,
    L_uH: 120, Rwork: 4.7, Rcoil: 0.3, C_uF: 0.5, tolC: 5, capTopology: 'single',
    fLoRatio: 1.05, fmax: 60,
    td_ns: 300, Qoss_nC: 100, tf_ns: 30, Rds: 0.04, ESRc_mohm: 10,
    VdsRating: 650, derate: 80, overshoot: 10,
    IdRating: undefined, VcRating: undefined, IcRating: undefined, Vcoil_limit: undefined
  };
  const fund = V => 2 * V / Math.PI;
  const X = (f, L, C) => TWO_PI * f * L - 1 / (TWO_PI * f * C);
  // first-harmonic power, kept for reference and comparison
  function powerFHA(f, V, p) { const R = p.Rwork + p.Rcoil, x = X(f, p.L_uH * 1e-6, p.C_uF * 1e-6), Vf = fund(V); return Vf * Vf / 2 * p.Rwork / (R * R + x * x); }
  // 2x2 matrix exponential [[a, b], [c, d]] by scaling and squaring of a Taylor series
  function expm2(a, b, c, d) {
    const nrm = Math.max(Math.abs(a) + Math.abs(b), Math.abs(c) + Math.abs(d)), s = Math.max(0, Math.ceil(Math.log2(nrm || 1)) + 1), k = Math.pow(2, -s);
    a *= k; b *= k; c *= k; d *= k;
    let e = [1, 0, 0, 1], t = [1, 0, 0, 1];
    for (let n = 1; n <= 18; n++) { t = [(t[0] * a + t[1] * c) / n, (t[0] * b + t[1] * d) / n, (t[2] * a + t[3] * c) / n, (t[2] * b + t[3] * d) / n]; e = [e[0] + t[0], e[1] + t[1], e[2] + t[2], e[3] + t[3]]; }
    for (let i = 0; i < s; i++) e = [e[0] * e[0] + e[1] * e[2], e[0] * e[1] + e[1] * e[3], e[2] * e[0] + e[3] * e[2], e[2] * e[1] + e[3] * e[3]];
    return e;
  }
  // Exact periodic steady state of the ideal circuit. State y = [i, vc - V/2]. During the high half the source is V, so y settles towards
  // [0, V/2]; half-wave symmetry gives y(T/2) = -y(0), hence (E + I) y0 = (E - I) [0, V/2] with E = exp(A T/2).
  function steady(V, f, p, samples) {
    const L = p.L_uH * 1e-6, C = p.C_uF * 1e-6, R = p.Rwork + p.Rcoil, h = 0.5 / f;
    const a = -R / L, b = -1 / L, c = 1 / C, E = expm2(a * h, b * h, c * h, 0);
    const m00 = E[0] + 1, m01 = E[1], m10 = E[2], m11 = E[3] + 1, r0 = E[1] * V / 2, r1 = (E[3] - 1) * V / 2, det = m00 * m11 - m01 * m10;
    const y0 = [(r0 * m11 - m01 * r1) / det, (m00 * r1 - m10 * r0) / det];
    const Pin = -2 * V * C * f * y0[1];                  // energy from the source per period: V x charge C x (vc(T/2) - vc(0)), times f
    const out = { i0: y0[0], Ioff: -y0[0], Pin: Pin, Irms: Math.sqrt(Math.max(Pin, 0) / R), Ipk: NaN, Vcac: NaN };
    if (samples) {                                         // peaks over the half period (the other half is the mirror image)
      const N = samples, S = expm2(a * h / N, b * h / N, c * h / N, 0);
      let y = [y0[0] - 0, y0[1] - V / 2], ip = Math.abs(y0[0]), vp = Math.abs(y0[1]);   // y here is relative to the equilibrium [0, V/2]
      for (let k = 0; k < N; k++) { y = [S[0] * y[0] + S[1] * y[1], S[2] * y[0] + S[3] * y[1]]; ip = Math.max(ip, Math.abs(y[0])); vp = Math.max(vp, Math.abs(y[1] + V / 2)); }
      out.Ipk = ip; out.Vcac = vp;
    }
    return out;
  }
  function power(f, V, p) { return steady(V, f, p, 0).Pin * p.Rwork / (p.Rwork + p.Rcoil); }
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
    const L = p.L_uH * 1e-6, C = p.C_uF * 1e-6, R = p.Rwork + p.Rcoil, x = X(f, L, C), w = TWO_PI * f, st = steady(V, f, p, 128);
    const Ipk = st.Ipk, Irms = st.Irms, Ioff = st.Ioff, Isw = Irms / Math.SQRT2, phi = Math.atan2(x, R);
    const split = p.capTopology === 'split', Icap = split ? Irms / 2 : Irms;
    const Pwork = Irms * Irms * p.Rwork, Pcoil = Irms * Irms * p.Rcoil;
    const Pcond = 2 * Isw * Isw * p.Rds, Poff = 2 * 0.5 * V * Math.max(Ioff, 0) * p.tf_ns * 1e-9 * f, Pcap = Irms * Irms * p.ESRc_mohm / 1000;
    return { V: V, f: f, Ipk: Ipk, Irms: Irms, Isw: Isw, Icap: Icap, phi: phi, Ioff: Ioff, Vc: st.Vcac, Vc_pk: V / 2 + st.Vcac, Vcoil: Ipk * Math.hypot(R, w * L), Pwork: Pwork, Pcoil: Pcoil, Pcond: Pcond, Poff: Poff, Pcap: Pcap, Pin: Pwork + Pcoil + Pcond + Poff + Pcap, Pfha: powerFHA(f, V, p) };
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
    rate('hb.vc', 'Resonant capacitor peak voltage (' + (p.capTopology === 'split' ? 'each of the two split capacitors' : 'single series capacitor') + ': Vdc/2 DC plus ' + AUX.num(maxOf('Vc'), 4) + ' V resonant)', maxOf('Vc_pk'), 'V', p.VcRating, 'Enter the capacitor voltage rating.');
    rate('hb.ic', 'Resonant capacitor rms current' + (p.capTopology === 'split' ? ' (each of the two split capacitors)' : ''), maxOf('Icap'), 'A', p.IcRating, 'Enter the capacitor rms current rating at the operating frequency.');
    rate('hb.vcoil', 'Coil peak voltage', maxOf('Vcoil'), 'V', p.Vcoil_limit, 'Enter the coil insulation limit.');
    const eta = nom.op.Pwork / nom.op.Pin;
    checks.push(AUX.check('warn', 'hb.model', 'Efficiency ' + AUX.num(eta * 100, 4) + '% (workpiece power over link power) comes from a model with a fixed load resistance and placeholder device values. The ideal circuit is now solved exactly (square-wave harmonics included); the coil, workpiece and device values are still estimates.', 'Measure the coil and workpiece (L, R at the working frequency), then replace the placeholders.'));
    out.eta = eta;
    return { outputs: out, checks: checks, notes: ['Exact steady state of the ideal circuit: the square wave and all its harmonics are included; switches are ideal.'] };
  }
  AUX.register({ id: 'hbres', title: 'Half-bridge series-resonant inverter', status: AUX.STATUS.draft, validity: 'Exact steady state of the ideal square-wave-driven tank, fixed load resistance, operation above resonance', defaults: defaults, solve: solve, power: power, powerFHA: powerFHA, steady: steady, solveF: solveF, opPoint: opPoint });
})(typeof window !== 'undefined' ? window : globalThis);
