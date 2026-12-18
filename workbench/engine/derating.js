/* Derating checker. Each row compares an applied stress with a rating and a derating limit.
   A blank rating is "not entered", never a pass. */
(function (root) {
  'use strict';
  const AUX = root.AUX;
  const defaults = { limitV: 80, limitI: 80 };
  function evaluate(rows) {
    return rows.map(function (r) {
      const applied = r.applied, rating = r.rating, lim = r.limitPct;
      if (rating == null || rating === '' || !isFinite(+rating) || +rating <= 0) return Object.assign({}, r, { level: 'warn', ratio: null, msg: 'Rating not entered' });
      if (applied == null || !isFinite(+applied)) return Object.assign({}, r, { level: 'warn', ratio: null, msg: 'No applied value' });
      const ratio = +applied / +rating * 100;
      return Object.assign({}, r, { ratio: ratio, level: ratio > lim ? 'bad' : (ratio > lim - 5 ? 'warn' : 'ok'), msg: ratio > lim ? 'Exceeds the ' + lim + '% limit' : (ratio > lim - 5 ? 'Within 5 points of the limit' : 'OK') });
    });
  }
  // rows tied to the flyback result; ratings come from the study, not from here
  function autoRows(fb, p, d) {
    const o = fb.outputs;
    return [
      { key: 'q1vds', ref: 'Q1', desc: 'Primary switch, drain-source peak', unit: 'V', applied: o.Vds_pk, ratingKey: 'q1vds', limitPct: d.limitV },
      { key: 'd1piv', ref: 'D1', desc: 'Secondary rectifier, reverse voltage', unit: 'V', applied: o.PIV, ratingKey: 'd1piv', limitPct: d.limitV },
      { key: 'c3v', ref: 'C3', desc: '18 V bulk capacitor, voltage', unit: 'V', applied: p.Vo, ratingKey: 'c3v', limitPct: d.limitV },
      { key: 'q1ipk', ref: 'Q1', desc: 'Primary switch, peak current', unit: 'A', applied: o.ops[0].Ipk, ratingKey: 'q1ipk', limitPct: d.limitI },
      { key: 'd1ipk', ref: 'D1', desc: 'Secondary rectifier, peak current', unit: 'A', applied: o.ops[0].Isec_pk, ratingKey: 'd1ipk', limitPct: d.limitI }
    ];
  }
  AUX.register({ id: 'derating', title: 'Derating checker', status: AUX.STATUS.draft, validity: 'Voltage and current only; thermal derating not included', defaults: defaults, evaluate: evaluate, autoRows: autoRows });
})(typeof window !== 'undefined' ? window : globalThis);
