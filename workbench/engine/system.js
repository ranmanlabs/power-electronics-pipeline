/* System level: application templates, configuration of the sub-systems from the requirements, and aggregation of every
   block's checks into pass / check / fail, each with what has to change to reach pass. */
(function (root) {
  'use strict';
  const AUX = root.AUX, M = AUX.modules;
  // All template values are proposals to be confirmed by the owner, not data.
  const TEMPLATES = {
    ind: { name: '2 kW induction heater', owner: 'Vaidahi', src: { type: 'ac', Vmin: 180, Vmax: 277, f: 50 }, outputs: [{ name: 'Power into the workpiece', kind: 'P', P: 2000 }], stage: 'hbres', stageName: 'Half-bridge series-resonant inverter', effTarget: 0.85 },
    srm: { name: 'SRM drive board', owner: 'Sharat', src: { type: 'ac', Vmin: 180, Vmax: 277, f: 50 }, outputs: [{ name: 'Motor, SRM at 3000 rpm (fan load)', kind: 'P', P: 300 }], stage: 'srmleg', stageName: 'SRM phase legs', effTarget: 0.74 },
    psu: { name: '5.5 kW server PSU', owner: 'Aman', src: { type: 'ac', Vmin: 180, Vmax: 277, f: 50 }, outputs: [{ name: 'DC output (confirm voltage)', kind: 'VI', V: 50, I: 110 }], stage: 'llc', stageName: 'Isolated DC-DC (LLC)', effTarget: 0.92 }
  };
  const FIX = {
    'srm.flux': 'Raise the bus voltage, lower the peak current, widen the conduction fraction, or accept a lower top speed.',
    'srm.loss': 'Lower the chopping frequency (wider band), choose lower Rds(on) and lower Vf parts, or use soft chopping.',
    'fb.dcm': 'Lower the duty at minimum input (Dmax) or raise the reflected voltage until D + D2 is below 0.9.',
    'fb.vds': 'Lower the reflected voltage or the clamp factor, or choose a switch with a higher voltage rating.',
    'fb.clamp': 'Raise the clamp factor to 1.5 or more, or reduce the leakage with a better winding layout.',
    'fb.loss': 'Lower the switching frequency, choose a switch with lower Rds(on), or reduce the leakage inductance.',
    'fb.cout': 'Use several low-ESR capacitors in parallel, relax the ripple target, or add an LC post filter.',
    'req.placeholder': 'Enter measured or datasheet rail currents for each application (owners: Sharat, Aman, Vaidahi).',
    'req.incomplete': 'Enter the loads that are still missing for the applications listed.'
  };
  function clone(o) { return JSON.parse(JSON.stringify(o)); }
  function sysDefaults(id) { const t = TEMPLATES[id]; return { app: id, src: clone(t.src), outputs: clone(t.outputs), effTarget: t.effTarget, emc: 'Class B', ambient: 40, holdMs: 20, link: { Vnom: 400, Vmin: 300, Vmax: 450 }, est: { emi: 0.995, pfc: 0.985, stage: 0.96 } }; }
  const totalPout = sys => sys.outputs.reduce((s, o) => s + (o.kind === 'VI' ? (+o.V || 0) * (+o.I || 0) : (+o.P || 0)), 0);
  function effFlyback(S) {
    const p = clone(S.flyback);
    // The auxiliary supply starts the system, so it runs before the PFC does: the link is then the rectified mains, about
    // Vac,min x sqrt(2) less ripple (5 %), below the regulated link minimum. Size the flyback from the lower of the two.
    const Vpre = S.sys.src && S.sys.src.type === 'ac' ? Math.round(S.sys.src.Vmin * Math.SQRT2 * 0.95 * 10) / 10 : S.sys.link.Vmin;
    p.Vin_prePFC = Vpre;
    p.Vin_min = Math.min(S.sys.link.Vmin, Vpre); p.Vin_nom = S.sys.link.Vnom; p.Vin_max = S.sys.link.Vmax;
    if (S.useReq) p.Pout = M.requirements.solve(Object.assign({}, S.req, { apps: [S.sys.app] })).outputs.Ptarget;
    return p;
  }
  function pfcInputs(S, Plink) {
    const p = Object.assign({}, M.pfc.defaults, clone(S.pfc || {}));
    p.Pout = Plink; p.eta = S.sys.est.pfc; p.Vac_min = S.sys.src.Vmin; p.Vac_max = S.sys.src.Vmax; p.fline = S.sys.src.f || 50; p.Vbulk = S.sys.link.Vnom; p.holdMs = S.sys.holdMs;
    return p;
  }
  const lvlStatus = l => l === 'ok' ? 'pass' : l === 'warn' ? 'check' : 'fail';
  // Checks that only a built prototype can close (a measurement, or a model correction fitted to one). They are shown and carried into
  // the bring-up plan, but they do not hold the design back from the next stage. A deferred check that is a failure still blocks.
  const DEFER = { 'srm.model': 'Inductance profile, saturation and mutual coupling: replace with measured or FE flux-linkage tables and compare the phase current on the first prototype.', 'emi.cm': 'Common-mode noise and filter parasitics: pre-compliance scan on the first prototype.', 'hb.model': 'Coil, workpiece and device values of the resonant stage: measure L and R of the coil with the workpiece in place, and compare a measured switching waveform on the bench.' };
  const isDeferred = c => !!DEFER[c.id] && c.level === 'warn';
  function finish(b) { b.status = lvlStatus(AUX.worst(b.checks.filter(c => !isDeferred(c)))); b.checks.forEach(c => { if (!c.fix && FIX[c.id]) c.fix = FIX[c.id]; }); return b; }

  function auxBlock(S) {
    const p = effFlyback(S), fb = M.flyback.solve(p), checks = [];
    const rq = M.requirements.solve(Object.assign({}, S.req, { apps: [S.sys.app] }));
    rq.checks.forEach(c => checks.push(c));
    fb.checks.forEach(c => checks.push(c));
    // transformer cross-check
    if (!S.om) checks.push(AUX.check('warn', 'om.none', 'The transformer has not been cross-checked with OpenMagnetics.', 'Export the job on the hand-off tab, run om_runner.py, and load the result file.'));
    else {
      let c = null; try { c = M.handoff.compare({ flyback: p }, S.om); } catch (e) { checks.push(AUX.check('warn', 'om.old', e.message, 'Run the job again with the current om_runner.py.')); }
      if (c) {
        if (c.stale) checks.push(AUX.check('warn', 'om.stale', 'The OpenMagnetics result was made for different inputs than the current study.', 'Export a new job and run it again.'));
        const w = AUX.worst(c.rows.map(r => ({ level: r.level })));
        checks.push(AUX.check(w, 'om.cmp', w === 'ok' ? 'Currents agree with OpenMagnetics within tolerance.' : 'Currents differ from OpenMagnetics by more than the tolerance.', w === 'ok' ? null : 'Find which input differs (frequency, turns ratio, efficiency) and reconcile the two models.'));
        if (!(S.om.flyback.candidates || []).length) checks.push(AUX.check('warn', 'om.cores', 'No core and winding candidates yet.', 'Run the runner without --no-advise to get candidate cores.'));
      }
    }
    // tolerance run
    const mc = Object.assign({}, S.mc); mc.N = Math.max(100, Math.min(20000, mc.N || 5000));
    const r = M.montecarlo.run(p, mc);
    checks.push(AUX.check(r.cornerSum > 1 ? 'bad' : (r.cornerSum > 0.9 ? 'warn' : 'ok'), 'mc.corner', 'Stacked-tolerance worst corner D + D2 = ' + AUX.num(r.cornerSum, 3) + (r.pCCM > 0 ? '; ' + AUX.num(r.pCCM * 100, 3) + '% of random samples leave DCM' : '') + '.', 'Lower Dmax or raise the reflected voltage so the worst corner stays below 0.9, or tighten the inductance tolerance.'));
    // derating
    const d = M.derating.evaluate(M.derating.autoRows(fb, p, S.der).map(x => Object.assign(x, { rating: S.der.ratings[x.ratingKey] })));
    const bad = d.filter(x => x.level === 'bad'), miss = d.filter(x => x.ratio == null);
    if (bad.length) checks.push(AUX.check('bad', 'der.bad', 'Over the derating limit: ' + bad.map(x => x.ref + ' ' + x.desc).join('; ') + '.', 'Choose parts with a higher rating or lower the stress.'));
    const near = d.filter(x => x.level === 'warn' && x.ratio != null);
    if (near.length) checks.push(AUX.check('warn', 'der.near', 'Within 5 points of the limit: ' + near.map(x => x.ref + ' ' + x.desc).join('; ') + '.', 'Leave more margin or pick a higher-rated part.'));
    if (miss.length) checks.push(AUX.check('warn', 'der.miss', 'Ratings not entered for ' + miss.map(x => x.ref + ' ' + x.desc).join('; ') + '.', 'Enter the rating from the datasheet on the Derating tab.'));
    if (!bad.length && !near.length && !miss.length) checks.push(AUX.check('ok', 'der.ok', 'All derating rows are within their limits.'));
    return finish({ id: 'aux', title: 'Auxiliary supply', model: M.flyback, built: true, status: null, checks: checks, Pin: fb.outputs.Pin, eta: p.eta, fb: fb, p: p, summary: 'Flyback from the ' + S.sys.link.Vnom + ' V link: Lp ' + AUX.si(fb.outputs.Lp, 'H') + ', peak ' + AUX.num(fb.outputs.ops[0].Ipk, 3) + ' A, ' + AUX.num(p.Pout, 3) + ' W' });
  }

  // Reasonableness limits for entered values. Outside them a value is more likely a slipped unit or digit than a design choice, so it is
  // listed apart and held at "check" until confirmed. The limits are wide engineering sanity bounds, not design rules.
  const PLAUS = [
    ['sys.src.Vmin', 'Mains minimum', 'V rms', 85, 300], ['sys.src.Vmax', 'Mains maximum', 'V rms', 100, 320], ['sys.src.f', 'Line frequency', 'Hz', 45, 65],
    ['sys.effTarget', 'Overall efficiency target', '', 0.5, 0.995], ['sys.holdMs', 'Hold-up time', 'ms', 5, 100], ['sys.ambient', 'Ambient', '°C', -20, 85],
    ['sys.link.Vnom', 'DC link nominal', 'V', 300, 450], ['sys.link.Vmin', 'DC link minimum', 'V', 200, 440], ['sys.link.Vmax', 'DC link maximum', 'V', 350, 520],
    ['srm.m', 'Number of phases', '', 2, 6], ['srm.Nr', 'Rotor poles', '', 2, 16], ['srm.rpm', 'Rated speed', 'rpm', 100, 30000], ['srm.Pfe_W', 'Iron, friction and windage loss', 'W', 0, 150], ['srm.Lu_mH', 'Unaligned inductance', 'mH', 0.1, 100], ['srm.La_mH', 'Aligned inductance', 'mH', 0.5, 400], ['srm.ksatA', 'Saturated aligned inductance fraction', '', 0.2, 1], ['srm.ku', 'Energy utilisation', '', 0.3, 1], ['srm.Rph', 'Phase resistance', 'Ω', 0.01, 20], ['srm.q', 'Conduction fraction of a stroke', '', 0.1, 0.9], ['srm.dI', 'Hysteresis band', 'A', 0.05, 5], ['srm.Clink_uF', 'Link capacitance at the legs', 'µF', 10, 5000], ['srm.Rds', 'Switch Rds(on), hot', 'Ω', 0.002, 1], ['srm.Vf', 'Diode drop', 'V', 0.5, 4], ['srm.td_ns', 'Dead time', 'ns', 20, 2000],
    ['sys.est.emi', 'Input filter efficiency', '', 0.9, 1], ['sys.est.pfc', 'PFC efficiency', '', 0.9, 0.999], ['sys.est.stage', 'Power stage efficiency', '', 0.7, 0.995],
    ['pfc.Cbulk_mF', 'PFC bulk capacitance', 'mF', 0.2, 20], ['pfc.fsw', 'PFC switching frequency', 'kHz', 15, 250], ['pfc.rippleRatio', 'PFC per-phase ripple', '%', 10, 80], ['pfc.tolC', 'Capacitor tolerance', '%', 0, 50],
    ['pfc.phases', 'PFC interleaved phases', '', 1, 4], ['pfc.VdsRating', 'PFC switch voltage rating', 'V', 500, 1700], ['pfc.derate', 'PFC derating limit', '%', 50, 100],
    ['hbres.L_uH', 'Coil inductance', 'µH', 5, 2000], ['hbres.Rwork', 'Workpiece resistance', 'Ω', 0.1, 50], ['hbres.Rcoil', 'Coil winding resistance', 'Ω', 0.005, 5], ['hbres.C_uF', 'Resonant capacitor', 'µF', 0.05, 20],
    ['hbres.fmax', 'Highest frequency allowed', 'kHz', 15, 200], ['hbres.fLoRatio', 'Lowest frequency over resonance', '', 1, 1.5], ['hbres.td_ns', 'Dead time', 'ns', 50, 2000], ['hbres.Qoss_nC', 'Switch output charge', 'nC', 5, 2000],
    ['hbres.tf_ns', 'Switch fall time', 'ns', 5, 300], ['hbres.Rds', 'Switch Rds(on), hot', 'Ω', 0.005, 0.6], ['hbres.ESRc_mohm', 'Resonant capacitor ESR', 'mΩ', 0.5, 200], ['hbres.VdsRating', 'Switch voltage rating', 'V', 500, 1700],
    ['hbres.IdRating', 'Switch current rating', 'A', 5, 400], ['hbres.VcRating', 'Capacitor voltage rating', 'V', 300, 5000], ['hbres.IcRating', 'Capacitor rms current rating', 'A', 5, 400], ['hbres.Vcoil_limit', 'Coil insulation limit', 'V', 300, 10000],
    ['hbres.derate', 'Derating limit', '%', 50, 100], ['hbres.tolC', 'Resonant capacitor tolerance', '%', 0, 20],
    ['flyback.fsw', 'Flyback switching frequency', 'kHz', 20, 300], ['flyback.Dmax', 'Flyback duty at minimum input', '', 0.05, 0.5], ['flyback.Vr', 'Reflected voltage', 'V', 20, 300], ['flyback.clampFactor', 'Clamp factor', '', 1.1, 3],
    ['flyback.llkPct', 'Leakage inductance', '% of Lp', 0.2, 10], ['flyback.Rds_hot', 'Flyback switch Rds(on), hot', 'Ω', 0.01, 3], ['flyback.ESR_mohm', 'Output capacitor ESR', 'mΩ', 1, 500], ['flyback.ripple_mV', 'Output ripple allowed', 'mV', 10, 1000],
    ['flyback.eta', 'Flyback efficiency target', '', 0.5, 0.95], ['flyback.Vo', 'Main rail voltage', 'V', 5, 30],
    ['emi.stages', 'Filter stages', '', 1, 4], ['emi.Ldm_uH', 'Filter inductance per stage', 'µH', 5, 2000], ['emi.Cx_uF', 'X capacitance per stage', 'µF', 0.1, 5], ['emi.Cy_nF', 'Y capacitance, total', 'nF', 0.5, 100],
    ['emi.Rdis_kohm', 'X discharge resistor', 'kΩ', 10, 3000], ['emi.ntcR', 'Limiter resistance, cold', 'Ω', 1, 100], ['emi.ntcJ', 'Limiter energy rating', 'J', 5, 2000], ['emi.movA', 'Varistor surge-current rating', 'A', 100, 20000],
    ['emi.movVac', 'Varistor continuous rating', 'V ac', 200, 700], ['emi.movClamp', 'Varistor clamp voltage', 'V', 400, 1500], ['emi.breaker_A', 'Supply rating', 'A', 6, 63], ['emi.dcr_mohm', 'Filter choke resistance', 'mΩ', 1, 500]
  ];
  const getp = (o, p) => p.split('.').reduce((a, k) => (a == null ? a : a[k]), o);
  function implausible(S) {
    const out = [], app = S.sys.app;
    PLAUS.forEach(r => {
      if (r[0].indexOf('hbres.') === 0 && app !== 'ind') return;
      if (r[0].indexOf('srm.') === 0 && app !== 'srm') return;
      const v = getp(S, r[0]); if (v == null || v === '' || !isFinite(v)) return;
      if (+v < r[3] || +v > r[4]) out.push({ path: r[0], label: r[1], unit: r[2], value: +v, lo: r[3], hi: r[4] });
    });
    const R = S.req && S.req.loads && S.req.loads[app];
    const HN = M.requirements.HINTS[app] || {}, RN = {}; M.requirements.RAILS.forEach(r => { RN[r.id] = r.name; });
    if (R) Object.keys(R).forEach(k => { const v = R[k]; if (v == null || v === '' || !isFinite(v)) return; const h = HN[k], lo = h ? h.lo / 4 : 0, hi = h ? Math.max(h.hi * 4, 100) : 5000; if (+v < 0 || +v > hi || +v < lo) out.push({ path: 'req.loads.' + app + '.' + k, label: (RN[k] || k) + ' load', unit: 'mA', value: +v, lo: AUX.num(lo, 3), hi: AUX.num(hi, 3) }); });
    const pair = (a, b, msg) => { const x = getp(S, a), y = getp(S, b); if (x != null && y != null && isFinite(x) && isFinite(y) && +x >= +y) out.push({ path: a, label: msg, unit: '', value: +x, lo: null, hi: null, rel: true }); };
    pair('sys.src.Vmin', 'sys.src.Vmax', 'Mains minimum is not below the maximum');
    if (app === 'srm' && S.srm && +S.srm.La_mH <= +S.srm.Lu_mH) out.push({ path: 'srm.La_mH', label: 'Aligned inductance is not above the unaligned inductance', unit: 'mH', value: +S.srm.La_mH, lo: null, hi: null, rel: true });
    pair('sys.link.Vmin', 'sys.link.Vnom', 'DC link minimum is not below the nominal');
    pair('sys.link.Vnom', 'sys.link.Vmax', 'DC link nominal is not below the maximum');
    if (app === 'ind' && S.hbres && S.hbres.Rcoil > S.hbres.Rwork) out.push({ path: 'hbres.Rcoil', label: 'Coil winding resistance exceeds the resistance reflected by the workpiece', unit: 'Ω', value: +S.hbres.Rcoil, lo: null, hi: null, rel: true });
    return out.filter((v, i) => out.findIndex(u => u.path === v.path) === i);
  }
  function evaluate(S) {
    const sys = S.sys, tpl = TEMPLATES[sys.app], blocks = [], todo = [];
    const Pout = totalPout(sys), isAC = sys.src.type === 'ac', hasStage = !!tpl.stage;
    const aux = auxBlock(S);
    let stage = null, pfc = null, emi = null;
    const Paux = aux.Pin;
    if (hasStage && tpl.stage === 'hbres') {
      const hp = Object.assign({}, M.hbres.defaults, clone(S.hbres || {}), { Pwork: Pout, Vdc_nom: sys.link.Vnom }), hr = M.hbres.solve(hp);
      const eta = isFinite(hr.outputs.Pin) ? Pout / hr.outputs.Pin : sys.est.stage;
      stage = finish({ id: 'stage', title: tpl.stageName, model: M.hbres, built: true, checks: hr.checks.concat(M.coilfem ? M.coilfem.checks(S.coilFem || null, hp, hr.outputs) : []), Pin: isFinite(hr.outputs.Pin) ? hr.outputs.Pin : Pout / sys.est.stage, eta: eta, res: hr, p: hp, summary: 'Tuned ' + AUX.si(hr.outputs.f0, 'Hz') + ', Q ' + AUX.num(hr.outputs.Q, 3) + (hr.outputs.ops[1].f ? ', runs at ' + AUX.si(hr.outputs.ops[1].f, 'Hz') : '') + '; efficiency to the workpiece ' + AUX.num(eta * 100, 3) + '%' });
    } else if (hasStage && tpl.stage === 'srmleg') {
      const sp = Object.assign({}, M.srmleg.defaults, clone(S.srm || {}), { Pshaft: Pout, Vdc: sys.link.Vnom }), sr = M.srmleg.solve(sp);
      stage = finish({ id: 'stage', title: tpl.stageName + ' (' + sp.m + ' phases)', model: M.srmleg, built: true, checks: sr.checks.slice(), Pin: sr.outputs.Pin, eta: sr.outputs.eta, res: sr, p: sp, summary: (sp.wb && sp.wb.Ns ? sp.wb.Ns + '/' + sp.wb.Nr + ' machine, ' : sp.Nr + ' rotor poles, ') + (sp.topology === 'sync6' ? 'six half-bridges, ' : sp.topology === 'hbridge' ? 'H-bridge per phase, ' : 'asymmetric half-bridge per phase, ') + AUX.num(sr.outputs.T, 3) + ' N m at ' + sp.rpm + ' rpm, ' + AUX.num(sr.outputs.Ipk, 3) + ' A peak per phase, ' + AUX.num(sr.outputs.fph, 4) + ' strokes per second; converter loss ' + AUX.num(sr.outputs.Ploss, 3) + ' W' });
    } else if (hasStage) stage = finish({ id: 'stage', title: tpl.stageName, built: false, checks: [AUX.check('warn', 'nb.stage', 'No model yet for ' + tpl.stageName + '. Its efficiency (' + AUX.num(sys.est.stage * 100, 3) + '%) is a placeholder.', 'Build this module, or enter the design by hand and mark it unverified.')], Pin: Pout / sys.est.stage, eta: sys.est.stage, summary: 'Model not built; placeholder efficiency' });
    const Plink = (stage ? stage.Pin : 0) + Paux;
    if (isAC) {
      const pin = pfcInputs(S, Plink), r = M.pfc.solve(pin);
      pfc = finish({ id: 'pfc', title: 'Totem-pole PFC', model: M.pfc, built: true, checks: r.checks.slice(), Pin: r.outputs.Pin, eta: sys.est.pfc, res: r, p: pin, summary: 'L ' + AUX.si(r.outputs.L, 'H') + ' per phase x ' + pin.phases + ', bulk ' + AUX.num(pin.Cbulk_mF, 3) + ' mF, ' + AUX.num(Plink, 4) + ' W to the link' });
    }
    if (sys.app !== 'aux') {
      const Pfront = pfc ? pfc.Pin : Plink;
      if (isAC && pfc) {
        const o = pfc.res.outputs, pp = pfc.p, ep = Object.assign({}, M.emi.defaults, clone(S.emi || {}), { Vac_min: sys.src.Vmin, Vac_max: sys.src.Vmax, fline: sys.src.f || 50, Iline: o.Iin_rms, fsw: pp.fsw, dI_pp: o.dI * pp.phases, Cbulk: pp.Cbulk_mF * 1e-3, emcClass: sys.emc });
        const er = M.emi.solve(ep), Pin = Pfront + er.outputs.Ploss;
        emi = finish({ id: 'emi', title: 'EMI filter, surge and inrush', model: M.emi, built: true, checks: er.checks.slice(), Pin: Pin, eta: Pfront / Pin, res: er, p: ep, summary: ep.stages + ' x (' + AUX.si(ep.Ldm_uH * 1e-6, 'H') + ', ' + AUX.si(ep.Cx_uF * 1e-6, 'F') + '), corner ' + AUX.si(er.outputs.fc, 'Hz') + '; ' + (er.outputs.worst >= 0 ? 'differential-mode margin ' + AUX.num(er.outputs.worst, 3) + ' dB' : 'short by ' + AUX.num(-er.outputs.worst, 3) + ' dB') });
      } else emi = finish({ id: 'emi', title: 'DC input filter and protection', built: false, checks: [AUX.check('warn', 'nb.emi', 'No model yet for the input filter. Its efficiency (' + AUX.num(sys.est.emi * 100, 3) + '%) is a placeholder.', 'Build the filter module, or size it by hand.')], Pin: Pfront / sys.est.emi, eta: sys.est.emi, summary: 'Model not built; placeholder efficiency' });
    }
    if (emi) blocks.push(emi); if (pfc) blocks.push(pfc); if (stage) blocks.push(stage); blocks.push(aux);
    // overall efficiency
    const sysChecks = [];
    let ctl = null;
    if (hasStage && tpl.stage === 'hbres' && stage && stage.res && isFinite(stage.res.outputs.f0)) {
      ctl = M.control.solve(Object.assign({}, M.control.defaults, clone(S.ctl || {})), stage.p, stage.res.outputs);
      const cp = Object.assign({}, M.control.defaults, clone(S.ctl || {})), ut = (S.ctl && S.ctl.utensils) || M.control.UTENSILS;
      ctl.vessel = M.control.vessel(cp, stage.p, stage.res.outputs, ut); ctl.checks = ctl.checks.concat(M.control.vesselChecks(cp, ctl.vessel));
      ctl.checks.forEach(c => { c.title = 'Interface and control'; sysChecks.push(c); });
    }
    let srmc = null;
    if (hasStage && tpl.stage === 'srmleg' && stage && stage.res) {
      srmc = M.control.srm.solve(Object.assign({}, M.control.srm.defaults, clone(S.srmc || {})), stage.p, stage.res.outputs);
      srmc.checks.forEach(c => { c.title = 'Interface and control'; sysChecks.push(c); });
    }
    if (Pout > 0 && emi) {
      const Pin = emi.Pin, eta = Pout / Pin, allBuilt = blocks.every(b => b.built);
      const level = eta < sys.effTarget ? 'bad' : (allBuilt ? 'ok' : 'warn');
      sysChecks.push(AUX.check(level, 'sys.eff', 'Overall efficiency ' + AUX.num(eta * 100, 4) + '% against a target of ' + AUX.num(sys.effTarget * 100, 4) + '%' + (allBuilt ? '.' : ', using placeholder efficiencies for blocks without a model.'), eta < sys.effTarget ? 'Raise the efficiency of the block with the largest loss (see the loss split below) or relax the target.' : 'Build the blocks that still use placeholder efficiencies, then re-check.'));
    }
    if (sys.app !== 'aux' && Pout <= 0) sysChecks.push(AUX.check('bad', 'sys.pout', 'No output power is defined.', 'Add at least one output with a voltage and current, or a power.'));
    const tests = M.reference.runTests(), failed = tests.filter(t => !t.pass);
    sysChecks.push(AUX.check(failed.length ? 'bad' : 'ok', 'sys.ref', failed.length ? failed.length + ' of ' + tests.length + ' reference checks fail.' : 'All ' + tests.length + ' reference checks pass.', failed.length ? 'Fix the model before trusting any result (Reference checks tab).' : null));
    const implaus = implausible(S);
    implaus.forEach(v => sysChecks.push(Object.assign(AUX.check('warn', 'val.' + v.path, v.rel ? v.label + ' (' + AUX.num(v.value, 4) + (v.unit ? ' ' + v.unit : '') + ').' : v.label + ' is ' + AUX.num(v.value, 4) + (v.unit ? ' ' + v.unit : '') + ', outside the usual ' + v.lo + ' to ' + v.hi + '.', 'Check the unit and the number of digits. If the value is right, say so by keeping it and noting why; otherwise correct it.'), { path: v.path, label: v.label, unit: v.unit, implaus: true })));
    // Enclosure and heatsink: every power device on one heatsink. Losses per device from the models where they exist.
    let mech = null;
    if (M.mech && sys.app !== 'aux') {
      const mp = Object.assign({}, M.mech.defaults, clone(S.mech || {})), dev = [];
      if (pfc) { const Pp = pfc.Pin * (1 - pfc.eta) * mp.pfcDevShare / 100, ph = pfc.p.phases || 1; dev.push({ name: 'PFC fast-leg switch', loss: Pp * 0.8 / (2 * ph), n: 2 * ph }, { name: 'PFC line-rectifying switch', loss: Pp * 0.2 / 2, n: 2 }); }
      if (stage && stage.res && stage.p && tpl.stage === 'hbres') { const op = stage.res.outputs.ops.reduce((a, o) => o.op && (!a || o.op.Pcond + o.op.Poff > a.Pcond + a.Poff) ? o.op : a, null); if (op) dev.push({ name: 'half-bridge switch', loss: (op.Pcond + op.Poff) / 2, n: 2 }); }
      else if (stage && stage.res && tpl.stage === 'srmleg') { const o = stage.res.outputs, n = (o.nsw || 2 * stage.p.m) + (o.ndiode || 0); dev.push({ name: 'phase-leg device', loss: o.Ploss / n, n: n }); }
      else if (stage) dev.push({ name: 'stage switch (placeholder efficiency)', loss: stage.Pin * (1 - stage.eta) / 4, n: 4 });
      const lossIn = blocks.reduce((s, b) => s + b.Pin * (1 - b.eta), 0) + aux.Pin * aux.eta; // aux loads (control, drivers, fan) also heat the enclosure
      mech = M.mech.solve(mp, dev, lossIn, sys.ambient != null ? sys.ambient : 40); mech.p = mp; mech.outline = M.mech.outline(mp, mech.outputs);
      mech.checks.forEach(c => { c.title = 'Enclosure and heatsink'; sysChecks.push(c); });
    }
    const nb = blocks.filter(b => !b.built).length;
    if (nb) sysChecks.push(AUX.check('warn', 'sys.built', nb + ' of ' + blocks.length + ' blocks have no model yet.', 'Build the missing modules in the order shown on the diagram.'));
    const sysBlock = finish({ id: 'system', title: 'System', checks: sysChecks });
    const deferred = [];
    blocks.concat([sysBlock]).forEach(b => b.checks.forEach(c => { if (isDeferred(c)) deferred.push({ block: b.id, blockTitle: b.title, id: c.id, level: c.level, msg: c.msg, plan: DEFER[c.id] }); }));
    blocks.forEach(b => b.checks.forEach(c => { if (c.level !== 'ok' && !isDeferred(c)) todo.push({ block: b.id, blockTitle: b.title, id: c.id, level: c.level, msg: c.msg, fix: c.fix }); }));
    sysChecks.forEach(c => { if (c.level !== 'ok' && !isDeferred(c)) todo.push({ block: 'system', blockTitle: c.implaus ? 'Entered value' : (c.title || 'System'), implaus: !!c.implaus, path: c.path, label: c.label, unit: c.unit, id: c.id, level: c.level, msg: c.msg, fix: c.fix }); });
    todo.sort((a, b) => (a.level === 'bad' ? 0 : 1) - (b.level === 'bad' ? 0 : 1));
    const all = blocks.concat([sysBlock]);
    const nPass = all.filter(b => b.status === 'pass').length;
    const loss = blocks.filter(b => b.id !== 'aux').map(b => ({ id: b.id, title: b.title, loss: b.Pin * (1 - b.eta) })).concat([{ id: 'aux', title: 'Auxiliary supply', loss: aux.Pin * (1 - aux.eta) }, { id: 'auxload', title: 'Auxiliary loads (control, gate drive, fans): consumed, not delivered to the output', loss: aux.Pin * aux.eta, eq: 'P = Paux,out (the rail loads with margin)' }]);
    const gate = { ready: all.every(b => b.status === 'pass'), pass: nPass, of: all.length };
    return { blocks: blocks, sysBlock: sysBlock, todo: todo, ctl: ctl, mech: mech, srmc: srmc, implaus: implaus, deferred: deferred, gate: gate, Pout: Pout, Plink: Plink, tpl: tpl, loss: loss, isAC: isAC };
  }
  AUX.register({ id: 'system', title: 'System configuration', status: AUX.STATUS.draft, validity: 'Rule-based chain: source, filter, PFC, power stage, auxiliary supply', TEMPLATES: TEMPLATES, sysDefaults: sysDefaults, totalPout: totalPout, effFlyback: effFlyback, pfcInputs: pfcInputs, evaluate: evaluate, implausible: implausible });
})(typeof window !== 'undefined' ? window : globalThis);
