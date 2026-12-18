/* Requirements superset. Each product uses its own instance of the shared supply, so the design
   target is the per-rail envelope (maximum over the three applications), not the sum.
   Nothing is pre-filled: a blank load is "not entered". With no load data at all the module uses the
   30 W placeholder from the requirements document and says so. */
(function (root) {
  'use strict';
  const AUX = root.AUX;
  const ALL = [
    { id: 'srm', name: 'SRM drive board', owner: 'Sharat' },
    { id: 'psu', name: '5.5 kW server PSU', owner: 'Aman' },
    { id: 'ind', name: '2 kW induction heater', owner: 'Vaidahi' }
  ];
  // main rail first: the flyback output. The others are post-regulated from it.
  const RAILS = [
    { id: 'v18', name: '+18 V gate-drive bus', V: 18, main: true },
    { id: 'v12', name: '+12 V', V: 12 },
    { id: 'v5', name: '+5 V', V: 5 },
    { id: 'v33', name: '+3.3 V logic', V: 3.3 }
  ];
  const defaults = {
    placeholderW: 30, marginPct: 30, buckEta: 0.85,
    reg: { v12: 'buck', v5: 'buck', v33: 'ldo' },
    loads: { srm: {}, psu: {}, ind: {} } // mA per rail, undefined = not entered
  };
  // Typical per-rail loads for similar applications, in mA. ENGINEERING ESTIMATES from the kind of parts each board uses,
  // not datasheet readings and not measurements: they are there to catch order-of-magnitude slips and to prompt the right question.
  const HINTS = {
    srm: {
      v18: { lo: 100, hi: 300, basis: 'Six phase-leg gate drivers and their isolated bias: driver quiescent current dominates (about 10 to 40 mA per driver); gate charge at 10 to 30 kHz adds only a few mA per switch.' },
      v12: { lo: 0, hi: 300, basis: 'Cooling fan or relay if fitted; zero if the board has neither.' },
      v5: { lo: 100, hi: 250, basis: 'Current-sense amplifiers, comparators, CAN transceiver (tens of mA when transmitting) and the rotor-position sensors (Hall or encoder).' },
      v33: { lo: 100, hi: 250, basis: 'A 32-bit MCU near full clock (about 100 to 200 mA for an XMC4800-class part with peripherals) plus logic.' }
    },
    psu: {
      v18: { lo: 150, hi: 400, basis: 'Around ten to twelve gate drivers (interleaved totem-pole PFC, full-bridge LLC, synchronous rectifier) at about 19.5 V bias as in the reference design.' },
      v12: { lo: 1000, hi: 3000, basis: 'System fans. For a 5 kW class supply the fans can draw 12 to 36 W: the largest single uncertainty in the whole supply. Check whether the fans stay on this supply at all.' },
      v5: { lo: 100, hi: 300, basis: 'Digital isolators, sense and monitoring circuits, PMBus or communication interface.' },
      v33: { lo: 100, hi: 300, basis: 'DSP or MCU running the PFC and LLC control loops, plus logic.' }
    },
    ind: {
      v18: { lo: 30, hi: 100, basis: 'Two half-bridge gate drivers.' },
      v12: { lo: 200, hi: 1000, basis: 'Cooling fan or water-pump for a 2 kW heater; zero if cooled separately.' },
      v5: { lo: 50, hi: 150, basis: 'Sensing, temperature or pan detection, display.' },
      v33: { lo: 50, hi: 150, basis: 'Small MCU and logic.' }
    }
  };
  function solve(inp0) {
    const inp = inp0, APPS = (inp0.apps && inp0.apps.length) ? ALL.filter(a => inp0.apps.indexOf(a.id) >= 0) : ALL;
    const checks = [], rows = [], perApp = {};
    const mainV = RAILS[0].V;
    const envelope = {};
    for (const r of RAILS) {
      let mx = null, who = null, missing = [];
      for (const a of APPS) {
        const v = inp.loads && inp.loads[a.id] ? inp.loads[a.id][r.id] : undefined;
        if (v == null || v === '' || !isFinite(+v)) { missing.push(a.id); continue; }
        if (mx == null || +v > mx) { mx = +v; who = a.id; }
      }
      envelope[r.id] = { mA: mx, by: who, missing: missing };
    }
    // regulator input power per rail, referred to the main rail
    let Pmain = 0, Pdirect = 0, Pdown = 0, anyData = false;
    for (const r of RAILS) {
      const e = envelope[r.id];
      if (e.mA == null) { rows.push({ rail: r, I: null, Pout: null, Pin: null, eta: null, by: null }); continue; }
      anyData = true;
      const I = e.mA / 1000, Pout = r.V * I;
      let eta = 1, Pin = Pout;
      if (!r.main) {
        const t = inp.reg[r.id] || 'buck';
        eta = t === 'ldo' ? r.V / mainV : inp.buckEta;
        Pin = Pout / eta;
        Pdown += Pin;
      } else Pdirect += Pout;
      rows.push({ rail: r, I: I, Pout: Pout, Pin: Pin, eta: eta, by: e.by, reg: r.main ? 'flyback' : (inp.reg[r.id] || 'buck') });
    }
    for (const a of APPS) {
      let P = 0, n = 0;
      for (const r of RAILS) {
        const v = inp.loads && inp.loads[a.id] ? inp.loads[a.id][r.id] : undefined;
        if (v == null || v === '' || !isFinite(+v)) continue;
        n++;
        const I = +v / 1000;
        if (r.main) P += r.V * I; else P += r.V * I / ((inp.reg[r.id] || 'buck') === 'ldo' ? r.V / mainV : inp.buckEta);
      }
      perApp[a.id] = { P: n ? P : null, n: n };
    }
    let Pnet, placeholder = false;
    if (anyData) { Pnet = Pdirect + Pdown; }
    else {
      // With one application selected and the placeholder left at the document's 30 W, use the middle of that application's typical rail loads.
      let mid = null;
      if (APPS.length === 1 && HINTS[APPS[0].id] && inp.placeholderW === 30) {
        const H = HINTS[APPS[0].id]; let P = 0, ok = true;
        RAILS.forEach(r => { const h = H[r.id]; if (!h) { ok = false; return; } const I = (h.lo + h.hi) / 2 / 1000; P += r.main ? r.V * I : r.V * I / ((inp.reg[r.id] || 'buck') === 'ldo' ? r.V / mainV : inp.buckEta); });
        if (ok) mid = P;
      }
      Pnet = mid != null ? mid : inp.placeholderW; placeholder = true;
      checks.push(AUX.check('warn', 'req.placeholder', mid != null ? 'No loads entered: using ' + AUX.num(mid, 3) + ' W, the middle of the typical rail loads shown for this application. Enter measured rail currents.' : 'No loads entered: using the ' + inp.placeholderW + ' W placeholder from the requirements document. Enter measured rail currents.'));
    }
    const Ptarget = Pnet * (1 + inp.marginPct / 100);
    const incomplete = APPS.filter(a => perApp[a.id].n < RAILS.length);
    if (anyData && incomplete.length) checks.push(AUX.check('warn', 'req.incomplete', 'Loads missing for: ' + incomplete.map(a => a.name + ' (' + a.owner + ')').join(', ') + '. The envelope covers only what has been entered.'));
    return { outputs: { rows: rows, perApp: perApp, envelope: envelope, Pnet: Pnet, Ptarget: Ptarget, mainV: mainV, placeholder: placeholder, Imain: Ptarget / mainV }, checks: checks, notes: [] };
  }
  AUX.register({ id: 'requirements', title: 'Requirements superset', status: AUX.STATUS.draft, validity: 'Envelope of entered loads; regulator efficiencies are inputs.', APPS: ALL, RAILS: RAILS, HINTS: HINTS, defaults: defaults, solve: solve });
})(typeof window !== 'undefined' ? window : globalThis);
