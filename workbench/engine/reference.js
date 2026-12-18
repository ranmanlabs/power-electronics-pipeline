/* Reference checks and the PFC / bulk-capacitor calculator.
   Golden tests carry their source and a status. A test that passes against a number we reconstructed ourselves
   is not independent evidence, and says so. */
(function (root) {
  'use strict';
  const AUX = root.AUX;
  const TWO_PI = 2 * Math.PI;
  // boost PFC inductor: worst-case peak-to-peak ripple at 50% duty, per phase
  const pfcRipple = (Vbulk, L, fsw) => Vbulk / (4 * L * fsw);
  // line-frequency ripple on the bulk capacitor, peak-to-peak, from input power
  const bulkRipple = (Pin, fline, C, V) => Pin / (TWO_PI * fline * C * V);
  // ideal energy hold-up capacitance (no derating factor)
  const holdupC = (Pin, t, V, Vmin) => 2 * Pin * t / (V * V - Vmin * Vmin);
  const ETA_FIT = 0.963; // back-calculated from the earlier ripple figures (19.2 V at 8 kW, 13.2 V at 5.5 kW); not taken from the application note
  const defaults = { Pout: 5500, eta: ETA_FIT, fline: 50, C_mF: 3.4, tolC: 20, Vbulk: 405, L_uH: 157, fsw: 65, holdMs: 20, Vmin: 300 };
  function solve(p) {
    const Pin = p.Pout / p.eta, C = p.C_mF * 1e-3;
    const rip = bulkRipple(Pin, p.fline, C, p.Vbulk);
    const ripLow = bulkRipple(Pin, p.fline, C * (1 - p.tolC / 100), p.Vbulk);
    const dI = pfcRipple(p.Vbulk, p.L_uH * 1e-6, p.fsw * 1e3);
    const Chold = holdupC(Pin, p.holdMs * 1e-3, p.Vbulk, p.Vmin);
    const checks = [AUX.check('warn', 'ref.holdup', 'Hold-up uses the ideal energy formula. The 0.72 derating fitted earlier is unresolved and not applied.')];
    return { outputs: { Pin: Pin, ripple: rip, rippleLow: ripLow, dI: dI, Chold: Chold }, checks: checks, notes: [] };
  }
  function tol(got, want, rel, abs) { return Math.abs(got - want) <= Math.max(abs || 0, Math.abs(want) * (rel || 0)); }
  // om: the recorded OpenMagnetics 1.7.44 run of 17 Dec 2026 for a 30 W flyback, 300-450 V in, 18 V out, 100 kHz
  const OM_RECORD = { Lp: 0.0020510722318650165, n: 13.33, Vin: 375, f: 100e3, Vo: 18, Vf: 0.8, eta: 0.8, Iout: 1.6667, primary: { peak: 0.5999148790977245, rms: 0.20194265831157118, duty: 0.33074568303030283 }, secondary: { peak: 7.9595348820087874, rms: 2.978671027523513 } };
  const tests = [
    { id: 'pfc.ripple', title: 'Infineon PFC inductor ripple', source: 'AN101816: 157 uH, 405 V, 65 kHz gives 9.9 A peak-to-peak', status: AUX.STATUS.ref,
      run: function () { const got = pfcRipple(405, 157e-6, 65e3); return { got: got, want: 9.9, unit: 'A', pass: tol(got, 9.9, 0.01) }; } },
    { id: 'bulk.8k', title: 'Bulk ripple at 8 kW (reference 3.4 mF)', source: 'Infineon reports about 23 V; this check reproduces our earlier 19.2 V at P_in = 8 kW / 0.963, 50 Hz, 3.4 mF, 405 V', status: AUX.STATUS.draft,
      run: function () { const got = bulkRipple(8000 / ETA_FIT, 50, 3.4e-3, 405); return { got: got, want: 19.2, unit: 'V', pass: tol(got, 19.2, 0.01) }; } },
    { id: 'bulk.8k.lowC', title: 'Bulk ripple at 8 kW, capacitance 20% low', source: 'Same inputs with 2.72 mF; earlier result 24.0 V. Brackets the reported 23 V', status: AUX.STATUS.draft,
      run: function () { const got = bulkRipple(8000 / ETA_FIT, 50, 3.4e-3 * 0.8, 405); return { got: got, want: 24.0, unit: 'V', pass: tol(got, 24.0, 0.01) }; } },
    { id: 'bulk.5k5', title: 'Bulk ripple at 5.5 kW', source: 'Earlier result 13.2 V at 50 Hz, 3.4 mF, 405 V', status: AUX.STATUS.draft,
      run: function () { const got = bulkRipple(5500 / ETA_FIT, 50, 3.4e-3, 405); return { got: got, want: 13.2, unit: 'V', pass: tol(got, 13.2, 0.01) }; } },
    { id: 'mech.air', title: 'Enclosure airflow for an air temperature rise', source: 'Hand calculation: Q = P / (rho cp dT) = 100 W / (1.2 kg/m³ x 1005 J/(kg K) x 10 K) = 8.292 L/s = 17.57 cfm', status: AUX.STATUS.ref,
      run: function () { const m = AUX.modules.mech, p = Object.assign({}, m.defaults, { airRise: 10, fanFactor: 1 }), got = m.solve(p, [], 100, 40).outputs.cfmNeed; return { got: got, want: 17.57, unit: 'cfm', pass: tol(got, 17.57, 0.002) }; } },
    { id: 'mech.rsa', title: 'Heatsink sink-to-air resistance needed', source: 'Hand calculation: two 10 W devices, 110 °C junction, 0.5 + 0.6 K/W junction to sink: sink 99 °C, (99 - 40) / 20 W = 2.95 K/W', status: AUX.STATUS.ref,
      run: function () { const m = AUX.modules.mech, got = m.solve(Object.assign({}, m.defaults), [{ name: 'x', loss: 10, n: 2 }], 100, 40).outputs.RsaReq; return { got: got, want: 2.95, unit: 'K/W', pass: tol(got, 2.95, 1e-9) }; } },
    { id: 'fb.energy', title: 'Flyback energy balance', source: 'Identity: 0.5 Lp Ipk^2 f = P_in at the design point', status: AUX.STATUS.ref,
      run: function () { const p = AUX.modules.flyback.defaults, r = AUX.modules.flyback.solve(p).outputs; return { got: r.energyCheck, want: 1, unit: '', pass: tol(r.energyCheck, 1, 1e-9) }; } },
    { id: 'fb.roundtrip', title: 'Flyback duty round trip', source: 'Operating point at Vin_min with the sized Lp must return the chosen Dmax', status: AUX.STATUS.ref,
      run: function () { const p = AUX.modules.flyback.defaults, r = AUX.modules.flyback.solve(p).outputs; return { got: r.ops[0].D, want: p.Dmax, unit: '', pass: tol(r.ops[0].D, p.Dmax, 1e-9) }; } },
    { id: 'fb.om.ipk', title: 'Flyback primary peak current against OpenMagnetics', source: 'Analytic model evaluated at OpenMagnetics 1.7.44 Lp and n, 375 V in, 30 W; OM peak 0.5999 A', status: AUX.STATUS.ref,
      run: function () { const o = omPoint(); return { got: o.Ipk, want: OM_RECORD.primary.peak, unit: 'A', pass: tol(o.Ipk, OM_RECORD.primary.peak, 0.02) }; } },
    { id: 'fb.om.irms', title: 'Flyback primary RMS current against OpenMagnetics', source: 'Same run; OM RMS 0.2019 A', status: AUX.STATUS.ref,
      run: function () { const o = omPoint(); return { got: o.Irms_p, want: OM_RECORD.primary.rms, unit: 'A', pass: tol(o.Irms_p, OM_RECORD.primary.rms, 0.03) }; } },
    { id: 'fb.om.isec', title: 'Flyback secondary RMS current against OpenMagnetics', source: 'Same run; OM RMS 2.979 A', status: AUX.STATUS.ref,
      run: function () { const o = omPoint(); return { got: o.Isec_rms, want: OM_RECORD.secondary.rms, unit: 'A', pass: tol(o.Isec_rms, OM_RECORD.secondary.rms, 0.04) }; } }
  ];
  const HB = () => Object.assign({}, AUX.modules.hbres.defaults);
  tests.push({ id: 'hb.res', title: 'Series-resonant power at resonance', source: 'Identity: at resonance P = (2 Vdc / pi)^2 / 2 x Rwork / (Rwork + Rcoil)^2', status: AUX.STATUS.ref,
    run: function () { const p = HB(), f0 = 1 / (2 * Math.PI * Math.sqrt(p.L_uH * 1e-6 * p.C_uF * 1e-6)), R = p.Rwork + p.Rcoil, want = Math.pow(2 * p.Vdc_nom / Math.PI, 2) / 2 * p.Rwork / (R * R), got = AUX.modules.hbres.powerFHA(f0, p.Vdc_nom, p); return { got: got, want: want, unit: 'W', pass: tol(got, want, 1e-9) }; } });
  tests.push({ id: 'hb.solve', title: 'Series-resonant frequency solve returns the target power', source: 'The solved frequency, put back into the power formula, must give the target', status: AUX.STATUS.ref,
    run: function () { const p = HB(), f = AUX.modules.hbres.solveF(p.Pwork, p.Vdc_nom, p), got = AUX.modules.hbres.power(f, p.Vdc_nom, p); return { got: got, want: p.Pwork, unit: 'W', pass: tol(got, p.Pwork, 1e-6) }; } });
  // Recorded 17 Dec 2026: RK4 time-domain simulation of the ideal circuit (0 to 400 V square wave into R 5.0 ohm, L 120 uH, C 0.5 uF),
  // run at the frequency the model solves for 2 kW. A numerical check of the model's own assumptions, not a measurement.
  // Added 18 Dec 2026: capacitor peak including its Vdc/2 DC level (single series capacitor), from a second, independent RK4 run of the same circuit (Python, 4000 steps per period, 600 periods).
  const SIM = { f: 25832.3, P: 2006.664, Ipk: 28.705, Ioff: 27.039, Vc: 359.894, Vcpk: 559.895 };
  function hbAt() { const p = HB(), o = AUX.modules.hbres.opPoint(p.Vdc_nom, SIM.f, p); return o; }
  [['hb.sim.p', 'Series-resonant power against time-domain simulation', 'P', 'Pwork', 'W', 0.01], ['hb.sim.i', 'Series-resonant peak current against time-domain simulation', 'Ipk', 'Ipk', 'A', 0.01], ['hb.sim.vc', 'Resonant capacitor voltage against time-domain simulation', 'Vc', 'Vc', 'V', 0.01], ['hb.sim.off', 'Switch turn-off current against time-domain simulation', 'Ioff', 'Ioff', 'A', 0.01], ['hb.sim.vcpk', 'Resonant capacitor peak voltage including its DC level against time-domain simulation', 'Vcpk', 'Vc_pk', 'V', 0.01]].forEach(function (d) {
    tests.push({ id: d[0], title: d[1], source: 'RK4 simulation of the ideal circuit at ' + SIM.f + ' Hz gives ' + SIM[d[2]] + ' ' + d[4] + (d[0] === 'hb.sim.off' ? '. Tolerance 1%: before 18 Dec 2026 the first-harmonic model was 12% low here and passed only on a 15% tolerance' : ''), status: AUX.STATUS.ref,
      run: function () { const got = hbAt()[d[3]]; return { got: got, want: SIM[d[2]], unit: d[4], pass: tol(got, SIM[d[2]], d[5]) }; } });
  });
  tests.push({ id: 'emi.limit', title: 'Class B average limit at 150 kHz, 500 kHz and 1 MHz', source: 'CISPR 32 / EN 55032 Class B average limits as recalled: 56 dBuV falling to 46 dBuV across 150 to 500 kHz, then 46 dBuV. Confirm against the standard text', status: AUX.STATUS.draft,
    run: function () { const L = AUX.modules.emi.limitAvg, got = L('Class B', 150e3) + L('Class B', 500e3) + L('Class B', 1e6); return { got: got, want: 148, unit: 'dBuV', pass: tol(got, 148, 1e-9) }; } });
  tests.push({ id: 'emi.dis', title: 'X-capacitor discharge identity', source: 'Identity: R x C x ln(Vpk / 60) = t at the largest allowed resistor', status: AUX.STATUS.ref,
    run: function () { const p = Object.assign({}, AUX.modules.emi.defaults, { Vac_min: 180, Vac_max: 277, fline: 50, Iline: 10, fsw: 65, dI_pp: 5, Cbulk: 1e-3 }), r = AUX.modules.emi.solve(p).outputs, got = r.RdisMax * r.CxTot * Math.log(Math.SQRT2 * 277 / p.vDis); return { got: got, want: p.tDis_s, unit: 's', pass: tol(got, p.tDis_s, 1e-9) }; } });
  tests.push({ id: 'ctl.arm', title: 'Heater never starts until the knob has been taken low', source: 'Safe-start rule from the team: after power-up, switch-on, a mains loss or a fault, only a knob at its low position arms the heater', status: AUX.STATUS.ref,
    run: function () { const C = AUX.modules.control, p = C.defaults; let s = { state: 'OFF', knob: 80 }; const seq = [{ t: 'powerRestored' }, { t: 'knob', v: 80 }, { t: 'vessel', v: 'good' }, { t: 'knob', v: 60 }]; let ever = false; seq.forEach(function (e) { s = C.step(s, e, p); ever = ever || s.heat; }); const before = ever; s = C.step(s, { t: 'knob', v: 2 }, p); s = C.step(s, { t: 'knob', v: 50 }, p); s = C.step(s, { t: 'vessel', v: 'good' }, p); const ok = !before && s.heat; return { got: ok ? 1 : 0, want: 1, unit: '', pass: ok }; } });
  tests.push({ id: 'ctl.remove', title: 'Lifting the vessel stops the heater and it stays off until the knob is cycled', source: 'Presence rule from the team; resume window set to zero', status: AUX.STATUS.ref,
    run: function () { const C = AUX.modules.control, p = Object.assign({}, C.defaults, { resumeAfterRemoval_s: 0 }); let s = { state: 'HEATING', knob: 50 }; s = C.step(s, { t: 'vessel', v: 'none' }, p); const stopped = !s.heat; s = C.step(s, { t: 'vessel', v: 'good' }, p); const stays = !s.heat; s = C.step(s, { t: 'knob', v: 1 }, p); s = C.step(s, { t: 'knob', v: 40 }, p); s = C.step(s, { t: 'vessel', v: 'good' }, p); const ok = stopped && stays && s.heat; return { got: ok ? 1 : 0, want: 1, unit: '', pass: ok }; } });
  tests.push({ id: 'ctl.detectRL', title: 'Detection uses inductance when resistance cannot separate pans', source: 'Hand calculation: Lacc,min 100 uH, refused pan 50 uH at equal resistance, 0.5 uF +/-5% at 30 kHz: dL = 0.05 / (w^2 C) = 2.814 uH, margin (100 - 2.814) / (50 + 2.814) = 1.8402', status: AUX.STATUS.ref,
    run: function () { const C = AUX.modules.control, H = AUX.modules.hbres, hb = Object.assign({}, H.defaults, { L_uH: 100, C_uF: 0.5, tolC: 5, Rwork: 3, Rcoil: 0.1 }), out = H.solve(hb).outputs;
      const v = C.vessel(C.defaults, hb, out, [['pan', 1, 1, 1], ['non-magnetic', 1, 0.5, 0], ['none', 0, 2, 0]]);
      const want = (100 - 2.81436) / (50 + 2.81436); return { got: v.marginRL, want: want, unit: 'x', pass: tol(v.marginRL, want, 1e-4) && v.closest.name === 'non-magnetic' }; } });
  // SRM phase leg: an independent time-domain integration of v = R i + L(theta) di/dt + i w dL/dtheta with a hysteresis chopper
  function srmSim() {
    const S = AUX.modules.srmleg, p = S.defaults, o = S.solve(p).outputs, w = o.w, dt = 1e-6, Vlow = p.Vdc * (1 - p.busTol / 100);
    const Lend = p.La_mH * 1e-3 * p.ksatA, Lu = p.Lu_mH * 1e-3, slope = (p.La_mH - p.Lu_mH) * 1e-3 / o.stepAng; // H per rad, as the model uses
    // The held part of the stroke: the rotor moves through the rise of the inductance (unaligned value to the aligned plateau over one step angle) and then sits on the plateau
    let i = o.Ipk - p.dI / 2, on = true, tOnSum = 0, T = 0, edges = 0, last = on, iSum = 0, th = 0;
    const tHold = Math.max(o.thold, 1e-4), n = Math.round(tHold / dt);
    for (let k = 0; k < n; k++) {
      th = w * k * dt; const rise = th < o.stepAng;
      const L = rise ? Lu + (Lend - Lu) * th / o.stepAng : Lend, e = rise ? i * w * slope : 0, v = on ? Vlow : (p.chop === 'hard' ? -Vlow : -p.Vf);
      i += dt * (v - p.Rph * i - e) / L;
      if (i >= o.Ipk + p.dI / 2) on = false; else if (i <= o.Ipk - p.dI / 2) on = true;
      if (on !== last) { edges++; last = on; }
      if (on) tOnSum += dt; T += dt; iSum += i * dt;
    }
    // removal of the flux from the peak at the end of the stroke, both switches off, current through the diodes
    let j = o.Ipk, lam = Lend * j, t = 0; const f = Lend;
    while (j > 0 && t < 0.01) { j += dt * (-(Vlow + 2 * p.Vf) - p.Rph * j) / f; t += dt; }
    return { Don: tOnSum / T, fchop: edges / 2 / T, Iavg: iSum / T, tFall: t, o: o, p: p };
  }
  tests.push({ id: 'srm.duty', title: 'SRM held-current on-time fraction matches a time-domain integration', source: 'Independent integration of the phase voltage equation with hysteresis chopping, 1 us steps, defaults', status: AUX.STATUS.ref,
    run: function () { const r = srmSim(); return { got: r.o.Don, want: r.Don, unit: '', pass: Math.abs(r.o.Don - r.Don) / r.Don < 0.05 }; } });
  tests.push({ id: 'srm.fchop', title: 'SRM chopping frequency matches a time-domain integration', source: 'Same integration; edges counted over the held part of the stroke', status: AUX.STATUS.ref,
    run: function () { const r = srmSim(); return { got: r.o.fchop, want: r.fchop, unit: 'Hz', pass: Math.abs(r.o.fchop - r.fchop) / r.fchop < 0.15 }; } });
  tests.push({ id: 'srm.fall', title: 'SRM flux removal time matches a time-domain integration', source: 'Current taken from the peak to zero against the bus plus two diode drops; the model neglects the winding resistance and the diode drops', status: AUX.STATUS.ref,
    run: function () { const r = srmSim(); return { got: r.o.tfall, want: r.tFall, unit: 's', pass: Math.abs(r.o.tfall - r.tFall) / r.tFall < 0.05 }; } });
  tests.push({ id: 'srm.energy', title: 'SRM energy per stroke times strokes per second equals the air-gap power', source: 'Identity: Pag = m f_ph W, and W = ku dL Ipk^2 / 2', status: AUX.STATUS.ref,
    run: function () { const S = AUX.modules.srmleg, p = S.defaults, o = S.solve(p).outputs, P = p.m * o.fph * p.ku * (p.La_mH - p.Lu_mH) * 1e-3 * o.Ipk * o.Ipk / 2; return { got: P, want: o.Pag, unit: 'W', pass: Math.abs(P - o.Pag) / o.Pag < 1e-9 }; } });
  function omPoint() {
    const R = OM_RECORD, p = Object.assign({}, AUX.modules.flyback.defaults, { Pout: R.Iout * R.Vo, Vo: R.Vo, Vf: R.Vf, eta: R.eta, fsw: R.f / 1e3 });
    return AUX.modules.flyback.opPoint(p, R.Vin, R.Lp, R.n);
  }
  // Which applications each test is relevant to. The Infineon bulk-ripple figures belong to the server PSU only; the resonant-stage
  // identities to the heater only; the PFC, auxiliary flyback and mains filter apply to every application.
  const APPS_OF = { 'bulk.8k': ['psu'], 'bulk.8k.lowC': ['psu'], 'bulk.5k5': ['psu'], 'hb.res': ['ind'], 'hb.solve': ['ind'], 'hb.sim.p': ['ind'], 'hb.sim.i': ['ind'], 'hb.sim.vc': ['ind'], 'hb.sim.vcpk': ['ind'], 'hb.sim.off': ['ind'], 'ctl.arm': ['ind'], 'ctl.detectRL': ['ind'], 'ctl.remove': ['ind'], 'srm.duty': ['srm'], 'srm.fchop': ['srm'], 'srm.fall': ['srm'], 'srm.energy': ['srm'] };
  const appliesTo = (id, app) => !app || !APPS_OF[id] || APPS_OF[id].indexOf(app) >= 0;
  function runTests(app) { return tests.filter(function (t) { return appliesTo(t.id, app); }).map(function (t) { const r = t.run(); return { id: t.id, title: t.title, source: t.source, status: t.status, got: r.got, want: r.want, unit: r.unit, pass: r.pass }; }); }
  AUX.register({ id: 'reference', title: 'PFC inductor and bulk capacitor', status: AUX.STATUS.draft, validity: 'Boost PFC at 50% duty worst case; line-frequency ripple from input power', defaults: defaults, solve: solve, tests: tests, runTests: runTests, OM_RECORD: OM_RECORD, ETA_FIT: ETA_FIT, appliesTo: appliesTo });
})(typeof window !== 'undefined' ? window : globalThis);
