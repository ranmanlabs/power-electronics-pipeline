/* Coil and vessel from the field model: reads the result file written by magnetics/fem/coil_model.py (axisymmetric eddy-current
   FEM, validated against closed-form results and cross-checked with Elmer) and checks the inverter's coil values against it.
   The page cannot run the FEM itself: the result comes in as a file, like the OpenMagnetics hand-off. */
(function (root) {
  'use strict';
  const AUX = root.AUX;
  function parse(text) {
    const r = typeof text === 'string' ? JSON.parse(text) : text;
    if (!r || r.kind !== 'workbench-coil-fem-result') throw new Error('Not a coil FEM result (expected kind "workbench-coil-fem-result").');
    if (!Array.isArray(r.utensils) || !r.utensils.length) throw new Error('The result has no utensil rows.');
    return r;
  }
  const ref = r => r.utensils[0];
  const isTemplate = r => /^\s*TEMPLATE/i.test(r.coil_status || '');
  // reflected resistance of the reference pan at another frequency, by log-log interpolation of the frequency sweep
  function rworkAt(r, f) {
    const s = (r.frequency_sweep_reference_pan || []).slice().sort((a, b) => a.f_Hz - b.f_Hz);
    if (s.length < 2) return null;
    let i = 0; while (i < s.length - 2 && f > s[i + 1].f_Hz) i++;
    const a = s[i], b = s[i + 1], k = Math.log(b.Rwork_ohm / a.Rwork_ohm) / Math.log(b.f_Hz / a.f_Hz);
    return { R: a.Rwork_ohm * Math.pow(f / a.f_Hz, k), k: k, L: a.L_uH * Math.pow(f / a.f_Hz, Math.log(b.L_uH / a.L_uH) / Math.log(b.f_Hz / a.f_Hz)) };
  }
  function coilValues(r) { const u = ref(r); return { L_uH: +u.L_uH.toPrecision(4), Rwork: +u.Rwork_ohm.toPrecision(4), Rcoil: +u.Rcoil_ohm.toPrecision(3) }; }
  function utensilTable(r) { return r.utensils.map(u => [u.name, +u.Rwork_x_ref.toPrecision(3), +u.L_x_ref.toPrecision(3), u.allowed ? 1 : 0]); }
  function checks(r, hb, out) {
    const c = [];
    if (!r) {
      c.push(AUX.check('warn', 'fem.none', 'Coil inductance and resistances (' + hb.L_uH + ' µH, ' + hb.Rwork + ' Ω reflected, ' + hb.Rcoil + ' Ω winding) are placeholders: neither computed from the coil geometry nor measured.', 'Run magnetics/fem/coil_model.py on the coil drawing and load the result on this tab, or enter LCR-meter measurements of the coil with the pan in place.'));
      return c;
    }
    if (isTemplate(r)) c.push(AUX.check('warn', 'fem.template', 'The loaded field-model result is for the template coil (' + (r.coil && r.coil.name || 'template') + '), not our coil drawing.', 'Enter the real coil dimensions in magnetics/coils/, re-run coil_model.py and load the new result.'));
    const v = coilValues(r), dif = (a, b) => Math.abs(a - b) / Math.abs(b);
    const off = [];
    if (dif(hb.L_uH, v.L_uH) > 0.02) off.push('L ' + hb.L_uH + ' µH against ' + v.L_uH);
    if (dif(hb.Rwork, v.Rwork) > 0.02) off.push('reflected resistance ' + hb.Rwork + ' Ω against ' + v.Rwork);
    if (dif(hb.Rcoil, v.Rcoil) > 0.05) off.push('winding resistance ' + hb.Rcoil + ' Ω against ' + v.Rcoil);
    if (off.length) c.push(AUX.check('warn', 'fem.differ', 'Entered coil values differ from the field-model result: ' + off.join('; ') + '.', 'Press "Use these coil values" on this tab, or keep the entered values and write down why (for example an LCR measurement, which takes precedence over the model).'));
    const fop = out && out.ops && out.ops[1] && out.ops[1].f;
    if (fop && Math.abs(fop - r.frequency_Hz) / r.frequency_Hz > 0.1) {
      const at = rworkAt(r, fop);
      c.push(AUX.check('warn', 'fem.freq', 'The field model was solved at ' + AUX.si(r.frequency_Hz, 'Hz') + ' but the inverter runs at ' + AUX.si(fop, 'Hz') + '. The reflected resistance changes with frequency' + (at ? ' (about f^' + AUX.num(at.k, 2) + '; ' + AUX.num(at.R, 3) + ' Ω and ' + AUX.num(at.L, 3) + ' µH at the operating frequency)' : '') + '.', 'Re-run coil_model.py with --f ' + Math.round(fop) + ' and load the result.'));
    }
    if (!c.length) c.push(AUX.check('ok', 'fem.ok', 'Coil values agree with the field-model result for this coil at the operating frequency.'));
    return c;
  }
  AUX.register({ id: 'coilfem', title: 'Coil and vessel from the field model', status: AUX.STATUS.ref, validity: 'Axisymmetric eddy-current FEM; linear materials (effective permeability for steel)', parse: parse, checks: checks, coilValues: coilValues, utensilTable: utensilTable, rworkAt: rworkAt, isTemplate: isTemplate });
})(typeof window !== 'undefined' ? window : globalThis);
