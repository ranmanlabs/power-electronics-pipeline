/* Application nuances for the 2 kW induction heater: how the user's power setpoint (a potentiometer, for example) maps onto the
   resonant inverter, and what the controller's timing and converter resolution do to the power it can hold. Draft: first-harmonic power
   model of the stage, ideal timer quantisation, no control-loop dynamics. */
(function (root) {
  'use strict';
  const AUX = root.AUX, M = AUX.modules;
  const defaults = {
    PsetMin_W: 200, PsetMax_W: 2000,       // power range the user can ask for (proposal; the minimum is a decision for Vaidahi and Aman)
    taper: 'linear',                       // setpoint to power mapping: linear or log
    adcBits: 12, noise_lsb: 2,             // converter resolution, noise on the setpoint input
    filter_ms: 50, hyst_pct: 0.5, ramp_pct_s: 100,   // setpoint filter, hysteresis on the setpoint, slew rate of the power command
    timer_MHz: 100, hires: 0,              // PWM timer clock; 0 for plain, or the factor of a high-resolution timer (e.g. 32)
    stepTarget_pct: 1,                     // largest acceptable power step from one timer count
    // safe start: the heater only arms after the knob has been taken low, and always starts from the unarmed state
    knobLow_pct: 5, knobDwell_ms: 500, mainsLost_ms: 20, resumeAfterRemoval_s: 0, removalCut_ms: 20,
    // vessel probe: a short burst at a fixed frequency and reduced bus voltage, read from the coil current
    fProbe_kHz: 30, Vprobe_V: 100, probeCycles: 20, detectMargin: 1.3
  };
  // Utensil classes. The multipliers scale the coil resistance reflected by the workpiece and the coil inductance away from the values
  // entered on the Half-bridge tab. They are illustrative assumptions to be replaced by measurements on the real coil.
  const UTENSILS = [
    ['Ferromagnetic pan, centred (as entered)', 1, 1, 1],
    ['Ferromagnetic pan, small or off-centre', 0.4, 0.95, 1],
    ['Magnetic stainless pan', 0.8, 0.97, 1],
    ['Non-magnetic stainless pan', 0.2, 0.9, 0],
    ['Aluminium or copper pan', 0.1, 0.8, 0],
    ['Small ferrous object (spoon, knife)', 0.05, 0.99, 0],
    ['No vessel', 0, 1, 0]
  ];
  const SETPOINTS = [0, 10, 25, 50, 75, 100];
  function map(frac, p) { const f = Math.min(1, Math.max(0, frac)); const lo = p.PsetMin_W, hi = p.PsetMax_W; return p.taper === 'log' && lo > 0 ? lo * Math.pow(hi / lo, f) : lo + (hi - lo) * f; }
  function solve(p, hb, hbOut) {
    const checks = [], H = M.hbres, Vn = hb.Vdc_nom, Vlow = Vn * (1 - hb.busTol / 100), Vhigh = Vn * (1 + hb.busTol / 100);
    const fLo = hbOut.fLo, fHi = hbOut.fHi, fclk = p.timer_MHz * 1e6 * (p.hires > 0 ? p.hires : 1);
    const rows = SETPOINTS.map(sp => { const P = map(sp / 100, p), f = H.solveF(P, Vn, hb), df = f ? f * f / fclk : null; let step = null;
      if (f) { const h = 1; const dP = (H.power(f - h, Vn, hb) - H.power(f + h, Vn, hb)) / (2 * h); step = Math.abs(dP) * df / P * 100; }
      return { sp: sp, P: P, f: f, df: df, step: step }; });
    const Pfloor = H.power(fHi, Vhigh, hb), PmaxLo = H.power(fLo, Vlow, hb);
    const adcStep = (p.PsetMax_W - p.PsetMin_W) / Math.pow(2, p.adcBits), adcStepPct = adcStep / p.PsetMax_W * 100, noisePct = p.noise_lsb * adcStepPct;
    const worstStep = Math.max.apply(null, rows.filter(r => r.step != null).map(r => r.step).concat([0]));
    if (p.PsetMin_W < Pfloor) checks.push(AUX.check('warn', 'ctl.floor', 'The lowest requested power (' + AUX.num(p.PsetMin_W, 4) + ' W) is below what frequency control alone can hold: at the highest allowed frequency (' + AUX.si(fHi, 'Hz') + ') and the high bus the stage still delivers ' + AUX.num(Pfloor, 4) + ' W.', 'Raise the minimum setpoint to ' + AUX.num(Pfloor, 4) + ' W, allow a higher maximum frequency, or add burst (pulse-skipping) or phase-shift control below that power. Decide which with Vaidahi and Aman.'));
    else checks.push(AUX.check('ok', 'ctl.floor', 'Frequency control reaches the lowest requested power (' + AUX.num(Pfloor, 4) + ' W at the highest frequency and bus).'));
    if (p.PsetMax_W > PmaxLo) checks.push(AUX.check('bad', 'ctl.max', 'The highest requested power (' + AUX.num(p.PsetMax_W, 4) + ' W) is more than the stage delivers at its lowest allowed frequency and low bus (' + AUX.num(PmaxLo, 4) + ' W).', 'Lower the maximum setpoint, or retune the coil and capacitor (Half-bridge tab).'));
    else checks.push(AUX.check('ok', 'ctl.max', 'The stage can reach the highest requested power (' + AUX.num(PmaxLo, 4) + ' W available at low bus).'));
    if (worstStep > p.stepTarget_pct) checks.push(AUX.check('warn', 'ctl.step', 'One timer count changes the power by up to ' + AUX.num(worstStep, 3) + '% (' + AUX.num(p.timer_MHz, 3) + ' MHz timer' + (p.hires > 0 ? ', x' + p.hires + ' high resolution' : '') + '), more than the ' + p.stepTarget_pct + '% allowed. The loop will hunt.', 'Use a high-resolution timer, a faster timer clock, or dither the period between counts.'));
    else checks.push(AUX.check('ok', 'ctl.step', 'Timer resolution gives power steps of at most ' + AUX.num(worstStep, 3) + '%.'));
    if (noisePct > p.hyst_pct) checks.push(AUX.check('warn', 'ctl.noise', 'Setpoint noise (' + p.noise_lsb + ' counts, ' + AUX.num(noisePct, 3) + '% of full power) is larger than the ' + p.hyst_pct + '% hysteresis, so the power will flicker with the knob still.', 'Raise the hysteresis to at least ' + AUX.num(noisePct, 3) + '%, filter harder, or use more converter bits.'));
    else checks.push(AUX.check('ok', 'ctl.noise', 'Setpoint noise stays inside the hysteresis band.'));
    return { outputs: { rows: rows, Pfloor: Pfloor, PmaxLo: PmaxLo, adcStep: adcStep, adcStepPct: adcStepPct, noisePct: noisePct, worstStep: worstStep, fclk: fclk }, checks: checks };
  }
  function vessel(p, hb, hbOut, utensils) {
    const H = M.hbres, Vn = hb.Vdc_nom, fw = hbOut.ops[1].f || hbOut.f0 * 1.1, fp = p.fProbe_kHz * 1e3, fclk = p.timer_MHz * 1e6 * (p.hires > 0 ? p.hires : 1);
    const rows = utensils.map(u => { const q = Object.assign({}, hb, { Rwork: Math.max(hb.Rwork * u[1], 0), L_uH: hb.L_uH * u[2] });
      const pr = H.opPoint(p.Vprobe_V, fp, q), wk = H.opPoint(Vn, fw, q);
      return { name: u[0], accept: !!u[3], Ipk_probe: pr.Ipk, Rtot: q.Rwork + q.Rcoil, tanphi: Math.tan(pr.phi), Rwork: q.Rwork, L: q.L_uH, P_heat: wk.Pwork, Ipk_work: wk.Ipk }; });
    const acc = rows.filter(r => r.accept), rej = rows.filter(r => !r.accept);
    const rng = (a, k) => a.length ? [Math.min.apply(null, a.map(r => r[k])), Math.max.apply(null, a.map(r => r[k]))] : null;
    const iA = rng(acc, 'Ipk_probe'), iR = rng(rej, 'Ipk_probe'), rA = rng(acc, 'Rtot'), rR = rng(rej, 'Rtot');
    const sepI = iA && iR ? (iA[0] > iR[1] || iA[1] < iR[0]) : null, sepR = rA && rR ? rA[0] > rR[1] : null;
    const marginR = sepR ? rA[0] / rR[1] : null;
    const weakest = acc.length ? acc.reduce((m, r) => r.Rtot < m.Rtot ? r : m, acc[0]) : null;
    const tReq = weakest ? 0.1 / Math.abs(weakest.tanphi) / (2 * Math.PI * fp) : null;   // timing accuracy for a 10% error in the resistance read from current and phase
    // Resistance and inductance together. The probe reads the impedance R + jX from current amplitude and phase; the inductance follows as
    // L = (X + 1 / (w C)) / w, so the resonant capacitor's tolerance makes it uncertain by tol / (w^2 C). Accepted window: R at least the
    // weakest accepted, L inside the accepted range widened by that uncertainty. Each refused class is refused by whichever criterion puts it
    // furthest outside the window (worst case of the uncertainty), and the detection margin is the smallest of those over the refused classes.
    const wp = 2 * Math.PI * fp, dL = (hb.tolC || 0) / 100 / (wp * wp * hb.C_uF * 1e-6) * 1e6;
    const lA = rng(acc, 'L');
    let marginRL = null, closest = null;
    if (rA && lA) rej.forEach(r => {
      const byR = rA[0] / r.Rtot, byLlo = (lA[0] - dL) / (r.L + dL), byLhi = (r.L - dL) / (lA[1] + dL);
      const best = Math.max(byR, byLlo, byLhi);
      r.reject = { margin: best, by: best === byR ? 'resistance' : (best === byLlo ? 'inductance (low)' : 'inductance (high)') };
      if (marginRL == null || best < marginRL) { marginRL = best; closest = r; }
    });
    const nv = rows[rows.length - 1], ref = rows[0];
    return { rows: rows, fw: fw, sepI: sepI, sepR: sepR, marginR: marginR, iA: iA, iR: iR, rA: rA, rR: rR, lA: lA, dL: dL, marginRL: marginRL, closest: closest, tReq: tReq, tRes: 1 / fclk, weakest: weakest, nvFactor: nv.Ipk_work / ref.Ipk_work, nv: nv, ref: ref };
  }
  function vesselChecks(p, v) {
    const c = [];
    if (!v.iA || !v.iR) c.push(AUX.check('warn', 'ctl.detect', 'Accepted or rejected utensil classes are missing, so detection cannot be judged.', 'Mark at least one class accepted and one rejected.'));
    else {
      const num = AUX.num, lw = num(v.lA[0], 3) + ' to ' + num(v.lA[1], 3) + ' µH', unc = ' The inductance comes from the probe\'s reactance, so it relies on knowing the resonant capacitor: its tolerance makes the reading uncertain by ±' + num(v.dL, 2) + ' µH at ' + p.fProbe_kHz + ' kHz, included here.';
      const cur = ' Current alone ' + (v.sepI ? 'also separates them.' : 'does not: the probe at ' + p.fProbe_kHz + ' kHz reads ' + num(v.iA[0], 3) + ' to ' + num(v.iA[1], 3) + ' A for accepted and ' + num(v.iR[0], 3) + ' to ' + num(v.iR[1], 3) + ' A for refused, so the phase must be measured too.');
      const list = v.rows.filter(r => !r.accept && r.reject).map(r => r.name + ' by ' + r.reject.by + ' (' + num(r.reject.margin, 3) + ' ×)').join('; ');
      const src = ' Utensil values are model or assumed figures until real pans are measured on the coil.';
      if (v.sepR && v.marginR >= p.detectMargin) c.push(AUX.check('ok', 'ctl.detect', 'Resistance read from current and phase separates accepted from refused utensils by a factor of ' + num(v.marginR, 3) + '.' + cur + src));
      else if (v.marginRL != null && v.marginRL >= p.detectMargin) c.push(AUX.check('ok', 'ctl.detect', 'Resistance alone separates accepted from refused utensils by only ' + (v.sepR ? num(v.marginR, 3) + ' ×' : 'nothing (the ranges overlap)') + ', below the ' + p.detectMargin + ' × wanted, but resistance and inductance together do, by at least ' + num(v.marginRL, 3) + ' ×: accepted pans read at least ' + num(v.rA[0], 3) + ' Ω and ' + lw + '. ' + list + '.' + unc + src));
      else c.push(AUX.check('warn', 'ctl.detect', 'Neither resistance nor inductance separates accepted from refused utensils with the ' + p.detectMargin + ' × margin wanted. Closest: ' + (v.closest ? v.closest.name + ', refused by ' + v.closest.reject.by + ' with only ' + num(v.closest.reject.margin, 3) + ' ×' : '–') + ' (resistance alone: ' + (v.sepR ? num(v.marginR, 3) + ' ×' : 'overlapping') + ').' + unc + src, 'Calibrate out the capacitor tolerance (measure the empty coil\'s reactance once at production), probe at a frequency where the classes differ more, revise which classes are accepted, or measure real utensils on the coil to replace the model values.'));
    }
    if (v.tReq != null) c.push(AUX.check(v.tReq < 5 * v.tRes ? 'warn' : 'ok', 'ctl.phase', 'A 10% error in the resistance needs the current-to-voltage timing known to ' + AUX.num(v.tReq * 1e9, 3) + ' ns at the weakest accepted vessel; one timer count is ' + AUX.num(v.tRes * 1e9, 3) + ' ns.', v.tReq < 5 * v.tRes ? 'Probe closer to resonance (a lower probe frequency makes the phase easier to read), average over more cycles, or use a faster or high-resolution timer.' : null));
    c.push(AUX.check(v.nvFactor > 1.5 ? 'warn' : 'ok', 'ctl.remove', 'If the vessel is lifted at the full-power frequency (' + AUX.si(v.fw, 'Hz') + '), the coil current rises to ' + AUX.num(v.nv.Ipk_work, 3) + ' A peak, ' + AUX.num(v.nvFactor, 3) + ' times the normal ' + AUX.num(v.ref.Ipk_work, 3) + ' A, until the controller reacts.', 'Set the hardware over-current trip below the rating of the switches and capacitor at this current, stop the drive within ' + p.removalCut_ms + ' ms, and raise the frequency on a sudden current rise.'));
    return c;
  }
  // Safe-start and vessel logic as a pure state machine, so that it can be tried here and later checked against the firmware.
  const STATES = { OFF: 'Off', UNARMED: 'Waiting for the knob to be taken low', ARMED: 'Armed, heater off', DETECT: 'Looking for a vessel', HEATING: 'Heating', NOPAN: 'No suitable vessel, heater off', FAULT: 'Fault latched' };
  function step(st, ev, p) {
    const lo = p.knobLow_pct, kn = st.knob == null ? 0 : st.knob; let s = Object.assign({}, st), note = '';
    if (ev.t === 'knob') { s.knob = ev.v; }
    if (ev.t === 'powerRestored' || ev.t === 'switchOn' || ev.t === 'mainsLost') { s.state = 'UNARMED'; note = ev.t === 'powerRestored' ? 'Power came back: always start unarmed, whatever the knob shows.' : ev.t === 'switchOn' ? 'Switched on: start unarmed.' : 'Mains lost for longer than ' + p.mainsLost_ms + ' ms: treated as a power cut, so unarmed.'; }
    else if (ev.t === 'switchOff') { s.state = 'OFF'; note = 'Switched off.'; }
    else if (ev.t === 'fault') { s.state = 'FAULT'; note = 'Fault latched: heater off until the knob is taken low and the fault cleared.'; }
    else if (s.state === 'FAULT') { if (ev.t === 'clear') { s.state = 'UNARMED'; note = 'Fault cleared: unarmed until the knob is low.'; } }
    else if (ev.t === 'knob') {
      if (s.state === 'UNARMED') { if (ev.v <= lo) { s.state = 'ARMED'; note = 'Knob held at or below ' + lo + '% for ' + p.knobDwell_ms + ' ms: armed.'; } else note = 'Knob at ' + ev.v + '%: ignored until it has been taken low.'; }
      else if (s.state === 'ARMED') { if (ev.v > lo) { s.state = 'DETECT'; note = 'Knob raised: probing for a vessel.'; } }
      else if (s.state === 'HEATING') { if (ev.v <= lo) { s.state = 'ARMED'; note = 'Knob at low: heater off, armed.'; } else note = 'Power follows the knob.'; }
      else if (s.state === 'NOPAN') { if (ev.v <= lo) { s.state = 'ARMED'; note = 'Knob at low: armed.'; } }
      else if (s.state === 'DETECT') { if (ev.v <= lo) { s.state = 'ARMED'; note = 'Knob at low: stopped probing.'; } }
    }
    else if (ev.t === 'vessel') {
      s.vessel = ev.v;
      if (s.state === 'DETECT' || s.state === 'NOPAN') {
        if (ev.v === 'good') {
          if (s.state === 'NOPAN' && st.removedAt && !(p.resumeAfterRemoval_s > 0 && (ev.after || 0) <= p.resumeAfterRemoval_s && kn > lo)) { note = 'Vessel is back' + (p.resumeAfterRemoval_s > 0 ? ' after more than ' + p.resumeAfterRemoval_s + ' s' : ', but the knob has not been cycled') + ': stays off until the knob is taken low and raised again.'; }
          else { s.state = 'HEATING'; s.removedAt = false; note = 'Suitable vessel found: heating at the knob setting.'; }
        } else { s.state = 'NOPAN'; note = ev.v === 'bad' ? 'Unsuitable utensil: not heating.' : 'No vessel: retrying every probe interval.'; }
      }
      else if (s.state === 'HEATING' && ev.v !== 'good') { s.state = 'NOPAN'; note = 'Vessel ' + (ev.v === 'none' ? 'removed' : 'changed to an unsuitable one') + ': drive stopped within ' + p.removalCut_ms + ' ms.' + (p.resumeAfterRemoval_s > 0 ? ' Resumes if a suitable vessel returns within ' + p.resumeAfterRemoval_s + ' s.' : ' Returning the vessel restarts only after the knob is cycled.'); s.removedAt = true; }
    }
    if (s.state === 'ARMED' || s.state === 'UNARMED') s.removedAt = false;
    s.heat = s.state === 'HEATING'; s.note = note || 'No change.';
    return s;
  }
  // Proposed signal list for the heater controller. Every entry is a proposal for the team to edit, not a design decision.
  const IO_DEFAULT = [
    ['Power setpoint (potentiometer)', 'in', 'analog', '0 to 3.3 V', '100 Hz', 'User power command; filtered and slewed'],
    ['DC link voltage', 'in', 'analog', '0 to 450 V (divider)', '10 kHz', 'Bus regulation, power estimate, over and under-voltage'],
    ['Mains voltage', 'in', 'analog', '0 to 320 V ac (isolated sense)', '10 kHz', 'PFC reference, brown-out, line frequency'],
    ['Mains current', 'in', 'analog', '0 to 25 A pk (shunt or CT)', '65 kHz', 'PFC current loop, input power'],
    ['Resonant (coil) current', 'in', 'analog', '0 to 40 A pk (CT)', 'each cycle', 'Power estimate, pan detection, phase for the soft-switching loop'],
    ['Heatsink / switch temperature', 'in', 'analog', 'NTC', '10 Hz', 'Derating and over-temperature'],
    ['Coil / capacitor temperature', 'in', 'analog', 'NTC', '10 Hz', 'Derating and over-temperature'],
    ['Aux rail monitor (18 V)', 'in', 'analog', '0 to 3.3 V (divider)', '1 kHz', 'Under-voltage lock-out of the drive'],
    ['Start / stop', 'in', 'digital', 'switch', '1 kHz', 'Enable heating'],
    ['Over-current trip', 'in', 'digital', 'comparator latch', 'hardware', 'Cycle-by-cycle shutdown independent of firmware'],
    ['Gate-driver fault', 'in', 'digital', 'open drain', 'hardware', 'Desaturation and under-voltage report'],
    ['Thermal switch', 'in', 'digital', 'contact', '10 Hz', 'Independent over-temperature'],
    ['Zero crossing', 'in', 'digital', 'edge', 'line', 'Line synchronisation'],
    ['Half-bridge PWM (high and low)', 'out', 'digital', 'complementary with dead time', 'timer', 'Drive the resonant stage'],
    ['PFC PWM', 'out', 'digital', 'one per phase', 'timer', 'Drive the totem-pole PFC'],
    ['Inrush bypass relay', 'out', 'digital', 'coil driver', '-', 'Bypass the limiter after pre-charge'],
    ['Fan', 'out', 'digital', 'PWM', '1 kHz', 'Cooling'],
    ['Status (LED, buzzer, display)', 'out', 'digital', 'GPIO / bus', '10 Hz', 'State and fault codes to the user'],
    ['Gate-driver enable', 'out', 'digital', 'GPIO', '-', 'Hardware-level disable of the drive']
  ];
  const LOOPS = [
    ['Power loop', 'The setpoint (after filtering, hysteresis and slew limiting) becomes a power command. The controller estimates input or coil power and adjusts the switching frequency above resonance with a slow PI loop, using the frequency-versus-power table from the Half-bridge tab as feed-forward.'],
    ['Soft-switching loop', 'Keeps the current lagging the switch voltage by enough to turn off at the current the ZVS check needs. Measure the phase between the coil-current zero-crossing and the drive, and never let the frequency fall below the tuned minimum (the pan and coil change the resonance).'],
    ['PFC loops', 'A slow voltage loop holds the bus; a fast current loop shapes the line current. Usually run in the same controller at the PFC switching frequency, with its own over-current protection.'],
    ['Protection', 'Hardware comparators trip the drive on over-current without firmware. Firmware handles bus over and under-voltage, over-temperature, no-load and pan removal (current and frequency signature), and latches faults.'],
    ['State machine', 'Off, unarmed (waiting for the knob to be taken low), armed, vessel detection, heating, no suitable vessel, fault (latched). After any power-up, switch-on, mains loss longer than a set time or fault, the heater cannot start until the knob has been at its low position. Each transition has an entry condition and a timeout, and every state has a defined safe output.']
  ];
  const FW = [
    ['Safe-start interlock', 'Unarmed state after power-up, switch-on, mains loss or fault; knob-low arming with dwell and debounce'],
    ['Vessel detection', 'Probe burst, current and ring-down measurement, classification, continuous presence check while heating, fast shut-off on removal'],
    ['Hardware abstraction', 'Clocks, ADC with DMA, timers, comparators, GPIO, watchdog'],
    ['PWM and dead-time driver', 'Complementary outputs, dead time, frequency update at the period boundary, hardware trip'],
    ['Measurement and scaling', 'ADC scaling, offset calibration, filters, power estimate'],
    ['PFC control', 'Voltage and current loops, line synchronisation, soft start'],
    ['Power and frequency control', 'Setpoint mapping, PI loop, feed-forward table, burst or phase-shift below the frequency floor'],
    ['Soft-switching tracking', 'Phase measurement and the minimum-frequency guard'],
    ['Protection and faults', 'Thresholds, debounce, latching, fault codes, derating'],
    ['State machine', 'States, transitions, timeouts, safe state on reset or watchdog'],
    ['User interface', 'Setpoint input, start and stop, indication'],
    ['Logging and tuning port', 'Serial output of measurements for the bring-up and feedback stage'],
    ['Test harness', 'Host-side simulation of the loops against the workbench model, and hardware-in-the-loop later']
  ];
  const QUESTIONS = {
    ui: [
      'Potentiometer, encoder or buttons for the power setpoint? With a pot the knob can already be high when power returns, so the safe-start rule below (the heater stays off until the knob has been taken low) is needed.',
      'Linear or logarithmic mapping, and what is the lowest power worth offering (see the floor check)?',
      'Which utensils are permitted, and what should the user see when one is refused (a light, a code, a tone)?',
      'After a vessel is lifted and put back, should heating resume on its own within a short time, or only after the knob is cycled?',
      'The setpoint input sits on the mains-referenced side of the controller. How is the user protected: an insulated shaft and knob, or an isolated input?',
      'What does the user see: a light, a bar of lights, or a display with the power in watts?'
    ],
    ctl: [
      'Which controller carries both the PFC and the resonant inverter, or are there two? One needs enough timer channels and a fast enough clock for both.',
      'How is the pan or workpiece detected, and what happens on removal: stop, hold a low power or wait?',
      'Below the frequency floor, which method: burst (pulse-skipping), phase-shift or a lower bus?',
      'How is power measured: from the mains side, the bus, or the coil current only?',
      'Which faults latch until a manual restart, and which restart on their own?'
    ],
    fw: [
      'Which controller family? Candidates to evaluate (not selected): a TI C2000 part, an STM32G4 with its high-resolution timer, or a Microchip dsPIC33.',
      'Does the product need functional-safety software measures (appliance or machine standards)? Confirm which standard applies before writing safety-related code.',
      'Toolchain and repository: compiler, build system, unit tests on the host, version control, code review by a named engineer.',
      'How are the control loops tuned: first in simulation against the workbench model, then on the bench with logged data?'
    ]
  };

  // ---- Switched-reluctance drive: position sensing, commutation and current loop (application notes for the SRM board)
  const SRMC = {
    defaults: { encCounts: 4096, fsample_kHz: 100, adcBits: 12, Irange_A: 20, thetaOn_deg: 4, dwell_deg: 14, startRpm: 60, loopDelay_us: 5, speedBW_Hz: 20 },
    solve: function (c, ps, o) {
      const checks = [], num = AUX.num, C = AUX.check, out = {};
      const step = o.stepAng * 180 / Math.PI;                                  // stroke angle, degrees mechanical
      const dTh = 360 / c.encCounts, cps = step / dTh;
      const tCount = dTh / 360 / (ps.rpm / 60);                                // time per position count
      const fs = c.fsample_kHz * 1e3, Ts = 1 / fs;
      const dIs = o.vOn / (ps.La_mH * 1e-3 * ps.ksatA) * Ts, lsb = 2 * c.Irange_A / Math.pow(2, c.adcBits);
      const sampPerOn = o.tOn * fs;
      const dIdelay = o.vOn / (ps.La_mH * 1e-3 * ps.ksatA) * c.loopDelay_us * 1e-6;
      const tAngleErr = dTh / 360 / (ps.rpm / 60);                              // time equivalent of one count
      const dWind = c.dwell_deg, window = o.Tc * ps.rpm / 60 * 360;            // degrees held by the conduction window
      Object.assign(out, { step: step, dTh: dTh, cps: cps, tCount: tCount, dIs: dIs, lsb: lsb, sampPerOn: sampPerOn, dIdelay: dIdelay, window: window });
      checks.push(C(cps >= 100 ? 'ok' : (cps >= 40 ? 'warn' : 'bad'), 'srmc.pos', 'Position resolution ' + num(dTh, 3) + ' degrees per count gives ' + num(cps, 3) + ' counts across the ' + num(step, 3) + ' degree stroke (' + num(tCount * 1e6, 3) + ' us per count at ' + ps.rpm + ' rpm).', 'Use an encoder or decoder with more counts per revolution, or interpolate from a resolver or hall array with a position estimator.'));
      checks.push(C(sampPerOn >= 5 ? 'ok' : (sampPerOn >= 2 ? 'warn' : 'bad'), 'srmc.samp', 'The on-pulse while chopping lasts ' + num(o.tOn * 1e6, 3) + ' us, which is ' + num(sampPerOn, 2) + ' samples at ' + c.fsample_kHz + ' kHz.', 'Sample the current faster, use an analogue comparator for the hysteresis, or widen the band.'));
      checks.push(C(dIdelay <= ps.dI ? 'ok' : 'warn', 'srmc.over', 'Overshoot from the delay is ' + num(dIdelay, 3) + ' A against a band of ' + ps.dI + ' A.', 'Set the trip above the peak by at least this overshoot, or shorten the delay.'));
      checks.push(C(lsb <= ps.dI / 10 ? 'ok' : 'warn', 'srmc.adc', 'The current converter resolves ' + num(lsb * 1e3, 3) + ' mA per step over +/-' + c.Irange_A + ' A against a band of ' + ps.dI + ' A.', 'Use more bits or a smaller range around the peak current.'));
      checks.push(C(Math.abs(window - (c.dwell_deg + 2 * c.thetaOn_deg)) < 15 ? 'ok' : 'warn', 'srmc.angle', 'The conduction window is ' + num(window, 3) + ' degrees mechanical in the model; the chosen angles give ' + num(c.dwell_deg + 2 * c.thetaOn_deg, 3) + ' (advance ' + c.thetaOn_deg + ' + dwell ' + c.dwell_deg + ' + removal).', 'Set the turn-on advance and the dwell so that they add to the window the power stage was checked for.'));
      return { outputs: out, checks: checks };
    },
    IO: [
      ['Rotor position A, B, Z', 'in', 'digital', 'encoder or hall, 3.3 V', 'to 100 kHz', 'commutation and speed'],
      ['Phase current 1 to {m}', 'in', 'analog', '0 to 3.3 V for +/-20 A (isolated sensor or shunt amp)', '100 kHz', 'current loop and trip'],
      ['Phase current comparator 1 to {m}', 'in', 'digital', 'trip level from a DAC', 'continuous', 'hardware over-current and hysteresis'],
      ['DC link voltage', 'in', 'analog', 'divider, isolated', '10 kHz', 'under and over voltage, torque scaling'],
      ['Gate drive PWM, high and low, each switch', 'out', 'digital', '3.3 V into isolated drivers', 'to 50 kHz', 'phase legs'],
      ['Driver fault and ready', 'in', 'digital', 'open drain', 'event', 'shoot-through and under-voltage lock-out'],
      ['Speed or torque command', 'in', 'analog', '0 to 3.3 V or serial', '1 kHz', 'user or host command'],
      ['Enable and direction', 'in', 'digital', 'switch or host', 'event', 'safe start and reversing'],
      ['Heat-sink temperature', 'in', 'analog', 'NTC', '10 Hz', 'derating'],
      ['Motor temperature', 'in', 'analog', 'NTC or PTC in the winding', '10 Hz', 'derating and trip'],
      ['Status and fault', 'out', 'digital', 'LED, relay or serial', 'event', 'indication']
    ],
    LOOPS: [
      ['Commutation', 'Each phase is turned on at an advance angle before the inductance rises and off at a chosen angle, from the rotor position. The advance and dwell depend on speed and load.'],
      ['Current loop', 'Inside the conduction window the phase current is held at its reference by hysteresis chopping or a fixed-frequency PWM current loop.'],
      ['Speed loop', 'A slow outer loop sets the current reference from the speed error; at fixed torque the reference may be constant.'],
      ['Protection', 'A hardware comparator trips each phase above its limit independent of the processor; the firmware adds link-voltage and temperature limits.'],
      ['Start-up', 'At standstill the position is read from the sensor; the phase with rising inductance in the wanted direction is energised.']
    ],
    FW: [
      ['Position and speed', 'Reads the encoder or hall signals, tracks the angle and the speed.'],
      ['Commutation table', 'Turn-on and turn-off angles against speed and current reference.'],
      ['Current loop', 'Hysteresis or PWM current control for each phase with the trip level set from the reference.'],
      ['Speed loop', 'Outer loop, with limits and an anti-windup.'],
      ['Start-up and direction', 'First-stroke selection and reversing.'],
      ['Protection and faults', 'Over-current, link voltage, temperature, driver fault, position-sensor fault; the latched state and the clearing rule.'],
      ['Enable and safe start', 'Powers up with all gates off; waits for an enable and a zero speed command before running.'],
      ['Command interface', 'The user or host command and its scaling.'],
      ['Calibration', 'Position offset, current offsets, and the sensor gains.'],
      ['Logging', 'Phase current, angle and speed at the trip, for the bring-up record.']
    ],
    QUESTIONS: {
      ui: ['Is the board run from a host (serial) or from a speed command and an enable?', 'Does the machine have to reverse?', 'What torque or speed range is needed beyond the one rated point?'],
      ctl: ['Which position sensor is fitted, and with how many counts per revolution?', 'Is the current loop hysteresis, in analogue hardware or in firmware, or a fixed-frequency PWM?', 'Is regeneration needed, and how is the energy returned to the link absorbed?', 'Is there a current sensor per phase or one in the link?'],
      fw: ['Which controller is on the board, and how many timers and converters does it have?', 'Is an angle table taken from the machine pre-design results or tuned on the bench?']
    }
  };
  AUX.register({ srm: SRMC, vessel: vessel, vesselChecks: vesselChecks, step: step, STATES: STATES, UTENSILS: UTENSILS, id: 'control', title: 'Application nuances: interface and control', status: AUX.STATUS.draft, validity: 'First-harmonic power model, ideal timer quantisation, no loop dynamics', defaults: defaults, solve: solve, map: map, SETPOINTS: SETPOINTS, IO_DEFAULT: IO_DEFAULT, LOOPS: LOOPS, FW: FW, QUESTIONS: QUESTIONS });
})(typeof window !== 'undefined' ? window : globalThis);
