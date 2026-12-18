/* Monte Carlo over tolerances for the sized flyback: does it stay in DCM, how large do the peak current and
   switch voltage get. Uniform distributions between the stated limits; seeded so runs repeat. */
(function (root) {
  'use strict';
  const AUX = root.AUX;
  const defaults = { N: 5000, seed: 1, tolL: 10, tolF: 5, tolV: 5, tolE: 5, loadMin: 10 };
  function hist(vals, lo, hi, bins) {
    const h = new Array(bins).fill(0);
    for (const v of vals) { let k = Math.floor((v - lo) / (hi - lo) * bins); if (k < 0) k = 0; if (k >= bins) k = bins - 1; h[k]++; }
    return h;
  }
  function run(p, mc) {
    const fb = AUX.modules.flyback, base = fb.solve(p).outputs, Lp0 = base.Lp, n = base.n, Vr0 = base.Vr;
    const rnd = AUX.rng(mc.seed), N = mc.N, f0 = p.fsw * 1e3;
    const sym = (t) => 1 + t / 100 * (2 * rnd() - 1);
    const Ipk = [], sumDD = [], Vds = [], D = [];
    let ccm = 0;
    for (let i = 0; i < N; i++) {
      const Lp = Lp0 * sym(mc.tolL), f = f0 * sym(mc.tolF), Vr = Vr0 * sym(mc.tolV);
      const Vin = p.Vin_min + rnd() * (p.Vin_max - p.Vin_min);
      const load = mc.loadMin / 100 + rnd() * (1 - mc.loadMin / 100);
      const Pin = load * p.Pout / (p.eta * sym(mc.tolE));
      const ip = Math.sqrt(2 * Pin / (Lp * f)), d = ip * Lp * f / Vin, d2 = ip * Lp * f / Vr;
      Ipk.push(ip); D.push(d); sumDD.push(d + d2); Vds.push(Vin + p.clampFactor * Vr);
      if (d + d2 > 1) ccm++;
    }
    const sorted = a => a.slice().sort((x, y) => x - y);
    const sI = sorted(Ipk), sS = sorted(sumDD), sV = sorted(Vds), sD = sorted(D);
    // deterministic worst corner for D + D2: high Lp, high f, full load, low Vin, low Vr, low efficiency
    const Lc = Lp0 * (1 + mc.tolL / 100), fc = f0 * (1 + mc.tolF / 100), Vrc = Vr0 * (1 - mc.tolV / 100);
    const Pc = p.Pout / (p.eta * (1 - mc.tolE / 100)), ipc = Math.sqrt(2 * Pc / (Lc * fc));
    const corner = ipc * Lc * fc / p.Vin_min + ipc * Lc * fc / Vrc;
    const Imax = sI[sI.length - 1];
    return {
      N: N, pCCM: ccm / N, cornerSum: corner,
      Ipk: { p1: AUX.pct(sI, 0.01), p50: AUX.pct(sI, 0.5), p99: AUX.pct(sI, 0.99), max: Imax },
      sum: { p50: AUX.pct(sS, 0.5), p99: AUX.pct(sS, 0.99), max: sS[sS.length - 1] },
      D: { p1: AUX.pct(sD, 0.01), p99: AUX.pct(sD, 0.99) },
      Vds: { p50: AUX.pct(sV, 0.5), p99: AUX.pct(sV, 0.99), max: sV[sV.length - 1] },
      histIpk: { lo: sI[0], hi: Imax, bins: hist(Ipk, sI[0], Imax, 24) },
      histSum: { lo: sS[0], hi: Math.max(1.05, sS[sS.length - 1]), bins: hist(sumDD, sS[0], Math.max(1.05, sS[sS.length - 1]), 24) },
      Lp0: Lp0, n: n
    };
  }
  AUX.register({ id: 'montecarlo', title: 'Tolerance Monte Carlo', status: AUX.STATUS.draft, validity: 'Uniform tolerances, fixed-frequency DCM model', defaults: defaults, run: run });
})(typeof window !== 'undefined' ? window : globalThis);
