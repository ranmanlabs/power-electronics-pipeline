/* Parts requirements: turns the evaluated study into one row per part role (what the part must withstand, with the figure
   and rule behind every limit), for parts/select.py to search vendors with. No part is chosen here.
   Every limit is a rating the part must meet; "basis" says where it comes from, so an engineer can check or override it.
   Roles marked custom (wound magnetics, the work coil) are made, not bought: they are listed so the BOM is complete. */
(function (root) {
  'use strict';
  const AUX = root.AUX;
  const r4 = x => x == null || !isFinite(x) ? null : +(+x).toPrecision(4);
  const SQ2 = Math.SQRT2;
  // rules: the derating used for each kind of rating; written into the file so the selection report can quote them
  const RULES = {
    semiV: 'Semiconductor voltage rating at least the peak applied voltage divided by the stage derating (80% unless the stage says otherwise).',
    semiI: 'Semiconductor continuous current rating (datasheet, 25 °C case) at least twice the RMS current and at least the peak current divided by 0.8: datasheet 25 °C ratings are optimistic at a hot heatsink.',
    elcoV: 'Aluminium electrolytic voltage rating at least 1.1 times the peak bus voltage (450 V parts on a 400 V bus are normal practice; 80% derating is not achievable for this technology).',
    filmV: 'Film capacitor DC rating at least the peak voltage divided by 0.8.',
    xyV: 'Safety capacitors (X2, Y2) rated for at least the highest mains RMS voltage.',
    fuse: 'Fuse rated current at least the input RMS current divided by 0.75 (fuse rerating at ambient), voltage at least the highest mains RMS voltage. Melting I²t at least the inrush pulse I²t divided by 0.29: a fuse that sees the pulse at every switch-on (about 10,000 times in its life) should be loaded to no more than about 29% of its melting I²t (fuse makers\' pulse guidance; confirm with the chosen fuse\'s pulse curve).',
    res: 'Resistor power rating at least twice the dissipation; working voltage at least the applied peak divided by 0.8.',
    par: 'Parallel parts: the count is chosen per candidate so the total capacitance and the total ripple current are both met.'
  };
  // I²t of the switch-on pulse: the bulk capacitor charging through the cold limiter, i = Ipk·e^(-t/RC), so ∫i² dt = Ipk²·R·C/2.
  const inrushI2t = (p, o) => o.Iinr * o.Iinr * p.ntcR * p.Cbulk / 2;
  function reqInd(E, S) {
    const B = id => E.blocks.find(b => b.id === id), emi = B('emi'), pfc = B('pfc'), hb = B('stage'), aux = B('aux');
    const rows = [], add = r => rows.push(Object.assign({ custom: false, qty: 1, require: {}, prefer: {}, basis: {}, notes: [] }, r));
    if (emi && emi.res) {
      const p = emi.p, o = emi.res.outputs, Vmax = p.Vac_max, Vpk = Vmax * SQ2;
      add({ role: 'emi.fuse', ref: 'F1', stage: 'emi', category: 'fuse', desc: 'Mains input fuse',
        require: { current_A: { min: r4(p.Iline / 0.75) }, voltage_Vac: { min: Vmax }, i2t_A2s: { min: r4(inrushI2t(p, o) / 0.29) }, speed: { oneOf: ['slow'] } },
        basis: { current_A: 'input RMS current ' + r4(p.Iline) + ' A at ' + p.Vac_min + ' V / 0.75', voltage_Vac: 'highest mains ' + Vmax + ' V rms',
          i2t_A2s: 'inrush pulse ' + r4(inrushI2t(p, o)) + ' A²s (' + r4(o.Iinr) + ' A peak, decaying with the ' + p.ntcR + ' Ω cold limiter and the ' + r4(p.Cbulk * 1e3) + ' mF bulk capacitor: I²·R·C/2) / 0.29', speed: 'time-delay (slow-blow): the inrush and the X-capacitor charge at every switch-on, and line surges, must not age the element' }, rule: 'fuse',
        notes: ['The pulse estimate ignores the line and filter impedance, so it is on the high side.', 'Needs a holder or clips unless an axial PCB-mount version is chosen; the power board\'s footprint decides.'] });
      add({ role: 'emi.mov', ref: 'RV1', stage: 'emi', category: 'varistor', desc: 'Mains surge varistor',
        require: { vac_V: { min: Vmax, max: p.movVac }, surge_A: { min: p.movA } },
        basis: { vac_V: 'continuous rating above the highest mains ' + Vmax + ' V, up to the ' + p.movVac + ' V the study assumes', surge_A: 'surge current entered (' + p.movA + ' A, 8/20 µs)' },
        notes: ['Clamping voltage at the expected surge current must stay below what downstream parts withstand (' + p.downV + ' V): read it from the V-I curve, not the headline figure.'] });
      add({ role: 'emi.cx', ref: 'CX1' + (p.stages > 1 ? '-CX' + p.stages : ''), qty: p.stages, stage: 'emi', category: 'safety_cap', desc: 'X2 capacitor, line to line',
        require: { cap_F: { min: r4(p.Cx_uF * 0.9e-6), max: r4(p.Cx_uF * 1.25e-6) }, voltage_Vac: { min: Vmax }, safety_class: { oneOf: ['X2', 'X1'] } },
        basis: { cap_F: p.Cx_uF + ' µF per filter stage (-10% / +25% to allow the next standard value)', voltage_Vac: 'highest mains', safety_class: 'line-to-line across mains' }, rule: 'xyV' });
      add({ role: 'emi.cy', ref: 'CY1-CY' + (2 * p.stages), qty: 2 * p.stages, stage: 'emi', category: 'safety_cap', desc: 'Y capacitor, line or neutral to protective earth',
        require: { cap_F: { min: r4(p.Cy_nF * 0.5e-9), max: r4(p.Cy_nF * 1e-9) }, voltage_Vac: { min: Vmax }, safety_class: { oneOf: ['Y2', 'Y1'] } },
        basis: { cap_F: 'at most the ' + p.Cy_nF + ' nF that keeps earth leakage under ' + p.leakLimit_mA + ' mA', voltage_Vac: 'highest mains', safety_class: 'line to protective earth' }, rule: 'xyV' });
      add({ role: 'emi.ldm', ref: 'L1' + (p.stages > 1 ? '-L' + p.stages : ''), qty: p.stages, stage: 'emi', category: 'inductor', desc: 'Differential-mode filter choke',
        require: { inductance_H: { min: r4(p.Ldm_uH * 0.9e-6) }, current_A: { min: r4(p.Iline / 0.8) }, dcr_ohm: { max: r4(p.dcr_mohm / 1000) } },
        basis: { inductance_H: p.Ldm_uH + ' µH entered (−10%); check it holds at ' + r4(p.Iline * SQ2) + ' A peak, i.e. not saturating', current_A: 'input RMS current / 0.8', dcr_ohm: 'resistance the loss figure assumes' } });
      add({ role: 'emi.lcm', ref: 'L' + (p.stages + 1), custom: true, stage: 'emi', category: 'inductor', desc: 'Common-mode choke: NOT SIZED YET (the EMI model covers differential mode only)',
        notes: ['Size from a pre-compliance scan of the first board, or add a common-mode model. Rated current at least ' + r4(p.Iline / 0.8) + ' A.'] });
      add({ role: 'emi.ntc', ref: 'RT1', stage: 'emi', category: 'ntc', desc: 'Inrush-limiting thermistor',
        require: { r25_ohm: { min: r4(p.ntcR * 0.8), max: r4(p.ntcR * 1.2) }, energy_J: { min: r4(o.E) } },
        basis: { r25_ohm: p.ntcR + ' Ω ±20%', energy_J: 'energy absorbed charging the bulk capacitor, ' + r4(o.E) + ' J' },
        notes: [p.bypass ? 'Bypassed by a relay after start-up, so its steady current rating matters only if the relay fails to close.' : 'Not bypassed: steady-state current rating must exceed ' + r4(p.Iline) + ' A.'] });
      if (p.bypass) add({ role: 'emi.relay', ref: 'K1', stage: 'emi', category: 'relay', desc: 'NTC bypass relay',
        require: { contact_A: { min: r4(p.Iline / 0.8) }, contact_Vac: { min: Vmax } },
        basis: { contact_A: 'input RMS current / 0.8', contact_Vac: 'highest mains' }, prefer: { coil_V: [12, 18, 24] },
        notes: ['Coil voltage to match the auxiliary rail chosen in the auxiliary supply.'] });
      const Rhalf = p.Rdis_kohm * 1e3 / 2, Pd = Vmax * Vmax / (p.Rdis_kohm * 1e3);
      add({ role: 'emi.rdis', ref: 'R1, R2', qty: 2, stage: 'emi', category: 'resistor', desc: 'X-capacitor discharge resistors, two in series',
        require: { resistance_ohm: { min: r4(Rhalf * 0.95), max: r4(Rhalf * 1.05) }, power_W: { min: r4(2 * Pd / 2) }, voltage_V: { min: r4(Vpk / 2 / 0.8) } },
        basis: { resistance_ohm: 'half of the ' + p.Rdis_kohm + ' kΩ total (two in series, so one short circuit leaves a safe part)', power_W: 'twice the ' + r4(Pd / 2) + ' W each dissipates at ' + Vmax + ' V', voltage_V: 'half the mains peak / 0.8' }, rule: 'res' });
    }
    if (pfc && pfc.res) {
      const p = pfc.p, o = pfc.res.outputs, Vpk = o.Vds, ph = p.phases, d = p.derate / 100;
      add({ role: 'pfc.fast', ref: 'Q1-Q' + (2 * ph), qty: 2 * ph, stage: 'pfc', category: 'mosfet', desc: 'Totem-pole PFC fast leg switches (' + ph + ' phase' + (ph > 1 ? 's' : '') + ')',
        require: { vds_V: { min: r4(Vpk / d) }, id_A: { min: r4(Math.max(2 * o.Irms_L / SQ2, o.Ipk_L / 0.8)) }, technology: { oneOf: ['GaN', 'SiC'] } },
        basis: { vds_V: 'peak switch voltage ' + r4(Vpk) + ' V (bus plus overshoot) / ' + p.derate + '%', id_A: 'phase inductor ' + r4(o.Irms_L) + ' A rms shared by the two switches of a leg, peak ' + r4(o.Ipk_L) + ' A', technology: 'continuous-conduction totem-pole: the body diode is hard-commutated, so silicon MOSFETs are not usable' }, rule: 'semiI' });
      add({ role: 'pfc.slow', ref: 'Q' + (2 * ph + 1) + ', Q' + (2 * ph + 2), qty: 2, stage: 'pfc', category: 'mosfet', desc: 'Totem-pole PFC line-frequency leg',
        require: { vds_V: { min: r4(Vpk / d) }, id_A: { min: r4(Math.max(2 * o.Iin_rms / SQ2, o.Iin_pk / 0.8)) }, rds_ohm: { max: r4(0.0025 * p.Pout / (o.Iin_rms * o.Iin_rms * 1.8)) } },
        basis: { vds_V: 'as the fast leg', id_A: 'input ' + r4(o.Iin_rms) + ' A rms, each switch conducts half the line cycle; peak ' + r4(o.Iin_pk) + ' A', rds_ohm: 'conduction loss of the leg (one switch always on, Iin² × Rds) at most 0.25% of the ' + r4(p.Pout) + ' W, with Rds at 25 °C rising 1.8 times when hot' }, rule: 'semiI' });
      add({ role: 'pfc.l', ref: 'L' + (10) + (ph > 1 ? '-L' + (9 + ph) : ''), qty: ph, custom: true, stage: 'pfc', category: 'inductor', desc: 'PFC boost inductor (wound to the OpenMagnetics design)',
        require: { inductance_H: { min: r4(o.L) }, current_A: { min: r4(o.Irms_L) }, peak_A: { min: r4(o.Ipk_L) } }, basis: { inductance_H: 'PFC stage result', current_A: 'RMS', peak_A: 'must not saturate' } });
      const Vb = p.Vbulk + o.ripple / 2, Ctot = p.Cbulk_mF * 1e-3, I100 = p.Pout / (SQ2 * p.Vbulk);
      add({ role: 'pfc.cbulk', ref: 'C10…', stage: 'pfc', category: 'elco', desc: 'Bulk capacitor bank', parallel: true, ripple_freq: 'low',
        require: { voltage_V: { min: r4(Vb * 1.1) }, total_cap_F: { min: r4(Ctot * (1 + p.tolC / 100)) }, total_ripple_A: { min: r4(I100) } },
        basis: { voltage_V: 'bus ' + p.Vbulk + ' V plus half the ripple, × 1.1', total_cap_F: p.Cbulk_mF + ' mF needed for hold-up and ripple, raised by the −' + p.tolC + '% tolerance', total_ripple_A: 'second-harmonic current P / (√2 Vbus) = ' + r4(I100) + ' A rms at 100 Hz; the inverter\'s switching current is taken by the film capacitor at the bridge' },
        prefer: { life_h: 'longest at 105 °C' }, rule: 'elcoV' });
    }
    if (hb && hb.res) {
      const p = hb.p, o = hb.res.outputs, op = (o.ops || []).filter(x => x.op).map(x => x.op), d = p.derate / 100;
      const mx = k => op.length ? Math.max.apply(null, op.map(x => x[k])) : null;
      const Isw = mx('Isw'), Ipk = mx('Ipk'), Icap = mx('Icap'), Vcpk = mx('Vc_pk'), f = op.length ? op[1 % op.length].f : null, V = p.Vdc_nom * (1 + p.busTol / 100);
      add({ role: 'hb.sw', ref: 'Q20, Q21', qty: 2, stage: 'stage', category: 'mosfet', desc: 'Half-bridge inverter switches',
        require: { vds_V: { min: r4(o.Vds / d) }, id_A: { min: r4(Math.max(2 * Isw, Ipk / 0.8)) }, rds_ohm: { max: p.Rds } },
        basis: { vds_V: 'bus ' + r4(V) + ' V plus ' + p.overshoot + '% overshoot = ' + r4(o.Vds) + ' V / ' + p.derate + '%', id_A: 'switch ' + r4(Isw) + ' A rms, coil ' + r4(Ipk) + ' A peak (worst operating corner)', rds_ohm: 'on-resistance the loss figure assumes (' + p.Rds + ' Ω at 25 °C); a higher value raises the inverter loss' },
        notes: ['Output charge at most ' + p.Qoss_nC + ' nC (zero-voltage switching check assumes it): read from the datasheet.', 'IGBTs are common in induction heaters at this frequency; the loss model is for MOSFETs, so an IGBT needs its own loss figures.'], rule: 'semiI' });
      add({ role: 'hb.cres', ref: 'C20…', stage: 'stage', category: 'film_cap', desc: 'Resonant capacitor (' + (p.capTopology === 'split' ? 'split pair' : 'single series') + ')', parallel: true,
        require: { voltage_V: { min: r4(Vcpk / 0.8) }, total_cap_F: { min: r4(p.C_uF * 1e-6 * 0.97), max: r4(p.C_uF * 1e-6 * 1.03) }, total_ripple_A: { min: r4(Icap) }, tolerance_pct: { max: p.tolC }, dielectric: { oneOf: ['Polypropylene'] } },
        basis: { voltage_V: 'peak ' + r4(Vcpk) + ' V (DC half-bus plus resonant swing) / 0.8', total_cap_F: p.C_uF + ' µF ±3% for the bank (sets the resonant frequency)', total_ripple_A: r4(Icap) + ' A rms at ' + (f ? r4(f / 1e3) + ' kHz' : 'the operating frequency'), tolerance_pct: 'tolerance the frequency limits assume; vessel detection also relies on it', dielectric: 'low loss at tens of amps and tens of kilohertz' },
        notes: ['Check the AC voltage rating at the operating frequency (film capacitors derate it with frequency) against ' + r4((Vcpk - V / 2) / SQ2) + ' V rms.', 'Capacitors sold for induction heating ("MKP resonant") are rated for this duty.'], rule: 'filmV' });
      const Ihf = op.length ? Math.sqrt(Math.max(Isw * Isw - Math.pow(o.Pin / p.Vdc_nom, 2), 0)) : null, dV = 0.05 * p.Vdc_nom;
      add({ role: 'hb.cdc', ref: 'C30…', stage: 'stage', category: 'film_cap', desc: 'Film DC-link capacitor at the bridge (switching current)', parallel: true,
        require: { voltage_V: { min: r4(V / 0.8) }, total_cap_F: { min: r4(f ? Ihf * SQ2 / (2 * Math.PI * f * dV / 2) : null) }, total_ripple_A: { min: r4(Ihf) } },
        basis: { voltage_V: 'bus / 0.8', total_cap_F: 'keeps the switching ripple below 5% of the bus (' + r4(dV) + ' V peak-peak) at the operating frequency', total_ripple_A: 'AC part of the high-side switch current, √(Isw² − Idc²)' }, rule: 'filmV',
        notes: ['Placed tight across the half-bridge to keep the switching loop small.'] });
      add({ role: 'hb.drv', ref: 'U20', stage: 'stage', category: 'gate_driver', desc: 'Isolated half-bridge gate driver',
        require: { channels: { min: 2 }, cmti_kV_us: { min: r4(2 * V / (p.tf_ns * 1e-9) / 1e9) } },
        basis: { channels: 'high and low side', cmti_kV_us: 'twice the switching edge ' + r4(V) + ' V in ' + p.tf_ns + ' ns' },
        notes: ['Isolation class (functional or reinforced) depends on whether the control side is touchable: decide in the safety design before choosing.'] });
      add({ role: 'hb.coil', ref: 'L20', custom: true, stage: 'stage', category: 'inductor', desc: 'Work coil (wound to the field-model design)',
        require: { inductance_H: { min: r4(p.L_uH * 1e-6) } }, basis: { inductance_H: 'coil with the reference pan in place' },
        notes: [S.coilFem ? 'Field-model result loaded: ' + (S.coilFem.coil && S.coilFem.coil.name) : 'No field-model result loaded: the coil values are placeholders.'] });
    }
    const auxRes = aux && (aux.fb || aux.res);
    if (auxRes && auxRes.outputs && auxRes.outputs.ops) {
      const p = aux.p, o = auxRes.outputs, ops = o.ops || [], d = p.derate / 100, lo = ops[0] || {};
      const mxo = k => ops.length ? Math.max.apply(null, ops.map(x => x[k] || 0)) : null;
      add({ role: 'aux.sw', ref: 'Q40', stage: 'aux', category: 'mosfet', desc: 'Auxiliary flyback switch',
        require: { vds_V: { min: r4(o.Vds_pk / d) }, id_A: { min: r4(mxo('Ipk') / 0.8) } }, basis: { vds_V: 'peak drain voltage ' + r4(o.Vds_pk) + ' V incl. clamp / ' + p.derate + '%', id_A: 'peak primary current / 0.8' }, rule: 'semiV' });
      add({ role: 'aux.d', ref: 'D40', stage: 'aux', category: 'diode', desc: 'Auxiliary output rectifier',
        require: { vrrm_V: { min: r4(o.PIV / d) }, if_A: { min: r4(2 * mxo('Isec_avg')) } }, basis: { vrrm_V: 'reverse voltage ' + r4(o.PIV) + ' V / ' + p.derate + '%', if_A: 'twice the average current; peak ' + r4(mxo('Isec_pk')) + ' A' }, prefer: { type: ['Schottky', 'Fast recovery'] }, rule: 'semiV' });
      add({ role: 'aux.cout', ref: 'C40', stage: 'aux', category: 'elco', desc: 'Auxiliary output capacitor', parallel: true, ripple_freq: 'high',
        require: { voltage_V: { min: r4(p.Vo / 0.8) }, total_cap_F: { min: r4(isFinite(o.Cmin) ? o.Cmin : null) }, esr_ohm: { max: p.ESR_mohm / 1000 }, total_ripple_A: { min: r4(mxo('Isec_rms')) } },
        basis: { voltage_V: p.Vo + ' V / 0.8', total_cap_F: 'ripple requirement', esr_ohm: 'ESR the ripple figure assumes (bank)', total_ripple_A: 'secondary RMS current' }, notes: ['ESR limit is for the bank: parts in parallel divide it.'] });
      add({ role: 'aux.t', ref: 'T40', custom: true, stage: 'aux', category: 'transformer', desc: 'Flyback transformer (wound to the OpenMagnetics design)',
        require: { inductance_H: { min: r4(o.Lp) } }, basis: { inductance_H: 'primary magnetising inductance' } });
    }
    return rows;
  }
  function build(E, S, opts) {
    opts = opts || {};
    const app = S.sys && S.sys.app;
    const parts = app === 'ind' ? reqInd(E, S) : [];
    return { kind: 'workbench-parts-requirements', version: 1, study: S.name || null, app: app, generated: opts.date || null,
      build_qty: opts.boards || 5, rules: RULES, status: app === 'ind' ? 'Requirements from the workbench study; no part is chosen here.' : 'Parts requirements are written for the induction heater only so far.',
      open_checks: E.blocks.reduce((n, b) => n + (b.checks || []).filter(c => c.level !== 'ok').length, 0), parts: parts };
  }
  AUX.register({ id: 'partsreq', title: 'Parts requirements', status: AUX.STATUS.draft, validity: 'Voltage, current and value limits with stated derating; thermal design not included', build: build, RULES: RULES });
})(typeof window !== 'undefined' ? window : globalThis);
