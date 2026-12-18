/* Mains input filter, inrush limiting and surge protection. Draft.
   Differential-mode noise is estimated from the PFC inductor ripple (worst case: interleaved phases add, no cancellation) and compared
   with the conducted-emission AVERAGE limit (the stricter of the two for narrow-band noise). The filter is a cascade of identical LC
   low-pass stages, attenuating 40 dB per decade per stage above its corner. Common-mode noise, parasitic limits to attenuation and
   the real LISN impedance are NOT modelled: those need a pre-compliance measurement. */
(function (root) {
  'use strict';
  const AUX = root.AUX, TWO_PI = 2 * Math.PI;
  const defaults = {
    emcClass: 'Class B', stages: 2, Ldm_uH: 150, Cx_uF: 1.0, cancel_dB: 0, margin_dB: 6,   // per-stage values; cancellation by interleaving is not credited
    Cy_nF: 4.7, leakLimit_mA: 3.5,                                                          // total line-to-earth capacitance; leakage limit (confirm for the applicable standard)
    Rdis_kohm: 220, tDis_s: 1, vDis: 34,                                                    // X-capacitor discharge resistor; time and voltage after unplugging: IEC 60335-1 cl. 22.5 is 34 V within 1 s (household appliances); IEC 62368-1 is 60 V within 2 s
    dcr_mohm: 30,                                                                           // total series resistance of the chokes (placeholder)
    ntcR: 10, ntcHot: 0.4, bypass: 1, inrushLimit: 50, ntcJ: undefined, relayW: 1,          // inrush: cold NTC (ohm), NTC hot (ohm), bypass relay, peak limit (A), NTC energy rating (J)
    movVac: 320, surge_kV: 1, movA: undefined, movClamp: undefined, downV: undefined,       // varistor continuous rating, surge level, varistor surge-current rating, clamp voltage, voltage rating downstream
    breaker_A: 16
  };
  const limitAvg = (cls, f) => { const m = f / 1e6; if (m < 0.15 || m > 30) return null; if (cls === 'Class A') return m <= 0.5 ? 66 : 60; if (m <= 0.5) return 56 - 10 * Math.log10(m / 0.15) / Math.log10(0.5 / 0.15); return m <= 5 ? 46 : 50; };
  const dbuv = v => 20 * Math.log10(Math.max(v, 1e-12) / 1e-6);
  function solve(p) {
    const checks = [], Ld = p.Ldm_uH * 1e-6, Cx = p.Cx_uF * 1e-6, fc = 1 / (TWO_PI * Math.sqrt(Ld * Cx));
    const dIpp = p.dI_pp * Math.pow(10, -p.cancel_dB / 20), I1 = 4 * dIpp / (Math.PI * Math.PI);     // fundamental of a triangular ripple
    const rows = []; let worst = Infinity, worstRow = null;
    for (let n = 1; n <= 20; n++) {
      const f = n * p.fsw * 1e3, lim = limitAvg(p.emcClass, f); if (lim == null) continue;
      const noise = dbuv(50 * I1 / (n * n) / Math.SQRT2), need = noise - lim + p.margin_dB;       // 50 ohm LISN, rms of the harmonic
      const att = f > fc ? 40 * p.stages * Math.log10(f / fc) : 0;
      rows.push({ n: n, f: f, noise: noise, limit: lim, need: need, att: att, margin: att - need });
      if (att - need < worst) { worst = att - need; worstRow = rows[rows.length - 1]; }
    }
    const first = rows[0];
    if (!rows.length) checks.push(AUX.check('warn', 'emi.band', 'No harmonic of the switching frequency falls in the 150 kHz to 30 MHz band.', 'Check the switching frequency.'));
    else {
      const short = -worst;  // dB still missing (positive when short)
      const lcx = Math.pow(10, Math.max(short, 0) / (20 * p.stages));
      checks.push(AUX.check(worst >= 0 ? 'ok' : (worst >= -p.margin_dB ? 'warn' : 'bad'), 'emi.dm', 'Differential-mode filter: attenuation ' + AUX.num(first.att, 3) + ' dB at the first in-band harmonic (' + AUX.si(first.f, 'Hz') + ') against ' + AUX.num(first.need, 3) + ' dB needed' + (p.margin_dB ? ' including ' + p.margin_dB + ' dB margin' : '') + '; worst harmonic has ' + AUX.num(worst, 3) + ' dB spare.', 'Raise the attenuation by ' + AUX.num(Math.max(short, 0), 3) + ' dB: multiply the L x C product of each stage by ' + AUX.num(lcx, 3) + ', or add a stage, or credit a measured interleaving cancellation.'));
    }
    checks.push(AUX.check('warn', 'emi.cm', 'Common-mode noise is not predicted, and filter parasitics that limit attenuation above about 1 MHz are not modelled.', 'Run a pre-compliance conducted-emissions scan on the first prototype and size the common-mode choke and Y capacitors from it.'));
    const Vpk = Math.SQRT2 * p.Vac_max, leak = TWO_PI * p.fline * p.Vac_max * p.Cy_nF * 1e-9 * 1e3;
    checks.push(AUX.check(leak > p.leakLimit_mA ? 'bad' : (leak > 0.8 * p.leakLimit_mA ? 'warn' : 'ok'), 'emi.leak', 'Earth leakage ' + AUX.num(leak, 3) + ' mA at the highest mains with ' + p.Cy_nF + ' nF of Y capacitance, against ' + p.leakLimit_mA + ' mA.', 'Reduce the total Y capacitance to at most ' + AUX.num(p.leakLimit_mA * 0.8 / (TWO_PI * p.fline * p.Vac_max * 1e-9 * 1e3), 3) + ' nF, or confirm the limit that applies.'));
    const vDis = p.vDis > 0 ? p.vDis : 34, CxTot = Cx * p.stages, RdisMax = p.tDis_s / (CxTot * Math.log(Vpk / vDis)), Rd = p.Rdis_kohm * 1e3;
    checks.push(AUX.check(Rd > RdisMax ? 'bad' : 'ok', 'emi.dis', 'X-capacitor discharge: ' + AUX.si(CxTot, 'F') + ' total needs a discharge resistance of at most ' + AUX.si(RdisMax, 'Ω') + ' to fall from the ' + AUX.num(Vpk, 4) + ' V mains peak to ' + vDis + ' V in ' + p.tDis_s + ' s (' + AUX.si(Rd, 'Ω') + ' entered; it takes ' + AUX.num(Rd * CxTot * Math.log(Vpk / vDis), 3) + ' s).', 'Use a discharge resistor of ' + AUX.si(RdisMax * 0.8, 'Ω') + ' or lower (the 0.8 covers resistor tolerance and the capacitors being at the top of theirs), or an active discharge IC.'));
    if (p.tDis_s > 2 || vDis > 60 || (p.tDis_s > 1 && vDis > 34)) checks.push(AUX.check('warn', 'emi.disstd', 'Discharge criterion ' + vDis + ' V within ' + p.tDis_s + ' s is looser than IEC 60335-1 (34 V within 1 s, household appliances) and IEC 62368-1 (60 V within 2 s).', 'Set the voltage and time to the standard the product is certified to: 34 V and 1 s for an induction cooking appliance under IEC 60335-2-6 / 60335-1.'));
    const Iinr = Vpk / p.ntcR, lim = p.inrushLimit, Cb = p.Cbulk, E = 0.5 * Cb * Vpk * Vpk;
    checks.push(AUX.check(Iinr > lim ? 'bad' : (Iinr > 0.9 * lim ? 'warn' : 'ok'), 'emi.inrush', 'Inrush peak ' + AUX.num(Iinr, 3) + ' A (peak mains over the ' + p.ntcR + ' Ω cold limiter) against a limit of ' + lim + ' A; charging the ' + AUX.si(Cb, 'F') + ' bulk capacitor puts ' + AUX.num(E, 3) + ' J into the limiter.', 'Raise the cold resistance to at least ' + AUX.num(Vpk / lim, 3) + ' Ω, or use a series resistor with a bypass relay.'));
    if (p.ntcJ == null || !isFinite(p.ntcJ) || p.ntcJ <= 0) checks.push(AUX.check('warn', 'emi.ntcj', 'Limiter energy rating not entered; it must exceed ' + AUX.num(E, 3) + ' J per start.', 'Enter the limiter energy rating from its datasheet.'));
    else checks.push(AUX.check(E > p.ntcJ ? 'bad' : (E > 0.7 * p.ntcJ ? 'warn' : 'ok'), 'emi.ntcj', 'Limiter energy per start ' + AUX.num(E, 3) + ' J against a rating of ' + p.ntcJ + ' J (derated to 70%).', 'Choose a limiter with a higher energy rating or a lower bulk capacitance.'));
    const Pntc = p.bypass ? p.relayW : p.Iline * p.Iline * p.ntcHot;
    if (!p.bypass) checks.push(AUX.check('warn', 'emi.bypass', 'Without a bypass relay the limiter dissipates ' + AUX.num(Pntc, 3) + ' W continuously.', 'Add a bypass relay or triac across the limiter.'));
    if (p.movA == null || !isFinite(p.movA)) checks.push(AUX.check('warn', 'emi.mova', 'Varistor surge-current rating not entered; a ' + p.surge_kV + ' kV line-to-line surge through a 2 Ω source is about ' + AUX.num(p.surge_kV * 1000 / 2, 3) + ' A.', 'Enter the varistor surge rating from its datasheet (confirm the surge level the product has to meet).'));
    else checks.push(AUX.check(p.movA < p.surge_kV * 500 ? 'bad' : 'ok', 'emi.mova', 'Varistor surge rating ' + p.movA + ' A against ' + AUX.num(p.surge_kV * 500, 3) + ' A.', 'Choose a larger varistor.'));
    checks.push(AUX.check(p.movVac >= 1.15 * p.Vac_max ? 'ok' : 'bad', 'emi.movv', 'Varistor continuous rating ' + p.movVac + ' V ac against ' + AUX.num(1.15 * p.Vac_max, 4) + ' V needed (115% of the highest mains).', 'Choose a varistor with a continuous rating of at least ' + AUX.num(1.15 * p.Vac_max, 4) + ' V ac.'));
    if (p.movClamp == null || p.downV == null) checks.push(AUX.check('warn', 'emi.clamp', 'Varistor clamp voltage or the voltage rating of the parts behind it is not entered.', 'Enter both and the workbench will compare them.'));
    else if (p.movClamp < 2.2 * p.movVac) checks.push(AUX.check('bad', 'emi.clamp', 'Clamp voltage ' + p.movClamp + ' V is not credible for a ' + p.movVac + ' V ac varistor: metal-oxide varistors clamp at about 2.5 to 2.7 times their ac rating at their rated surge current (about ' + AUX.num(2.6 * p.movVac, 3) + ' V here), well above 80% of the ' + p.downV + ' V downstream rating (' + AUX.num(0.8 * p.downV, 3) + ' V).', 'Enter the clamping voltage from the varistor datasheet at the surge current (8/20 µs). If it is above ' + AUX.num(0.8 * p.downV, 3) + ' V, raise the voltage rating of the parts behind it, or add a second clamp stage after the filter choke (a lower-voltage varistor or a TVS on the bus).'));
    else checks.push(AUX.check(p.movClamp > 0.8 * p.downV ? 'bad' : 'ok', 'emi.clamp', 'Clamp voltage ' + p.movClamp + ' V against 80% of the ' + p.downV + ' V downstream rating.', 'Choose a lower-clamping varistor or higher-rated downstream parts.'));
    const br = p.Iline / (0.8 * p.breaker_A);
    checks.push(AUX.check(br > 1 ? 'bad' : (br > 0.95 ? 'warn' : 'ok'), 'emi.line', 'Line current ' + AUX.num(p.Iline, 3) + ' A at the lowest mains against 80% of a ' + p.breaker_A + ' A supply (' + AUX.num(0.8 * p.breaker_A, 3) + ' A).', 'Plan for a higher-rated supply, derate the power at low mains, or raise the minimum mains voltage.'));
    const Pf = p.Iline * p.Iline * p.dcr_mohm / 1000 + Pntc + p.Vac_max * p.Vac_max / Rd;
    return { outputs: { fc: fc, rows: rows, worst: worst, I1: I1, dIpp: dIpp, leak: leak, RdisMax: RdisMax, Iinr: Iinr, E: E, Ploss: Pf, Pntc: Pntc, CxTot: CxTot }, checks: checks, notes: [] };
  }
  AUX.register({ id: 'emi', title: 'Mains input filter', status: AUX.STATUS.draft, validity: 'Differential-mode estimate from the PFC ripple against the average limit; common mode not predicted', defaults: defaults, solve: solve, limitAvg: limitAvg });
})(typeof window !== 'undefined' ? window : globalThis);
