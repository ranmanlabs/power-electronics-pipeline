/* Aux supply workbench: core. Module contract, status levels, helpers.
   A module is { id, title, status, validity, solve(inputs) -> { outputs, checks, notes } }.
   Backends (analytic here; OpenMagnetics via file hand-off) are swappable behind that contract. */
(function (root) {
  'use strict';
  const AUX = root.AUX = root.AUX || {};
  AUX.STATUS = { draft: 'Draft', ref: 'Reference-validated', bench: 'Bench-validated' };
  AUX.modules = {};
  AUX.register = function (mod) { AUX.modules[mod.id] = mod; return mod; };
  AUX.check = function (level, id, msg, fix) { return { level: level, id: id, msg: msg, fix: fix || null }; };
  AUX.worst = function (checks) {
    let w = 'ok';
    for (const c of checks) { if (c.level === 'bad') return 'bad'; if (c.level === 'warn') w = 'warn'; }
    return w;
  };
  const SI = [[1e9, 'G'], [1e6, 'M'], [1e3, 'k'], [1, ''], [1e-3, 'm'], [1e-6, 'µ'], [1e-9, 'n'], [1e-12, 'p']];
  AUX.si = function (x, unit, digits) {
    if (x == null || !isFinite(x)) return '–';
    if (x === 0) return '0 ' + (unit || '');
    const a = Math.abs(x); let p = SI[SI.length - 1];
    for (const s of SI) { if (a >= s[0] * 0.9995) { p = s; break; } }
    const v = x / p[0], d = digits == null ? 3 : digits;
    return Number(v.toPrecision(d)).toString() + ' ' + p[1] + (unit || '');
  };
  AUX.num = function (x, d) { return x == null || !isFinite(x) ? '–' : Number(x.toPrecision(d == null ? 4 : d)).toString(); };
  AUX.clone = function (o) { return JSON.parse(JSON.stringify(o)); };
  // seeded generator so Monte Carlo runs repeat
  AUX.rng = function (seed) {
    let a = seed >>> 0;
    return function () { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  };
  AUX.pct = function (sorted, p) {
    if (!sorted.length) return NaN;
    const i = (sorted.length - 1) * p, lo = Math.floor(i), hi = Math.ceil(i);
    return sorted[lo] + (sorted[hi] - sorted[lo]) * (i - lo);
  };
})(typeof window !== 'undefined' ? window : globalThis);
