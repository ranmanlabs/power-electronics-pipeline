/* Runs a workbench study outside the browser: loads the engine files, evaluates the study, prints the key results
   and the reference checks. Usage: node tests/harness.js [study.json] [--json] */
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm');
const ENG = path.join(__dirname, '..', 'engine');
['core', 'requirements', 'flyback', 'montecarlo', 'derating', 'reference', 'runner_src', 'handoff', 'pfc', 'hbres', 'srmleg', 'srmimport', 'srmbundle', 'emi', 'control', 'coilfem', 'partsreq', 'mech', 'system', 'calcs']
  .forEach(f => vm.runInThisContext(fs.readFileSync(path.join(ENG, f + '.js'), 'utf8'), { filename: f + '.js' }));
const AUX = globalThis.AUX, M = AUX.modules, clone = AUX.clone;
function fresh() { // mirrors fresh() in app.js
  return {
    sys: M.system.sysDefaults('ind'), hbres: clone(M.hbres.defaults), srm: clone(M.srmleg.defaults), srmc: clone(M.control.srm.defaults), emi: clone(M.emi.defaults),
    ctl: Object.assign(clone(M.control.defaults), { utensils: clone(M.control.UTENSILS) }),
    pfc: { fsw: 65, phases: 2, rippleRatio: 30, Cbulk_mF: 3.4, tolC: 20, ripple_V: 20, Vhold_min: 300, VdsRating: 650, derate: 80, overshoot: 5 },
    req: clone(M.requirements.defaults), useReq: true, flyback: clone(M.flyback.defaults), mc: clone(M.montecarlo.defaults),
    der: Object.assign(clone(M.derating.defaults), { ratings: { q1vds: 1200, c3v: 100 } }), om: null, mech: clone(M.mech.defaults)
  };
}
function load(file) {
  const s = JSON.parse(fs.readFileSync(file, 'utf8')), S = fresh();
  ['hbres', 'emi', 'pfc', 'flyback', 'ctl', 'mech'].forEach(k => Object.assign(S[k], s[k] || {}));
  if (s.sys) S.sys = Object.assign(S.sys, s.sys);
  if (s.der && s.der.ratings) Object.assign(S.der.ratings, s.der.ratings);
  if (s.req) { Object.assign(S.req, s.req, { loads: Object.assign({}, S.req.loads, s.req.loads || {}) }); }
  return S;
}
const file = process.argv[2] && !process.argv[2].startsWith('--') ? process.argv[2] : path.join(__dirname, 'studies', 'induction-heater-2026-12-18.json');
const S = load(file);
// --fem <result.json> loads a coil FEM result; --apply also uses its coil values and utensil table, as the buttons on the inverter tab do
const fi = process.argv.indexOf('--fem');
if (fi > 0) {
  S.coilFem = M.coilfem.parse(fs.readFileSync(process.argv[fi + 1], 'utf8'));
  if (process.argv.includes('--apply')) { Object.assign(S.hbres, M.coilfem.coilValues(S.coilFem)); S.ctl.utensils = M.coilfem.utensilTable(S.coilFem); }
}
// --om <result.json> loads an OpenMagnetics result (runner/om_runner.py), as the hand-off tab does
const oi = process.argv.indexOf('--om');
if (oi > 0) S.om = M.handoff.parseResult(fs.readFileSync(process.argv[oi + 1], 'utf8'));
const E = M.system.evaluate(S);
const n = (x, d) => AUX.num(x, d || 4);
const lvl = { ok: 'pass ', warn: 'check', bad: 'FAIL ' };
const out = [];
out.push('Study: ' + path.basename(file));
out.push('Output ' + n(E.Pout) + ' W, link ' + n(E.Plink) + ' W, mains ' + n(E.blocks[0].Pin) + ' W, efficiency ' + n(E.Pout / E.blocks[0].Pin * 100) + '%');
out.push('Sections passing ' + E.gate.pass + ' of ' + E.gate.of);
const tot = E.loss.reduce((a, l) => a + l.loss, 0);
out.push('Losses (sum ' + n(tot) + ' W; mains minus output ' + n(E.blocks[0].Pin - E.Pout) + ' W):');
E.loss.forEach(l => out.push('  ' + l.title + ': ' + n(l.loss, 3) + ' W'));
E.blocks.concat([E.sysBlock]).forEach(b => { out.push('[' + b.status + '] ' + b.title); b.checks.forEach(c => out.push('   ' + lvl[c.level] + ' ' + c.id + ': ' + c.msg)); });
const ts = M.reference.runTests(S.sys.app);
out.push('Reference checks for this application: ' + ts.filter(t => t.pass).length + ' of ' + ts.length + ' pass');
ts.forEach(t => out.push('   ' + (t.pass ? 'pass' : 'FAIL') + ' ' + t.id + ': got ' + n(t.got, 5) + ', want ' + n(t.want, 5)));
const all = M.reference.runTests(); out.push('All reference checks: ' + all.filter(t => t.pass).length + ' of ' + all.length + ' pass');
if (process.argv.includes('--vessel') && E.ctl && E.ctl.vessel) {
  out.push('Vessel table (probe at ' + S.ctl.fProbe_kHz + ' kHz and ' + S.ctl.Vprobe_V + ' V; heating at the full-power frequency ' + n(E.ctl.vessel.fw / 1e3) + ' kHz):');
  E.ctl.vessel.rows.forEach(r => out.push('  ' + r.name.padEnd(42) + (r.accept ? 'allowed ' : 'refused ') + 'L ' + n(r.L, 4).padStart(6) + ' uH  R ' + n(r.Rtot, 3).padStart(6) + ' ohm  probe ' + n(r.Ipk_probe, 3).padStart(6) + ' A  heating ' + n(r.Ipk_work, 3).padStart(6) + ' A, ' + n(r.P_heat, 4).padStart(5) + ' W'));
}
if (process.argv.includes('--dump')) { const sc = v => typeof v === 'number' ? +v.toPrecision(5) : (Array.isArray(v) || (v && typeof v === 'object') ? '[' + (Array.isArray(v) ? v.length : Object.keys(v).length) + ']' : v); E.blocks.forEach(b => { console.log('== ' + b.id + ' ' + b.title); const o = b.res && b.res.outputs || {}; console.log(' out: ' + Object.keys(o).map(k => k + '=' + sc(o[k])).join(' ')); console.log(' p: ' + Object.keys(b.p || {}).map(k => k + '=' + sc(b.p[k])).join(' ')); }); }
// --mech <file> writes the board outline, edges and heatsink keep-out for the power board's layout script
const mi = process.argv.indexOf('--mech');
if (mi > 0 && E.mech) { fs.writeFileSync(process.argv[mi + 1], JSON.stringify(Object.assign({ study: path.basename(file) }, E.mech.outline, { results: { Pdev_W: E.mech.outputs.Pdev, Rsa_est_KW: E.mech.outputs.RsaEst, Ploss_inside_W: E.mech.outputs.Ptot } }), null, 1)); out.push('Mechanical outline written to ' + process.argv[mi + 1]); }
// --aux <file> writes the auxiliary flyback's inputs and results, for the schematic generator in hardware/kicad
const ai = process.argv.indexOf('--aux');
if (ai > 0) { const b = E.blocks.find(x => x.id === 'aux'); fs.writeFileSync(process.argv[ai + 1], JSON.stringify({ kind: 'workbench-aux-flyback', study: path.basename(file), p: b.p, outputs: b.fb.outputs }, null, 1)); out.push('Auxiliary flyback written to ' + process.argv[ai + 1]); }
// --power <file> writes the mains-side blocks (EMI filter, PFC, inverter), each block's inputs and results, plus the mechanical
// outline and the parts requirements, for the power board's generator in hardware/kicad/power-stage
const wi = process.argv.indexOf('--power');
if (wi > 0) {
  const blk = id => { const b = E.blocks.find(x => x.id === id); return { p: b.p, outputs: b.res.outputs }; };
  fs.writeFileSync(process.argv[wi + 1], JSON.stringify({ kind: 'workbench-power-stage', study: path.basename(file), app: S.sys.app, src: S.sys.src, link: S.sys.link,
    emi: blk('emi'), pfc: blk('pfc'), stage: blk('stage'), mech: E.mech ? E.mech.outline : null,
    parts: M.partsreq.build(E, S, { date: new Date().toISOString().slice(0, 10) }).parts }, null, 1));
  out.push('Power stage written to ' + process.argv[wi + 1]);
}
// --parts <file> writes the parts requirements for parts/select.py
const pi = process.argv.indexOf('--parts');
if (pi > 0) { fs.writeFileSync(process.argv[pi + 1], JSON.stringify(M.partsreq.build(E, S, { date: new Date().toISOString().slice(0, 10) }), null, 1)); out.push('Parts requirements written to ' + process.argv[pi + 1]); }
// --om-job <file> writes the OpenMagnetics job (auxiliary transformer and one PFC inductor), as the hand-off tab does
const oj = process.argv.indexOf('--om-job');
if (oj > 0) {
  const p = M.system.effFlyback(S), pb = E.blocks.find(b => b.id === 'pfc');
  fs.writeFileSync(process.argv[oj + 1], JSON.stringify(M.handoff.buildJob({ name: path.basename(file, '.json'), flyback: p }, M.flyback.solve(p).outputs, pb ? M.handoff.pfcSpec(pb.p, pb.res.outputs) : null), null, 1));
  out.push('OpenMagnetics job written to ' + process.argv[oj + 1]);
}
// --evidence <file> writes everything the evidence record (evidence/evidence.py) refers to: inputs, results, checks, OpenMagnetics comparison
const ei = process.argv.indexOf('--evidence');
if (ei > 0) {
  const inp = Object.fromEntries(['sys', 'hbres', 'emi', 'pfc', 'flyback', 'ctl', 'mech', 'req'].map(k => [k, S[k]])), blocks = {}, checks = {};
  E.blocks.concat([E.sysBlock]).forEach(b => { b.checks.forEach(c => { checks[c.id] = { level: c.level, msg: c.msg }; }); if (b.id) blocks[b.id] = { p: b.p, outputs: b.id === 'aux' ? b.fb.outputs : b.res && b.res.outputs }; });
  const po = blocks.pfc && blocks.pfc.outputs, derived = po ? { pfc_ripple_pct: 100 * po.dI / po.Ipk_ph, bulk_uF_per_W: blocks.pfc.p.Cbulk_mF * 1000 / blocks.pfc.p.Pout } : {};
  let om = null;
  if (S.om) {
    om = { raw: S.om, flyback: M.handoff.compare({ flyback: M.system.effFlyback(S) }, S.om) };
    const j = S.om.job.pfc, r = S.om.pfc;
    if (j && r && !r.error) { // our ripple formula at OpenMagnetics' own inductance and operating point; and the ripple its inductance would give at our worst case
      const L = r.designRequirements.L_nominal_H, o = j.operatingPoints[0], V = o.outputVoltages[0], D = r.operatingPoint.current.duty, Vin = V * (1 - D) / j.efficiency, now = blocks.pfc;
      const nowJob = M.handoff.pfcSpec(now.p, now.outputs);
      om.pfc = { ripple_ours: Vin * D / (o.switchingFrequency * L), ripple_om: r.operatingPoint.current.peakToPeak, L_om: L, ripple_worst_at_L_om: V / (4 * o.switchingFrequency * L), stale: JSON.stringify(nowJob) !== JSON.stringify(j) };
    }
  }
  fs.writeFileSync(process.argv[ei + 1], JSON.stringify({ study: path.basename(file), in: inp, blocks: blocks, checks: checks, om: om, derived: derived }));
}
if (process.argv.includes('--json')) console.log(JSON.stringify({ E: { Pout: E.Pout, Plink: E.Plink, loss: E.loss }, hb: E.blocks.find(b => b.id === 'stage').res.outputs }, null, 1));
else console.log(out.join('\n'));
