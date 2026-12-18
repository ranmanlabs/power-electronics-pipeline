/* Reads what the SRM pre-design workbench exports and turns it into inputs for the SRM phase-leg model.
   Three kinds of file are recognised by their content, not their name:
     - the study file (JSON, kind "srm-workbench-study"): pole combination, rated speed, torque targets, bus voltage, turns, stack, air gap
     - the FEMM README (text, first line "SRM workbench DXF set"): the geometry constants, turns, stack and the design peak current
     - the aligned or unaligned assembly DXF: counted and measured, as a cross-check of the pole combination and the air gap
   Only values the files actually hold are set. Nothing is estimated here: inductances, phase resistance and efficiency are not in these
   files (they are results of the finite-element runs), so they are reported as missing. */
(function (root) {
  'use strict';
  const AUX = root.AUX;
  const num = v => (v == null || v === '' || !isFinite(+v)) ? null : +v;

  function kindOf(text) {
    const t = String(text).replace(/^\uFEFF/, '').trim();
    if (t.charAt(0) === '{') { try { const j = JSON.parse(t); if (j && j.kind === 'srm-workbench-study') return 'study'; } catch (e) { /* not JSON */ } }
    if (t.charAt(0) === '{') { try { const j = JSON.parse(t); if (j && j.meta && j.inductance_and_saturation && j.resistance) return 'results'; } catch (e) { /* not JSON */ } }
    if (/^"?# flux linkage lambda/i.test(t)) return 'lambda';
    if (/^"?# torque T/i.test(t)) return 'torque';
    if (/^"?# per-phase currents/i.test(t)) return 'ops';
    if (/^"?# phase A waveforms/i.test(t)) return 'waves';
    if (/^# SRM \d+\/\d+ converter export/i.test(t)) return 'note';
    if (/^SRM workbench DXF set/i.test(t)) return 'readme';
    if (/^0\s*\n\s*SECTION/.test(t) && /ENTITIES/.test(t)) return 'dxf';
    return null;
  }

  function parseStudy(text) {
    const j = JSON.parse(String(text).replace(/^\uFEFF/, '')), s = j.state || {}, q = s.q || {}, a = s.adv || {}, out = { src: 'study file', name: j.name || '' };
    const c = String(s.combo || '').split(',').map(x => parseInt(x, 10));
    if (c.length === 3 && c.every(x => x > 0)) { out.Ns = c[0]; out.Nr = c[1]; out.m = c[2]; }
    out.Vdc = num(q.Vdc); out.rpmRated = num(q.nr) || num(q.nb); out.rpmBase = num(q.nb); out.rpmMax = num(q.nmax);
    out.Tc = num(q.Tc); out.Tpk = num(q.Tpk); out.Tamb = num(q.Tamb); out.Tmax = num(q.Tmax); out.lam = q.lam || '';
    out.turns = num(a.turns); out.stack_mm = num(a.Lfix); out.Do_mm = num(a.Do); out.gap_mm = num(a.g); out.rsh_mm = num(a.rsh);
    out.hasResults = !!(s.useTable && s.tableText) || !!(s.femm && s.femm.text);
    out.application = s.app || '';
    return out;
  }

  function parseReadme(text) {
    const t = String(text), out = { src: 'FEMM README' }, g = (re, i) => { const m = re.exec(t); return m ? m[i == null ? 1 : i] : null; };
    let m = /SRM workbench DXF set:\s*(\d+)\s*\/\s*(\d+)\s*,\s*(\d+)\s*phase/i.exec(t);
    if (m) { out.Ns = +m[1]; out.Nr = +m[2]; out.m = +m[3]; }
    out.turns = num(g(/NTURN\s*=\s*([\d.]+)/)); out.stack_mm = num(g(/STACK\s*=\s*([\d.]+)/));
    m = /RB,\s*RG\s*=\s*([\d.]+)\s*,\s*([\d.]+)/.exec(t); if (m) { out.RB = +m[1]; out.RG = +m[2]; out.gap_mm = +(out.RB - out.RG).toFixed(4); }
    out.RS = num(g(/\bRS\s*=\s*([\d.]+)/)); out.RSH = num(g(/RR,\s*RSH\s*=\s*[\d.]+\s*,\s*([\d.]+)/)); out.ROUT0 = num(g(/ROUT0\s*=\s*([\d.]+)/));
    if (out.ROUT0) out.Do_mm = 2 * out.ROUT0;
    m = /Workbench design:\s*([\d.]+)\s*turns,\s*([\d.]+)\s*A peak,\s*([^,]+),\s*([\d.]+)\s*mm/i.exec(t);
    if (m) { out.turnsDesign = +m[1]; out.IpkWb = +m[2]; out.lam = m[3].trim(); out.lamThk_mm = +m[4]; }
    return out;
  }

  // DXF: pairs of lines, a group code then a value. Only ARC, CIRCLE and LINE entities are needed.
  function parseDxf(text) {
    const L = String(text).split(/\r?\n/), ent = []; let i = 0, inEnt = false, cur = null;
    for (; i + 1 < L.length; i += 2) {
      const code = L[i].trim(), val = L[i + 1].trim();
      if (code === '0') { if (cur) ent.push(cur); cur = null; if (val === 'SECTION') continue; if (val === 'ENDSEC') { inEnt = false; continue; } if (inEnt && (val === 'ARC' || val === 'CIRCLE' || val === 'LINE')) cur = { t: val }; continue; }
      if (code === '2' && val === 'ENTITIES') { inEnt = true; continue; }
      if (cur) { if (code === '8') cur.layer = val; else if (code === '10') cur.x = +val; else if (code === '20') cur.y = +val; else if (code === '40') cur.r = +val; else if (code === '50') cur.a1 = +val; else if (code === '51') cur.a2 = +val; else if (code === '11') cur.x2 = +val; else if (code === '21') cur.y2 = +val; }
    }
    if (cur) ent.push(cur);
    const arcs = ent.filter(e => e.t === 'ARC' && isFinite(e.r)), circ = ent.filter(e => e.t === 'CIRCLE' && isFinite(e.r));
    const st = arcs.filter(e => e.layer === 'STATOR'), ro = arcs.filter(e => e.layer === 'ROTOR');
    const out = { src: 'DXF', entities: ent.length };
    if (st.length && ro.length) {
      const rb = Math.min.apply(null, st.map(e => e.r)), rg = Math.max.apply(null, ro.map(e => e.r)), eq = (a, b) => Math.abs(a - b) < 1e-3;
      out.Ns = st.filter(e => eq(e.r, rb)).length; out.Nr = ro.filter(e => eq(e.r, rg)).length;
      out.RB = rb; out.RG = rg; out.gap_mm = +(rb - rg).toFixed(4);
    }
    const so = circ.filter(e => e.layer === 'STATOR'), sh = circ.filter(e => e.layer === 'SHAFT');
    if (so.length) out.Do_mm = 2 * Math.max.apply(null, so.map(e => e.r));
    if (sh.length) out.rsh_mm = Math.max.apply(null, sh.map(e => e.r));
    return out;
  }


  // The solved results of the workbench (scalars JSON), and the operating-point table
  const opRow = o => ({ rpm: num(o.rpm), Tshaft: num(o.T_shaft_Nm), Pshaft: num(o.P_shaft_W), Tem: num(o.T_em_mean_Nm), Vbus: num(o.V_bus_V), mode: o.mode, thOn: num(o.theta_on_deg), thOff: num(o.theta_off_deg), Ipk: num(o.I_peak_A), Irms: num(o.I_rms_A), Iavg: num(o.I_avg_A), Idc: num(o.I_dc_link_avg_A), cond: num(o.conduction_deg), chopWin: num(o.chop_window_deg), ext: num(o.theta_ext_deg), extMargin: num(o.ext_margin_to_aligned_deg), ripple: num(o.torque_ripple_pct), Pcu: num(o.P_cu_W), Pfe: (num(o.P_fe_stator_W) || 0) + (num(o.P_fe_rotor_W) || 0), Pfw: num(o.P_fw_W), Pin: num(o.P_in_W), eta: num(o.efficiency), fchop: num(o.chop_freq && typeof o.chop_freq === 'object' ? o.chop_freq.mean_Hz : o.chop_freq), bandA: num(o.chop_freq && o.chop_freq.band_A), feasible: o.feasible === true || o.feasible === 'True', overPeak: o.exceeds_design_peak === true || o.exceeds_design_peak === 'True', ironSrc: o.iron_loss_source || '' });
  function parseResults(text) {
    const j = JSON.parse(String(text).replace(/^\uFEFF/, '')), g = (o, k) => o && o[k] != null ? num(o[k]) : null, m = j.meta || {}, r = j.resistance || {}, L = j.inductance_and_saturation || {}, e = j.efficiency_at_rated || {};
    const out = { src: 'results file' };
    const mm = /SRM\s*(\d+)\s*\/\s*(\d+)\s*,\s*(\d+)\s*phase/i.exec(m.machine || ''); if (mm) { out.Ns = +mm[1]; out.Nr = +mm[2]; out.m = +mm[3]; }
    out.Vdc = num(m.Vdc_V); out.rpmRated = num(m.rated_speed_rpm);
    const mi = j.mutual_inductance && (j.mutual_inductance['at_10.2A'] || j.mutual_inductance['at_5.1A']) || {};
    const ops = (j.operating_points || []).map(opRow), rated = ops.filter(x => x.rpm === out.rpmRated)[0] || ops[ops.length - 1] || null;
    const res = {
      name: m.workbench || '', machine: m.machine || '', IpkDesign: num(m.design_peak_current_A), Itrip: num(m.trip_current_A), TshaftRated: num(m.rated_shaft_torque_Nm),
      Rhot: g(r, 'R_phase_ohm'), Tcalc: g(r, 'T_calc_C'), R20: g(r, 'R_phase_at_20C_ohm'), RTmax: g(r, 'R_phase_at_Tmax_ohm'), Tmax: g(r, 'T_max_C'),
      turnsPerPhase: r.winding ? num(r.winding.turns_per_phase) : null, fill: g(r, 'fill_factor'), wireD_mm: g(r, 'bare_wire_diameter_mm'),
      satFrac: g(L, 'saturation_fraction_at_Ipeak'), La: g(L, 'L_aligned_unsat_mH'), Lu: g(L, 'L_unaligned_mH'), Isat10: g(L, 'I_secant_inductance_down_10pct_A'), IhalfInc: g(L, 'I_incremental_inductance_half_A'), BstatorPole: g(L, 'B_stator_pole_max_at_Ipeak_aligned_T'), tableTo: g(L, 'lambda_table_valid_to_A'),
      Pcu: g(e, 'P_cu_W'), Pfe: (g(e, 'P_fe_stator_W') || 0) + (g(e, 'P_fe_rotor_W') || 0), Pfw: g(e, 'P_fw_W'), eta: g(e, 'efficiency'), Pin: g(e, 'P_in_W'),
      nBase: j.base_speed ? g(j.base_speed, 'rpm') : null,
      Vmin_design: j.min_bus_voltage_at_rated_speed && j.min_bus_voltage_at_rated_speed.at_design_peak_current ? g(j.min_bus_voltage_at_rated_speed.at_design_peak_current, 'V_min_V') : null,
      Vmin_trip: j.min_bus_voltage_at_rated_speed && j.min_bus_voltage_at_rated_speed.at_trip_current ? g(j.min_bus_voltage_at_rated_speed.at_trip_current, 'V_min_V') : null,
      Tmax_em_design: j.torque_capability_at_rated_speed ? g(j.torque_capability_at_rated_speed, 'T_mean_max_at_design_peak_Nm') : null, Tmax_em_trip: j.torque_capability_at_rated_speed ? g(j.torque_capability_at_rated_speed, 'T_mean_max_at_trip_Nm') : null,
      extMargin: j.extinction && j.extinction.rated ? g(j.extinction.rated, 'margin_to_aligned_deg') : null, thOffLatest: j.extinction && j.extinction.rated ? g(j.extinction.rated, 'theta_off_latest_deg') : null,
      dTon: j.firing_sensitivity ? g(j.firing_sensitivity, 'dT_dthon_Nm_per_deg') : null, dToff: j.firing_sensitivity ? g(j.firing_sensitivity, 'dT_dthoff_Nm_per_deg') : null, dTboth: j.firing_sensitivity ? g(j.firing_sensitivity, 'dT_dboth_Nm_per_deg') : null, dTbothPct: j.firing_sensitivity ? g(j.firing_sensitivity, 'pct_of_mean_per_deg_both') : null,
      ripple: j.torque_at_rated ? g(j.torque_at_rated, 'ripple_pct_pk_pk_over_mean') : null, TpkInst: j.torque_at_rated ? g(j.torque_at_rated, 'T_peak_inst_Nm') : null,
      Madj: Math.max(g(mi, 'max_abs_M_to_B_mH') || 0, g(mi, 'max_abs_M_to_D_mH') || 0), Mopp: g(mi, 'max_abs_M_to_C_mH'), Emf_undriven: g(mi, 'peak_emf_in_undriven_B_V_at_rated_speed'),
      cycleDiffPct: j.femm_cycle_check && j.femm_cycle_check.n3000_same_currents ? g(j.femm_cycle_check.n3000_same_currents, 'mean_diff_pct') : null,
      Vphase_min_femm: j.femm_cycle_check && j.femm_cycle_check.n3000 ? g(j.femm_cycle_check.n3000, 'V_phase_A_min_femm_V') : null,
      assumptions: Array.isArray(j.assumptions) ? j.assumptions.slice() : [], ops: ops
    };
    if (rated) { res.PshaftRated = rated.Pshaft; res.rpmRated = rated.rpm; res.Ipk = rated.Ipk; res.Irms = rated.Irms; res.Idc = rated.Idc; res.Tem = rated.Tem; res.condDeg = rated.cond; if (rated.Pcu != null && res.Pcu == null) res.Pcu = rated.Pcu; }
    out.res = res;
    return out;
  }
  function parseOps(text) {
    const lines = String(text).split(/\r?\n/).filter(l => l.trim() && l.charAt(0) !== '"' && l.charAt(0) !== '#'), h = lines[0].split(','), rows = lines.slice(1).map(l => { const c = l.split(','), o = {}; h.forEach((k, i) => { o[k] = c[i]; }); return o; });
    return { src: 'operating-point table', ops: rows.map(opRow) };
  }
  const rec = (key, label, val, unit, from, note) => ({ key: key, label: label, value: val, unit: unit, from: from, note: note || '' });

  // Merge what was read into a new state for S.srm. `prev` is the earlier imported record, if any; later files add to it.
  function apply(parts, prev, prevSet) {
    const wb = Object.assign({}, prev || {}), warn = [], applied = [], srcs = (wb.sources || []).slice();
    const order = ['study', 'readme', 'dxf', 'results', 'ops'], by = {};
    parts.forEach(p => { by[p.kind] = p.data; });
    parts.forEach(p => { if (['lambda', 'torque', 'waves', 'note'].indexOf(p.kind) >= 0 && srcs.indexOf(p.data.src) < 0) srcs.push(p.data.src); });
    order.forEach(k => { const d = by[k]; if (!d) return; if (srcs.indexOf(d.src) < 0) srcs.push(d.src); });
    // pole combination: take the study, then the README, then the DXF; report any disagreement
    const vals = (f) => order.map(k => by[k] && by[k][f] != null ? { v: by[k][f], s: by[k].src } : null).filter(Boolean);
    ['Ns', 'Nr', 'm'].forEach(f => {
      const v = vals(f); if (!v.length) return;
      const nm = { Ns: 'stator poles', Nr: 'rotor poles', m: 'phases' }[f];
      if (v.some(x => x.v !== v[0].v)) warn.push('The files disagree on the number of ' + nm + ': ' + v.map(x => x.s + ' ' + x.v).join(', ') + '. The first listed is used.');
      wb[f] = v[0].v;
    });
    ['gap_mm', 'Do_mm', 'rsh_mm', 'stack_mm', 'turns', 'turnsDesign', 'IpkWb', 'lam', 'lamThk_mm', 'Tc', 'Tpk', 'Tamb', 'Tmax', 'Vdc', 'rpmRated', 'rpmBase', 'RB', 'RG', 'RS', 'name'].forEach(f => { const v = vals(f); if (v.length) wb[f] = v[0].v; });
    [['gap_mm', 'air gap', 0.01], ['Do_mm', 'outer diameter', 0.01], ['stack_mm', 'stack length', 0.01], ['turns', 'turns', 0]].forEach(a => {
      const v = vals(a[0]); if (v.length > 1 && v.some(x => Math.abs(x.v - v[0].v) > a[2] + 1e-9)) warn.push('The files disagree on the ' + a[1] + ': ' + v.map(x => x.s + ' ' + x.v).join(', ') + '.');
    });
    if (wb.turns != null && wb.turnsDesign != null && wb.turns !== wb.turnsDesign) warn.push('Turns per coil: ' + wb.turns + ' in the files, ' + wb.turnsDesign + ' in the design line.');
    // inputs set
    const set = {};
    if (wb.m) { set.m = wb.m; applied.push(rec('m', 'Phases', wb.m, '', 'pole combination')); }
    if (wb.Nr) { set.Nr = wb.Nr; applied.push(rec('Nr', 'Rotor poles', wb.Nr, '', 'pole combination')); }
    if (wb.rpmRated) { set.rpm = wb.rpmRated; applied.push(rec('rpm', 'Rated speed', wb.rpmRated, 'rpm', 'study file')); }
    if (by.study && by.study.Vdc != null) applied.push(rec('(bus)', 'Bus voltage', wb.Vdc, 'V', 'study file', 'taken from the system link, not set here'));
    // solved results: inductances, resistance, losses, conduction window, and what the machine can deliver
    if (by.results) {
      const R = by.results.res; wb.res = Object.assign({}, wb.res || {}, R);
      if (R.Lu != null) { set.Lu_mH = +R.Lu.toFixed(4); applied.push(rec('Lu_mH', 'Unaligned inductance', set.Lu_mH, 'mH', 'results file', 'unsaturated')); }
      if (R.La != null) { set.La_mH = +R.La.toFixed(4); applied.push(rec('La_mH', 'Aligned inductance, unsaturated', set.La_mH, 'mH', 'results file')); }
      if (R.Rhot != null) { set.Rph = +R.Rhot.toFixed(4); applied.push(rec('Rph', 'Phase resistance, hot', set.Rph, 'Ω', 'results file', 'at ' + R.Tcalc + ' °C, a choice in the workbench')); }
      if (R.Pfe != null) { set.Pfe_W = +((R.Pfe || 0) + (R.Pfw || 0)).toFixed(3); applied.push(rec('Pfe_W', 'Iron, friction and windage loss', set.Pfe_W, 'W', 'results file', 'iron from the FEMM cycle, friction analytic')); }
      if (R.condDeg != null) { set.q = +(R.condDeg / 60).toFixed(4); applied.push(rec('q', 'Conduction fraction of a stroke', set.q, '', 'results file', R.condDeg + ' degrees of 60 at the rated point')); }
      if (R.satFrac != null) { set.ksatA = +(1 - R.satFrac).toFixed(4); applied.push(rec('ksatA', 'Aligned inductance at peak current, fraction of unsaturated', set.ksatA, '', 'results file', 'secant inductance at the design peak')); }
      // energy utilisation: the converted energy per stroke from the FE air-gap torque, over the ideal value for the inductance rise at the rated peak current
      const mm = set.m || wb.m, nr = set.Nr || wb.Nr, rp = set.rpm || wb.rpmRated || R.rpm;
      if (R.Tem != null && R.Ipk != null && mm && nr && rp && set.La_mH != null && set.Lu_mH != null) {
        const Wst = R.Tem * 2 * Math.PI * rp / 60 / (mm * nr * rp / 60), dL = (set.La_mH - set.Lu_mH) * 1e-3;
        set.ku = +(2 * Wst / (dL * R.Ipk * R.Ipk)).toFixed(4); applied.push(rec('ku', 'Energy utilisation of the inductance rise', set.ku, '', 'results file', 'FE air-gap torque, converted energy per stroke over ΔL Ipk² / 2'));
      }
    }
    if (by.ops && !(wb.res && wb.res.ops && wb.res.ops.length)) { wb.res = Object.assign({}, wb.res || {}, { ops: by.ops.ops }); }
    wb.sources = srcs;
    const missing = [];
    const need = [['Lu_mH', 'Unaligned inductance'], ['La_mH', 'Aligned inductance, unsaturated'], ['ksatA', 'Aligned inductance at peak current, fraction'], ['ku', 'Energy utilisation'], ['Rph', 'Phase resistance, hot'], ['Pfe_W', 'Iron, friction and windage loss']];
    const have = {}; Object.keys(set).forEach(k => { have[k] = 1; }); (prevSet || []).forEach(k => { have[k] = 1; });
    need.forEach(n => { if (!have[n[0]]) missing.push(n); });
    if (by.study && !by.study.hasResults && !by.results && !(wb.res)) warn.push('The study file holds the inputs only: no solved inductances, flux-linkage table or loss breakdown. They are results of the FE run and are not in these files.');
    if (by.study && by.study.application && by.study.application !== 'srm') { /* the workbench application is the load type (pump, fan), not this board */ }
    if (wb.Nr && wb.m && wb.Ns && wb.Ns !== wb.m * 2 && wb.Ns % wb.m) warn.push('Stator poles ' + wb.Ns + ' is not a multiple of the phases ' + wb.m + '.');
    return { set: set, wb: wb, applied: applied, missing: missing, warnings: warn };
  }

  // Product ku (La - Lu) that gives the workbench's own design peak current at this duty. A consistency target for the FE inductances.
  function impliedKuDL(p, IpkWb) {
    const Pe = p.Pshaft + p.Pfe_W, fph = p.Nr * p.rpm / 60, W = Pe / (p.m * fph);
    return 2 * W / (IpkWb * IpkWb) * 1e3; // mH
  }

  function parseAny(kind, text) { return kind === 'study' ? parseStudy(text) : kind === 'readme' ? parseReadme(text) : kind === 'dxf' ? parseDxf(text) : kind === 'results' ? parseResults(text) : kind === 'ops' ? parseOps(text) : { src: { lambda: 'flux-linkage table', torque: 'torque table', waves: 'waveform table', note: 'results note' }[kind] }; }
  // The files bundled with the workbench, read the same way as files chosen by hand. Returns null if there are none.
  function preload() {
    const B = AUX.SRM_BUNDLE; if (!B || !B.length) return null;
    const parts = []; B.forEach(it => { const k = kindOf(it.text); if (!k) return; try { parts.push({ kind: k, data: parseAny(k, it.text) }); } catch (e) { /* skip */ } });
    if (!parts.length) return null; const r = apply(parts, null); return { set: r.set, wb: r.wb, wbSet: Object.keys(r.set), wbReport: { applied: r.applied, missing: r.missing, warnings: r.warnings } };
  }

  AUX.register({ id: 'srmimport', title: 'SRM workbench import', status: AUX.STATUS.draft, validity: 'Reads the workbench study, FEMM README and DXF; sets only what they hold', kindOf: kindOf, parseResults: parseResults, parseOps: parseOps, parseStudy: parseStudy, parseReadme: parseReadme, parseDxf: parseDxf, apply: apply, preload: preload, parseAny: parseAny, impliedKuDL: impliedKuDL });
})(typeof window !== 'undefined' ? window : globalThis);
