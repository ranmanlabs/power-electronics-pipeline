/* Aux supply workbench: page logic. Forms are built once; only result areas are redrawn, so typing never loses focus. */
(function () {
  'use strict';
  const AUX = window.AUX, M = AUX.modules;
  const $ = (s, r) => (r || document).querySelector(s);
  const el = (tag, attrs, kids) => {
    const e = document.createElement(tag);
    for (const k in (attrs || {})) { if (k === 'class') e.className = attrs[k]; else if (k === 'text') e.textContent = attrs[k]; else if (k === 'html') e.innerHTML = attrs[k]; else e.setAttribute(k, attrs[k]); }
    (kids || []).forEach(c => e.appendChild(typeof c === 'string' ? document.createTextNode(c) : c));
    return e;
  };
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const fmt = AUX.num, si = AUX.si;

  // Brings the bundled workbench data into an srm state that has none (a new state, or one saved before the import existed).
  function withBundle(srm, sys) {
    if (srm.wb) return srm; const pre = M.srmimport && M.srmimport.preload(); if (!pre) return srm;
    Object.assign(srm, pre.set, { wb: pre.wb, wbSet: pre.wbSet, wbReport: pre.wbReport });
    if (sys && sys.app === 'srm' && sys.outputs && sys.outputs[0] && pre.wb.m && pre.wb.Nr) sys.outputs[0].name = 'Motor, ' + (pre.wb.Ns ? pre.wb.Ns + '/' + pre.wb.Nr + ' ' : '') + pre.wb.m + '-phase SRM, fan load, at ' + srm.rpm + ' rpm';
    return srm;
  }
  function fresh() {
    return {
      name: 'Induction heater, first run',
      sys: M.system.sysDefaults('ind'),
      hbres: AUX.clone(M.hbres.defaults),
      srm: withBundle(AUX.clone(M.srmleg.defaults), null),
      srmc: AUX.clone(M.control.srm.defaults),
      emi: AUX.clone(M.emi.defaults),
      ctl: Object.assign(AUX.clone(M.control.defaults), { utensils: AUX.clone(M.control.UTENSILS) }),
      notes: { io: null, disc: {}, fw: {} },
      pfc: { fsw: 65, phases: 2, rippleRatio: 30, Cbulk_mF: 3.4, tolC: 20, ripple_V: 20, Vhold_min: 300, VdsRating: 650, derate: 80, overshoot: 5 },
      req: AUX.clone(M.requirements.defaults),
      useReq: true,
      flyback: AUX.clone(M.flyback.defaults),
      mc: AUX.clone(M.montecarlo.defaults),
      der: Object.assign(AUX.clone(M.derating.defaults), { ratings: { q1vds: 1200, c3v: 100 } }),
      om: null, sweep: { lo: 50, hi: 200 },
      mech: AUX.clone(M.mech.defaults)
    };
  }
  let S = fresh(), E = null;
  const get = (o, p) => p.split('.').reduce((a, k) => (a == null ? a : a[k]), o);
  const set = (o, p, v) => { const ks = p.split('.'); const last = ks.pop(); const t = ks.reduce((a, k) => (a[k] == null ? (a[k] = {}) : a[k]), o); t[last] = v; };
  const reqIn = () => Object.assign({}, S.req, { apps: [S.sys.app] });
  const STAT = { pass: 'pass', check: 'check', fail: 'fail' };
  const LV = { ok: 'pass', warn: 'check', bad: 'fail' };
  // ---- form helpers
  const redraws = [];
  function input(path, label, unit, opts) {
    opts = opts || {};
    const id = (opts.prefix || 'f-') + path.replace(/\./g, '-');
    const v = get(S, path);
    const inp = el('input', { id: id, type: 'number', step: opts.step || 'any', inputmode: 'decimal' });
    inp.value = v == null ? '' : v;
    if (opts.ph) inp.placeholder = opts.ph;
    inp.addEventListener('input', () => { const x = inp.value === '' ? undefined : parseFloat(inp.value); set(S, path, isFinite(x) ? x : undefined); update(); });
    return el('label', { class: 'fld', for: id }, [el('span', { text: label }), el('span', { class: 'iw' }, [inp, el('i', { text: unit || '' })])]);
  }
  function badge(level, text) { return '<span class="b ' + level + '">' + esc(text) + '</span>'; }
  function checksHtml(cs) { return cs.map(c => '<li class="' + c.level + '">' + esc(c.msg) + (c.fix && c.level !== 'ok' ? '<div class="fix"><b>To reach pass:</b> ' + esc(c.fix) + '</div>' : '') + '</li>').join(''); }
  function statusBadge(st) { return '<span class="st ' + (st === AUX.STATUS.draft ? 'draft' : 'ok') + '">' + esc(st) + '</span>'; }
  function kv(rows) { return '<table class="kv">' + rows.map(r => '<tr><th>' + esc(r[0]) + '</th><td>' + r[1] + '</td><td class="u">' + (r[2] || '') + '</td></tr>').join('') + '</table>'; }

  // ---- charts (inline SVG)
  function bars(h, xlabel, lo, hi, mark, fmtx) {
    const W = 360, H = 120, n = h.length, m = Math.max.apply(null, h) || 1, bw = (W - 20) / n;
    let s = '<svg viewBox="0 0 ' + W + ' ' + (H + 26) + '" role="img" aria-label="' + esc(xlabel) + '">';
    h.forEach((c, i) => { const bh = c / m * H; s += '<rect x="' + (10 + i * bw) + '" y="' + (H - bh) + '" width="' + (bw - 1) + '" height="' + bh + '" fill="var(--acc)"/>'; });
    s += '<line x1="10" x2="' + (W - 10) + '" y1="' + H + '" y2="' + H + '" stroke="var(--mut)"/>';
    if (mark != null && mark >= lo && mark <= hi) { const x = 10 + (mark - lo) / (hi - lo) * (W - 20); s += '<line x1="' + x + '" x2="' + x + '" y1="0" y2="' + H + '" stroke="var(--bad)" stroke-dasharray="4 3"/><text x="' + (x + 3) + '" y="10" font-size="10" fill="var(--bad)">limit</text>'; }
    s += '<text x="10" y="' + (H + 14) + '" font-size="10" fill="var(--mut)">' + fmtx(lo) + '</text><text x="' + (W - 10) + '" y="' + (H + 14) + '" font-size="10" text-anchor="end" fill="var(--mut)">' + fmtx(hi) + '</text>';
    s += '<text x="' + (W / 2) + '" y="' + (H + 24) + '" font-size="10" text-anchor="middle" fill="var(--mut)">' + esc(xlabel) + '</text></svg>';
    return s;
  }
  function lineChart(pts, xl, yl, series) {
    const W = 360, H = 150, P = 34, xs = pts.map(p => p.x), xmin = Math.min.apply(null, xs), xmax = Math.max.apply(null, xs);
    let s = '<svg viewBox="0 0 ' + W + ' ' + (H + 28) + '" role="img" aria-label="' + esc(yl) + ' against ' + esc(xl) + '">';
    series.forEach((se, k) => {
      const ys = pts.map(p => p[se.key]), ymax = Math.max.apply(null, ys) * 1.1 || 1;
      const d = pts.map((p, i) => (i ? 'L' : 'M') + (P + (p.x - xmin) / (xmax - xmin || 1) * (W - P - 8)) + ' ' + (H - p[se.key] / ymax * (H - 10))).join(' ');
      s += '<path d="' + d + '" fill="none" stroke="' + se.color + '" stroke-width="2"/>';
      s += '<text x="' + (P + 4) + '" y="' + (12 + k * 12) + '" font-size="10" fill="' + se.color + '">' + esc(se.label) + ' (max ' + esc(se.fmt(Math.max.apply(null, ys))) + ')</text>';
    });
    s += '<line x1="' + P + '" x2="' + (W - 8) + '" y1="' + H + '" y2="' + H + '" stroke="var(--mut)"/>';
    s += '<text x="' + P + '" y="' + (H + 14) + '" font-size="10" fill="var(--mut)">' + xmin + '</text><text x="' + (W - 8) + '" y="' + (H + 14) + '" font-size="10" text-anchor="end" fill="var(--mut)">' + xmax + '</text><text x="' + (W / 2) + '" y="' + (H + 25) + '" font-size="10" text-anchor="middle" fill="var(--mut)">' + esc(xl) + '</text></svg>';
    return s;
  }

  // ---- shared pieces for block sections
  function toDoHtml(items) {
    if (!items.length) return '<p class="note">Nothing outstanding: every check in this section passes.</p>';
    return '<ol class="todo">' + items.map(t => '<li class="' + t.level + '"><span class="b ' + t.level + '">' + (t.level === 'bad' ? 'fail' : 'check') + '</span> ' + (t.block ? '<button type="button" class="lnk" data-go="' + t.block + '">' + esc(t.blockTitle) + '</button> ' : '') + esc(t.msg) + (t.fix ? '<div class="fix"><b>To reach pass:</b> ' + esc(t.fix) + '</div>' : '') + '</li>').join('') + '</ol>';
  }
  function bindGo(root) { root.querySelectorAll('[data-go]').forEach(b => { if (!b._go) { b._go = 1; b.addEventListener('click', () => showView(b.dataset.go)); } }); }
  function head(b, extra) {
    return '<div class="bh"><h2>' + esc(b.title) + '</h2>' + badge(LV[AUX.worst(b.checks)], b.status) + (b.model ? ' ' + statusBadge(b.model.status) + ' <span class="tag">model status</span>' : ' <span class="b warn">not built</span>') + '</div><p class="note">' + esc(b.summary || '') + '</p>' + (extra || '');
  }
  function blockToDo(b) { return b.checks.filter(c => c.level !== 'ok').map(c => ({ level: c.level, msg: c.msg, fix: c.fix })); }

  // ---- System view
  function buildSystem() {
    const p = $('#v-system'); p.innerHTML = '';
    p.appendChild(el('p', { class: 'lead', text: 'Work one application at a time, in the order shown: everything is checked for the application selected here only, never across applications. Describe it with its input and outputs. The workbench configures the sub-systems that the application needs, draws them as a block diagram, and rolls every block\'s checks up into pass, check or fail, each with what has to change to reach pass. Template values are proposals to confirm, not data.' }));
    p.appendChild(el('h3', { text: 'Application' }));
    const row = el('div', { class: 'row' });
    const lab = el('label', { class: 'fld' }, [el('span', { text: 'Application' })]);
    const sel = el('select', { id: 'f-app', 'aria-label': 'Application' });
    Object.keys(M.system.TEMPLATES).forEach((k, i) => sel.appendChild(el('option', { value: k, text: (i + 1) + '. ' + M.system.TEMPLATES[k].name + ' (' + M.system.TEMPLATES[k].owner + ')' })));
    sel.value = S.sys.app;
    sel.addEventListener('change', () => { S.sys = M.system.sysDefaults(sel.value); S.useReq = true; S.om = null; rebuild(); });
    lab.appendChild(sel); row.appendChild(lab); p.appendChild(row);
    p.appendChild(el('h3', { text: 'Input' }));
    const ir = el('div', { class: 'row', id: 'sys-src' }); p.appendChild(ir);
    if (S.sys.src.type === 'ac') { ir.appendChild(input('sys.src.Vmin', 'Mains minimum', 'V rms')); ir.appendChild(input('sys.src.Vmax', 'Mains maximum', 'V rms')); ir.appendChild(input('sys.src.f', 'Line frequency', 'Hz')); }
    else if (S.sys.src.type === 'dc') { ir.appendChild(input('sys.src.Vmin', 'DC minimum', 'V')); ir.appendChild(input('sys.src.Vmax', 'DC maximum', 'V')); ir.appendChild(el('p', { class: 'note', text: '800 V nominal with 900 V peak was assumed earlier; 700 V minimum is a placeholder.' })); }
    else ir.appendChild(el('p', { class: 'note', text: 'Fed from the 400 V DC link (range below).' }));
    p.appendChild(el('h3', { text: 'Outputs' }));
    p.appendChild(el('div', { id: 'sys-out' })); buildOutputs();
    p.appendChild(el('h3', { text: 'Targets and assumptions' }));
    const tr = el('div', { class: 'row' });
    [['sys.effTarget', 'Overall efficiency target (placeholder)', '(0 to 1)'], ['sys.holdMs', 'Hold-up time', 'ms'], ['sys.ambient', 'Ambient', '°C'], ['sys.link.Vnom', 'DC link nominal', 'V'], ['sys.link.Vmin', 'DC link minimum', 'V'], ['sys.link.Vmax', 'DC link maximum', 'V'], ['sys.est.emi', 'Input filter efficiency (placeholder)', '(0 to 1)'], ['sys.est.pfc', 'PFC efficiency (placeholder)', '(0 to 1)'], ['sys.est.stage', 'Power stage efficiency (placeholder)', '(0 to 1)']].forEach(f => tr.appendChild(input(f[0], f[1], f[2], { step: 'any' })));
    const es = el('label', { class: 'fld' }, [el('span', { text: 'Conducted EMC target' })]); const sl = el('select', { id: 'f-emc', 'aria-label': 'Conducted EMC target' }); ['Class A', 'Class B'].forEach(o => sl.appendChild(el('option', { value: o, text: o }))); sl.value = S.sys.emc; sl.addEventListener('change', () => { S.sys.emc = sl.value; update(); }); es.appendChild(sl); tr.appendChild(es);
    p.appendChild(tr);
    p.appendChild(el('h3', { text: 'Configured system' }));
    p.appendChild(el('div', { id: 'o-diagram' }));
    p.appendChild(el('div', { id: 'o-sysmeta' }));
    p.appendChild(el('h3', { text: 'What has to change to reach pass' }));
    p.appendChild(el('div', { id: 'o-todo' }));
    p.appendChild(el('h3', { text: 'Where the losses are' }));
    p.appendChild(el('div', { id: 'o-loss' }));
  }
  function buildOutputs() {
    const box = $('#sys-out'); box.innerHTML = '';
    if (S.sys.app === 'aux') { box.appendChild(el('p', { class: 'note', text: 'The outputs of the auxiliary supply are its rails, entered on the Auxiliary supply tab (Loads).' })); return; }
    const t = el('table', { class: 'grid' }); t.appendChild(el('tr', {}, ['Name', 'Defined by', 'Voltage', 'Current', 'Power', ''].map(h => el('th', { text: h }))));
    S.sys.outputs.forEach((o, i) => {
      const tr = el('tr'); const nm = el('input', { type: 'text', 'aria-label': 'Output name', class: 'nm' }); nm.value = o.name; nm.addEventListener('input', () => { o.name = nm.value; update(); });
      tr.appendChild(el('td', {}, [nm]));
      const ks = el('select', { 'aria-label': 'Defined by' }); [['VI', 'voltage and current'], ['P', 'power']].forEach(k => ks.appendChild(el('option', { value: k[0], text: k[1] }))); ks.value = o.kind; ks.addEventListener('change', () => { o.kind = ks.value; buildOutputs(); update(); });
      tr.appendChild(el('td', {}, [ks]));
      const cell = (path, on, unit) => { const td = el('td'); if (on) td.appendChild(input(path, '', unit)); return td; };
      tr.appendChild(cell('sys.outputs.' + i + '.V', o.kind === 'VI', 'V')); tr.appendChild(cell('sys.outputs.' + i + '.I', o.kind === 'VI', 'A')); tr.appendChild(cell('sys.outputs.' + i + '.P', o.kind === 'P', 'W'));
      const rm = el('button', { type: 'button', text: 'Remove', 'aria-label': 'Remove output' }); rm.addEventListener('click', () => { S.sys.outputs.splice(i, 1); buildOutputs(); update(); }); tr.appendChild(el('td', {}, [rm]));
      t.appendChild(tr);
    });
    box.appendChild(t);
    const add = el('button', { type: 'button', text: 'Add output' }); add.addEventListener('click', () => { S.sys.outputs.push({ name: 'Output', kind: 'P', P: 100 }); buildOutputs(); update(); }); box.appendChild(add);
  }
  function wrap(text, n) { const w = text.split(' '), out = []; let cur = ''; w.forEach(x => { if ((cur + ' ' + x).trim().length > n) { out.push(cur); cur = x; } else cur = (cur + ' ' + x).trim(); }); if (cur) out.push(cur); return out.slice(0, 3); }
  function diagram(e) {
    const sys = S.sys, NW = 140, GAP = 40, Y = 54, NH = 70, byId = {}; e.blocks.forEach(b => byId[b.id] = b);
    const srcLab = sys.src.type === 'ac' ? ['Mains', sys.src.Vmin + ' to ' + sys.src.Vmax + ' V ac'] : sys.src.type === 'dc' ? ['DC input', sys.src.Vmin + ' to ' + sys.src.Vmax + ' V'] : ['DC link', sys.link.Vmin + ' to ' + sys.link.Vmax + ' V'];
    const row = [{ id: 'system', title: srcLab[0], sub: srcLab[1], io: true }];
    ['emi', 'pfc', 'stage'].forEach(k => { if (byId[k]) row.push({ id: k, b: byId[k] }); });
    if (sys.app === 'aux') row.push({ id: 'aux', b: byId.aux });
    const outLab = sys.app === 'aux' ? ['Rails', '18 / 12 / 5 / 3.3 V'] : [S.sys.outputs.length === 1 ? S.sys.outputs[0].name.replace(/ \(.*\)/, '') : 'Outputs', AUX.num(e.Pout, 4) + ' W'];
    row.push({ id: 'system', title: outLab[0], sub: outLab[1], io: true, out: true });
    const W = 30 + row.length * NW + (row.length - 1) * GAP, H = sys.app === 'aux' ? 150 : 250;
    const xs = row.map((_, i) => 15 + i * (NW + GAP));
    const col = s => s === 'pass' ? ['var(--okw)', 'var(--ok)'] : s === 'fail' ? ['var(--badw)', 'var(--bad)'] : ['var(--warnw)', 'var(--warn)'];
    let svg = '<svg viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="Block diagram of the configured system"><defs><marker id="ar" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L8 4L0 8z" fill="var(--mut)"/></marker></defs>';
    const edgeLab = [];
    row.forEach((n, i) => { if (i === 0) return; let l = ''; const prev = row[i - 1];
      if (prev.id === 'system' && !prev.out) l = sys.src.type === 'ac' ? 'ac' : (sys.src.type === 'dc' ? 'dc' : ''); else if (prev.id === 'emi') l = sys.src.type === 'ac' ? 'ac' : 'dc'; else if (prev.id === 'pfc') l = sys.link.Vnom + ' V dc'; else if (prev.id === 'stage') l = (sys.app === 'dcdc' ? sys.link.Vnom + ' V dc' : ''); else if (prev.id === 'aux') l = 'rails';
      edgeLab[i] = l; });
    row.forEach((n, i) => { if (i === 0) return; const x1 = xs[i - 1] + NW, x2 = xs[i]; svg += '<line x1="' + x1 + '" y1="' + (Y + NH / 2) + '" x2="' + (x2 - 2) + '" y2="' + (Y + NH / 2) + '" stroke="var(--mut)" stroke-width="1.5" marker-end="url(#ar)"/>'; if (edgeLab[i]) svg += '<text x="' + ((x1 + x2) / 2) + '" y="' + (Y + NH / 2 - 6) + '" font-size="10" text-anchor="middle" fill="var(--mut)">' + esc(edgeLab[i]) + '</text>'; });
    const node = (x, y, n) => {
      const b = n.b, c = n.io ? ['var(--card)', 'var(--line)'] : col(b.status), lines = wrap(n.io ? n.title : b.title, 20);
      let g = '<g' + (n.io ? '' : ' class="nd" tabindex="0" role="button" data-go="' + n.id + '" aria-label="' + esc(b.title) + ', ' + b.status + '"') + '><rect x="' + x + '" y="' + y + '" width="' + NW + '" height="' + NH + '" rx="8" fill="' + c[0] + '" stroke="' + c[1] + '" stroke-width="1.5"/>';
      lines.forEach((l, k) => { g += '<text x="' + (x + NW / 2) + '" y="' + (y + 20 + k * 14) + '" font-size="12" font-weight="600" text-anchor="middle" fill="var(--fg)">' + esc(l) + '</text>'; });
      g += '<text x="' + (x + NW / 2) + '" y="' + (y + NH - 9) + '" font-size="11" text-anchor="middle" fill="' + (n.io ? 'var(--mut)' : c[1]) + '">' + esc(n.io ? n.sub : (b.status + (b.built ? '' : ', not built'))) + '</text></g>';
      return g;
    };
    row.forEach((n, i) => { svg += node(xs[i], Y, n); });
    if (sys.app !== 'aux') {
      const lk = sys.app === 'dcdc' ? row.length - 2 : row.findIndex(n => n.id === 'pfc'), ex = sys.app === 'dcdc' ? xs[lk] + NW + GAP / 2 : xs[lk] + NW + GAP / 2, ay = 160;
      const ax = Math.max(15, Math.min(W - NW - 15 - NW - GAP, ex - NW / 2));
      svg += '<line x1="' + ex + '" y1="' + (Y + NH / 2) + '" x2="' + ex + '" y2="' + (ay - 2) + '" stroke="var(--mut)" stroke-width="1.5" marker-end="url(#ar)" stroke-dasharray="4 3"/>';
      svg += '<circle cx="' + ex + '" cy="' + (Y + NH / 2) + '" r="3" fill="var(--mut)"/><text x="' + (ex + 6) + '" y="' + (ay - 10) + '" font-size="10" fill="var(--mut)">' + AUX.num(byId.aux.Pin, 3) + ' W</text>';
      svg += node(ax, ay, { id: 'aux', b: byId.aux });
      svg += '<line x1="' + (ax + NW) + '" y1="' + (ay + NH / 2) + '" x2="' + (ax + NW + GAP - 2) + '" y2="' + (ay + NH / 2) + '" stroke="var(--mut)" stroke-width="1.5" marker-end="url(#ar)"/>';
      svg += '<rect x="' + (ax + NW + GAP) + '" y="' + ay + '" width="' + NW + '" height="' + NH + '" rx="8" fill="var(--card)" stroke="var(--line)" stroke-width="1.5"/><text x="' + (ax + NW + GAP + NW / 2) + '" y="' + (ay + 26) + '" font-size="12" font-weight="600" text-anchor="middle" fill="var(--fg)">Rails</text><text x="' + (ax + NW + GAP + NW / 2) + '" y="' + (ay + 46) + '" font-size="11" text-anchor="middle" fill="var(--mut)">18 / 12 / 5 / 3.3 V</text>';
    }
    return svg + '</svg>';
  }
  function drawSystem() {
    const e = E, st = e.sysBlock;
    $('#o-diagram').innerHTML = diagram(e) + '<p class="note">Colour is the block\'s status (green pass, amber check, red fail), and the label says so in words. Select a block to open its section. Dashed arrow: power taken for the auxiliary supply.</p>';
    $('#o-sysmeta').innerHTML = st.checks.filter(c => c.level === 'ok').length ? '<ul class="checks">' + checksHtml(st.checks.filter(c => c.level === 'ok')) + '</ul>' : '';
    $('#o-todo').innerHTML = toDoHtml(e.todo);
    const tot = e.loss.reduce((s, l) => s + l.loss, 0) || 1;
    $('#o-loss').innerHTML = '<table class="data"><tr><th>Block</th><th>Loss</th><th>Share</th></tr>' + e.loss.map(l => '<tr><td>' + esc(l.title) + '</td><td>' + AUX.num(l.loss, 3) + ' W</td><td>' + AUX.num(l.loss / tot * 100, 3) + '%</td></tr>').join('') + '</table><p class="note">Losses use each block\'s efficiency, which is an estimate for every block without a model. The rows add up to the mains power minus the output power; the auxiliary loads are listed because their power is drawn from the mains but does not reach the output.</p>';
    bindGo($('#v-system'));
    $('#v-system').querySelectorAll('.nd').forEach(g => { if (!g._k) { g._k = 1; g.addEventListener('click', () => showView(g.dataset.go)); g.addEventListener('keydown', ev => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); showView(g.dataset.go); } }); } });
  }

  // ---- Stub blocks (no model yet)
  const STUBS = {
    emi: { what: 'Mains EMI filter, surge protection and inrush limiting: common- and differential-mode filter, X and Y capacitors, varistor, NTC or relay bypass.', needs: ['conducted-emissions prediction against the class limit', 'filter corner and attenuation from the noise source of the PFC stage', 'safety leakage-current limit on Y capacitors'] },
    stage: { what: 'The power stage that serves the application.', needs: ['resonant-tank or switching-cell sizing', 'device stresses and losses', 'layout rules for its switching loops'] }
  };
  function buildStub(id) {
    if (id === 'stage' && S.sys.app === 'ind') return buildHb();
    if (id === 'stage' && S.sys.app === 'srm') return buildSrm();
    if (id === 'emi' && S.sys.src.type === 'ac') return buildEmi();
    const p = $('#v-' + id); p.innerHTML = '';
    p.appendChild(el('div', { id: 'o-' + id + '-head' }));
    p.appendChild(el('h3', { text: 'Placeholder' }));
    const r = el('div', { class: 'row' }); r.appendChild(input('sys.est.' + (id === 'emi' ? 'emi' : 'stage'), 'Efficiency estimate (placeholder)', '(0 to 1)', { prefix: 'p-' })); p.appendChild(r);
    p.appendChild(el('div', { id: 'o-' + id + '-body' }));
  }
  function drawStub(id) {
    const b = E.blocks.find(x => x.id === id); if (!b) return;
    if (id === 'stage' && b.model === M.srmleg) return drawSrm(b);
    if (id === 'stage' && b.model) return drawHb(b);
    if (id === 'emi' && b.model) return drawEmi(b);
    const info = STUBS[id], tpl = E.tpl;
    $('#o-' + id + '-head').innerHTML = head(b);
    const what = id === 'stage' ? (tpl.stageName + ': ' + info.what) : info.what;
    $('#o-' + id + '-body').innerHTML = '<h3>From the system</h3>' + kv([['Power into this block', AUX.num(b.Pin, 4), 'W'], ['Output power', AUX.num(id === 'stage' ? E.Pout : b.Pin * b.eta, 4), 'W']]) + '<h3>What this block will cover</h3><p class="note">' + esc(what) + '</p><ul class="note">' + info.needs.map(n => '<li>' + esc(n) + '</li>').join('') + '</ul><h3>To reach pass</h3>' + toDoHtml(blockToDo(b));
  }

  // ---- Mains filter, inrush, surge
  function buildEmi() {
    const p = $('#v-emi'); p.innerHTML = '';
    p.appendChild(el('div', { id: 'o-emi-head' }));
    p.appendChild(el('h3', { text: 'Derived from the system and the PFC' })); p.appendChild(el('div', { id: 'o-emi-in' }));
    p.appendChild(el('h3', { text: 'Differential-mode filter (each stage is one inductor and one X capacitor)' }));
    let r = el('div', { class: 'row' });
    [['emi.stages', 'Stages', ''], ['emi.Ldm_uH', 'Inductance per stage', 'µH'], ['emi.Cx_uF', 'X capacitance per stage', 'µF'], ['emi.cancel_dB', 'Cancellation credited from interleaving', 'dB'], ['emi.margin_dB', 'Margin required', 'dB'], ['emi.dcr_mohm', 'Choke resistance, total (placeholder)', 'mΩ']].forEach(f => r.appendChild(input(f[0], f[1], f[2]))); p.appendChild(r);
    p.appendChild(el('h3', { text: 'Safety' }));
    r = el('div', { class: 'row' });
    [['emi.Cy_nF', 'Y capacitance to earth, total', 'nF'], ['emi.leakLimit_mA', 'Leakage limit (confirm the standard)', 'mA'], ['emi.Rdis_kohm', 'X discharge resistor', 'kΩ'], ['emi.tDis_s', 'Discharge time (1 s for IEC 60335-1, 2 s for IEC 62368-1)', 's'], ['emi.vDis', 'Discharge voltage (34 V for IEC 60335-1, 60 V for IEC 62368-1)', 'V'], ['emi.breaker_A', 'Supply rating', 'A']].forEach(f => r.appendChild(input(f[0], f[1], f[2]))); p.appendChild(r);
    p.appendChild(el('h3', { text: 'Inrush and surge' }));
    r = el('div', { class: 'row' });
    [['emi.ntcR', 'Limiter resistance, cold', 'Ω'], ['emi.ntcHot', 'Limiter resistance, hot', 'Ω'], ['emi.inrushLimit', 'Inrush peak limit', 'A'], ['emi.ntcJ', 'Limiter energy rating', 'J'], ['emi.relayW', 'Bypass relay power', 'W'], ['emi.movVac', 'Varistor continuous rating', 'V ac'], ['emi.surge_kV', 'Surge level, line to line', 'kV'], ['emi.movA', 'Varistor surge-current rating', 'A'], ['emi.movClamp', 'Varistor clamp voltage', 'V'], ['emi.downV', 'Voltage rating of parts behind it', 'V']].forEach(f => r.appendChild(input(f[0], f[1], f[2])));
    const lb = el('label', { class: 'fld' }, [el('span', { text: 'Bypass relay across the limiter' })]); const sl = el('select', { id: 'f-emi-bypass', 'aria-label': 'Bypass relay' }); [[1, 'fitted'], [0, 'not fitted']].forEach(o => sl.appendChild(el('option', { value: o[0], text: o[1] }))); sl.value = S.emi.bypass ? 1 : 0; sl.addEventListener('change', () => { S.emi.bypass = +sl.value; update(); }); lb.appendChild(sl); r.appendChild(lb);
    p.appendChild(r); p.appendChild(el('div', { id: 'o-emi-body' }));
  }
  function drawEmi(b) {
    const o = b.res.outputs, q = b.p;
    $('#o-emi-head').innerHTML = head(b);
    $('#o-emi-in').innerHTML = kv([['Mains', q.Vac_min + ' to ' + q.Vac_max, 'V rms, ' + q.fline + ' Hz'], ['Line current at the lowest mains', fmt(q.Iline, 3), 'A rms'], ['PFC switching frequency', fmt(q.fsw, 3), 'kHz'], ['PFC input ripple (phases added)', fmt(q.dI_pp, 3), 'A pk-pk'], ['Bulk capacitor', fmt(q.Cbulk * 1e3, 3), 'mF'], ['Conducted-emission class', q.emcClass, '(average limit used)']]);
    let h = '<h3>Result</h3>' + kv([['Filter corner', si(o.fc, 'Hz'), q.stages + ' stage(s)'], ['Earth leakage', fmt(o.leak, 3), 'mA'], ['Largest X discharge resistor', si(o.RdisMax, 'Ω'), ''], ['Inrush peak', fmt(o.Iinr, 3), 'A'], ['Energy into the limiter per start', fmt(o.E, 3), 'J'], ['Filter, limiter and discharge loss', fmt(o.Ploss, 3), 'W']]);
    h += '<h3>Differential-mode noise against the limit</h3><table class="data"><tr><th>Harmonic</th><th>Frequency</th><th>Noise</th><th>Limit</th><th>Attenuation needed</th><th>Filter gives</th><th>Spare</th></tr>';
    o.rows.slice(0, 8).forEach(r => { h += '<tr><td>' + r.n + '</td><td>' + si(r.f, 'Hz') + '</td><td>' + fmt(r.noise, 3) + ' dBµV</td><td>' + fmt(r.limit, 3) + ' dBµV</td><td>' + fmt(r.need, 3) + ' dB</td><td>' + fmt(r.att, 3) + ' dB</td><td>' + badge(r.margin >= 0 ? 'ok' : 'bad', fmt(r.margin, 3) + ' dB') + '</td></tr>'; });
    h += '</table><p class="note">Noise is the harmonic of the PFC ripple through a 50 Ω measuring network, compared with the average limit (the stricter of the two for narrow-band noise). The required attenuation includes the margin set above.</p>';
    h += '<h3>Checks</h3><ul class="checks">' + checksHtml(b.checks) + '</ul><h3>To reach pass</h3>' + toDoHtml(blockToDo(b)) + '<p class="note">Draft model. The worst case assumes the interleaved phases add with no cancellation, so it is conservative for the fundamental. Common-mode noise, parasitic limits on attenuation, real measuring-network impedance and the saturation of the filter inductors are not modelled: a pre-compliance scan on the first prototype is what closes this block.</p>';
    $('#o-emi-body').innerHTML = h;
  }

  // ---- Half-bridge series-resonant inverter (induction heater power stage)
  function buildHb() {
    const p = $('#v-stage'); p.innerHTML = '';
    p.appendChild(el('div', { id: 'o-hb-head' }));
    p.appendChild(el('h3', { text: 'Derived from the system' })); p.appendChild(el('div', { id: 'o-hb-in' }));
    p.appendChild(el('h3', { text: 'Coil and workpiece (placeholders until measured)' }));
    let r = el('div', { class: 'row' });
    [['hbres.L_uH', 'Coil inductance with workpiece', 'µH'], ['hbres.Rwork', 'Resistance reflected by the workpiece', 'Ω'], ['hbres.Rcoil', 'Coil winding resistance', 'Ω'], ['hbres.C_uF', 'Resonant capacitor', 'µF'], ['hbres.tolC', 'Capacitor tolerance', '±%']].forEach(f => r.appendChild(input(f[0], f[1], f[2])));
    { const cs = el('label', { class: 'fld' }, [el('span', { text: 'Resonant capacitor arrangement' })]), cl = el('select', { id: 'f-captopo', 'aria-label': 'Resonant capacitor arrangement' });
      [['single', 'one series capacitor'], ['split', 'split: two capacitors to the rails']].forEach(o => cl.appendChild(el('option', { value: o[0], text: o[1] })));
      cl.value = S.hbres.capTopology || 'single'; cl.addEventListener('change', () => { S.hbres.capTopology = cl.value; update(); }); cs.appendChild(cl); r.appendChild(cs); }
    p.appendChild(r);
    p.appendChild(el('h3', { text: 'Coil and vessel from the field model' }));
    p.appendChild(el('p', { class: 'note', html: 'The coil values above can come from the axisymmetric field model in <code>magnetics/fem</code> (validated against closed-form results and cross-checked with Elmer). This page cannot run it, so: describe the coil in <code>magnetics/coils/</code>, run <code>uv run python fem/coil_model.py coils/&lt;coil&gt;.json coils/utensils.json --f &lt;operating frequency in Hz&gt;</code> from the <code>magnetics</code> folder, and load the <code>.result.json</code> it writes. The operating frequency depends on the coil values, so repeat once with the new frequency.' }));
    const ff = el('input', { type: 'file', id: 'fem-file', accept: '.json,application/json', 'aria-label': 'Coil field-model result file' });
    ff.addEventListener('change', () => { const f = ff.files[0]; if (!f) return; const rd = new FileReader(); rd.onload = () => loadFem(String(rd.result)); rd.readAsText(f); });
    p.appendChild(ff);
    const fa = el('button', { type: 'button', id: 'fem-apply', text: 'Use these coil values' });
    fa.addEventListener('click', () => { if (!S.coilFem) return; Object.assign(S.hbres, M.coilfem.coilValues(S.coilFem)); rebuild(); });
    const fu = el('button', { type: 'button', id: 'fem-ut', text: 'Use this utensil table' });
    fu.addEventListener('click', () => { if (!S.coilFem) return; S.ctl.utensils = M.coilfem.utensilTable(S.coilFem); rebuild(); });
    const fc = el('button', { type: 'button', id: 'fem-clear', text: 'Remove the result' });
    fc.addEventListener('click', () => { S.coilFem = null; S.femErr = null; rebuild(); });
    p.appendChild(el('div', { class: 'bar' }, [fa, fu, fc]));
    p.appendChild(el('div', { id: 'o-hb-fem', class: 'out' }));
    p.appendChild(el('h3', { text: 'Operating limits and devices' }));
    r = el('div', { class: 'row' });
    [['hbres.busTol', 'Bus variation (ripple and regulation)', '±%'], ['hbres.fLoRatio', 'Lowest frequency / highest tuned frequency', ''], ['hbres.fmax', 'Highest allowed frequency', 'kHz'], ['hbres.td_ns', 'Dead time', 'ns'], ['hbres.Qoss_nC', 'Device output charge (placeholder)', 'nC'], ['hbres.tf_ns', 'Turn-off fall time (placeholder)', 'ns'], ['hbres.Rds', 'Rds(on) hot (placeholder)', 'Ω'], ['hbres.ESRc_mohm', 'Capacitor ESR (placeholder)', 'mΩ'], ['hbres.VdsRating', 'Switch voltage rating', 'V'], ['hbres.overshoot', 'Switch overshoot', '%'], ['hbres.derate', 'Derating limit', '%'], ['hbres.IdRating', 'Switch current rating', 'A'], ['hbres.VcRating', 'Capacitor voltage rating', 'V'], ['hbres.IcRating', 'Capacitor rms current rating', 'A'], ['hbres.Vcoil_limit', 'Coil insulation limit', 'V']].forEach(f => r.appendChild(input(f[0], f[1], f[2]))); p.appendChild(r);
    p.appendChild(el('div', { id: 'o-hb-body' }));
  }
  function loadFem(text) {
    try { S.coilFem = M.coilfem.parse(text); S.femErr = null; } catch (e) { S.femErr = e.message; }
    update(); persist();
  }
  function drawFem() {
    const box = $('#o-hb-fem'); if (!box) return;
    ['fem-apply', 'fem-ut', 'fem-clear'].forEach(id => { const x = $('#' + id); if (x) x.disabled = !S.coilFem; });
    if (S.femErr) { box.innerHTML = '<p class="note">Could not read that file: ' + esc(S.femErr) + '</p>'; return; }
    const r = S.coilFem; if (!r) { box.innerHTML = '<p class="note">No result loaded: the coil values above are placeholders.</p>'; return; }
    let h = '<p class="note">' + esc(r.coil && r.coil.name || r.coil_file) + ' at ' + si(r.frequency_Hz, 'Hz') + '. ' + (M.coilfem.isTemplate(r) ? '<b>Template coil, not our drawing.</b> ' : '') + esc(r.coil_status || '') + '</p>';
    h += '<div style="overflow-x:auto"><table class="data"><tr><th>Utensil</th><th>Allowed</th><th>Coil L with it</th><th>Reflected resistance</th><th>Winding resistance</th><th>Resistance, x first row</th><th>L, x first row</th></tr>';
    r.utensils.forEach(u => { h += '<tr><td>' + esc(u.name) + (u.proxy ? '<br><small>' + esc(u.proxy) + '</small>' : '') + '</td><td>' + (u.allowed ? 'yes' : 'no') + '</td><td>' + fmt(u.L_uH, 4) + ' µH</td><td>' + fmt(u.Rwork_ohm, 3) + ' Ω</td><td>' + fmt(u.Rcoil_ohm, 3) + ' Ω</td><td>' + fmt(u.Rwork_x_ref, 3) + '</td><td>' + fmt(u.L_x_ref, 3) + '</td></tr>'; });
    h += '</table></div>';
    const sw = r.frequency_sweep_reference_pan || [], mu = r.mu_sweep_reference_pan || [];
    if (sw.length) h += '<p class="note">First row against frequency: ' + sw.map(x => si(x.f_Hz, 'Hz') + ' ' + fmt(x.L_uH, 3) + ' µH / ' + fmt(x.Rwork_ohm, 3) + ' Ω').join('; ') + '.</p>';
    if (mu.length) h += '<p class="note">First row against the steel\'s effective permeability (it saturates at the surface, so this is the largest uncertainty): ' + mu.map(x => 'µr ' + x.mu_r + ': ' + fmt(x.L_uH, 3) + ' µH / ' + fmt(x.Rwork_ohm, 3) + ' Ω').join('; ') + '.</p>';
    h += '<p class="note">' + esc(r.materials_note || '') + '</p>';
    box.innerHTML = h;
  }
  function drawHb(b) {
    drawFem();
    const o = b.res.outputs, q = b.p;
    $('#o-hb-head').innerHTML = head(b);
    $('#o-hb-in').innerHTML = kv([['Power into the workpiece', fmt(q.Pwork, 4), 'W (from the system outputs)'], ['Bus', fmt(q.Vdc_nom, 4), 'V nominal, ±' + q.busTol + '%']]);
    let h = '<h3>Tank</h3>' + kv([['Tuned frequency', si(o.f0, 'Hz'), 'range ' + si(o.f0lo, 'Hz') + ' to ' + si(o.f0hi, 'Hz') + ' with capacitor tolerance'], ['Loaded quality factor', fmt(o.Q, 3), ''], ['Lowest allowed frequency', si(o.fLo, 'Hz'), '']]);
    h += '<h3>Operating points at the target power</h3><table class="data"><tr><th>Bus</th><th>Frequency</th><th>Peak current</th><th>Switch current at turn-off</th><th>Capacitor peak voltage (DC + resonant)</th><th>Coil peak voltage</th><th>Power from the bus</th></tr>';
    o.ops.forEach(x => { h += x.op ? '<tr><td>' + esc(x.name) + ' ' + fmt(x.V, 4) + ' V</td><td>' + si(x.f, 'Hz') + '</td><td>' + fmt(x.op.Ipk, 3) + ' A</td><td>' + fmt(x.op.Ioff, 3) + ' A</td><td>' + fmt(x.op.Vc_pk, 3) + ' V (' + fmt(x.V / 2, 3) + ' + ' + fmt(x.op.Vc, 3) + ')</td><td>' + fmt(x.op.Vcoil, 3) + ' V</td><td>' + fmt(x.op.Pin, 4) + ' W</td></tr>' : '<tr><td>' + esc(x.name) + '</td><td colspan="6">cannot reach the target power</td></tr>'; });
    h += '</table>';
    const n = o.ops[1].op; if (n) h += '<h3>Where the power goes (nominal bus)</h3>' + kv([['Workpiece', fmt(n.Pwork, 4), 'W'], ['Coil winding', fmt(n.Pcoil, 3), 'W'], ['Switch conduction', fmt(n.Pcond, 3), 'W'], ['Switch turn-off', fmt(n.Poff, 3), 'W'], ['Capacitor', fmt(n.Pcap, 3), 'W'], ['Total from the bus', fmt(n.Pin, 4), 'W']]);
    h += '<h3>Checks</h3><ul class="checks">' + checksHtml(b.checks) + '</ul><h3>To reach pass</h3>' + toDoHtml(blockToDo(b)) + '<p class="note">Draft model: the ideal square-wave circuit is solved exactly (all harmonics included) with the load as one fixed resistance. Each resonant capacitor sits at half the bus plus the resonant voltage. Dead-time transitions, the change of coil and workpiece with temperature, gate-drive loss and layout parasitics are not modelled. Replace the coil values with an LCR measurement of the real coil with the workpiece in place.</p>';
    $('#o-hb-body').innerHTML = h;
  }

  // ---- SRM phase legs (switched-reluctance drive power stage)
  function srmImport(items) {
    const I = M.srmimport, parts = [], bad = [];
    items.forEach(it => {
      const k = I.kindOf(it.text); if (!k) { bad.push(it.name); return; }
      try { parts.push({ kind: k, data: I.parseAny(k, it.text) }); } catch (e) { bad.push(it.name + ' (' + e.message + ')'); }
    });
    S.srmImpBad = bad;
    if (parts.length) {
      const r = I.apply(parts, S.srm.wb, S.srm.wbSet);
      Object.keys(r.set).forEach(k => { S.srm[k] = r.set[k]; });
      S.srm.wbSet = Array.from(new Set((S.srm.wbSet || []).concat(Object.keys(r.set))));
      if (S.sys.app === 'srm' && S.sys.outputs && S.sys.outputs[0] && r.wb.m && r.wb.Nr) S.sys.outputs[0].name = 'Motor, ' + (r.wb.Ns ? r.wb.Ns + '/' + r.wb.Nr + ' ' : '') + r.wb.m + '-phase SRM, fan load, at ' + (r.set.rpm || S.srm.rpm) + ' rpm';
      S.srm.wb = r.wb; S.srm.wbReport = { applied: r.applied, missing: r.missing, warnings: r.warnings };
    }
    update(); if ($('#o-io')) drawIo(); persist();
  }
  // Across the fan curve: the workbench's own operating points against the model run at each one's power, speed, conduction window and loss
  function srmOpTable(q) {
    const R = q.wb && q.wb.res, ops = R && R.ops; if (!ops || !ops.length) return '';
    const pct = (a, b) => (b ? ' (' + (a / b - 1 >= 0 ? '+' : '') + fmt((a / b - 1) * 100, 2) + '%)' : '');
    let h = '<h3>Across the fan curve: workbench operating points against the model</h3><table class="data"><tr><th>Speed, rpm</th><th>Shaft, W</th><th>Conduction, °</th><th>Peak current, A<br>FE / model</th><th>Rms current, A<br>FE / model</th><th>Link current, A<br>FE / model</th><th>Copper, W<br>FE / model</th><th>Chopping, kHz<br>FE (±0.2 A) / model</th><th>Converter loss, W</th><th>Open checks (model)</th></tr>';
    ops.forEach(op => {
      const pi = Object.assign({}, q, { rpm: op.rpm, Pshaft: op.Pshaft, q: op.cond / 60, Pfe_W: (op.Pfe || 0) + (op.Pfw || 0), wb: undefined }), r = M.srmleg.solve(pi), o = r.outputs;
      const bad = r.checks.filter(c => c.level === 'bad' && !/^srm\.(id|icap)$/.test(c.id)).map(c => c.id.replace('srm.', '')), warn = r.checks.filter(c => c.level === 'warn' && !/^srm\.(id|icap|model|ilim)$/.test(c.id)).map(c => c.id.replace('srm.', ''));
      h += '<tr><td>' + fmt(op.rpm, 4) + '</td><td>' + fmt(op.Pshaft, 3) + '</td><td>' + fmt(op.cond, 3) + '</td><td>' + fmt(op.Ipk, 3) + ' / ' + fmt(o.Ipk, 3) + pct(o.Ipk, op.Ipk) + '</td><td>' + fmt(op.Irms, 3) + ' / ' + fmt(o.Irms, 3) + pct(o.Irms, op.Irms) + '</td><td>' + fmt(op.Idc, 3) + ' / ' + fmt(o.Idc, 3) + '</td><td>' + fmt(op.Pcu, 3) + ' / ' + fmt(o.Cwdg, 3) + '</td><td>' + (op.fchop != null ? fmt(op.fchop / 1e3, 3) : 'n/a') + ' / ' + fmt(o.fchop / 1e3, 3) + '</td><td>' + fmt(o.Ploss, 3) + '</td><td>' + (bad.length ? '<b>fail: ' + esc(bad.join(', ')) + '</b>' : '') + (warn.length ? (bad.length ? '; ' : '') + 'check: ' + esc(warn.join(', ')) : (bad.length ? '' : 'none')) + '</td></tr>';
    });
    return h + '</table><p class="note">The model is run at each point with that point\'s shaft power, conduction window and iron loss; the utilisation and the inductances are the rated-point values, so the lower speeds test how well one utilisation figure holds across the fan curve. The workbench chopping frequency assumes a ±0.2 A band; the model\'s band is the hysteresis band entered above.</p>';
  }
  function srmImpHtml(q) {
    const wb = q.wb, rp = q.wbReport || { applied: [], missing: [], warnings: [] }; let h = '';
    if (S.srmImpBad && S.srmImpBad.length) h += '<p class="err">Not recognised as a workbench file: ' + esc(S.srmImpBad.join(', ')) + '.</p>';
    if (!wb) return h + '<p class="note">Nothing imported yet.</p>';
    h += '<p class="note">Read: ' + esc((wb.sources || []).join(', ')) + (wb.name ? '. Study: ' + esc(wb.name) : '') + '.</p>';
    h += '<table class="data"><tr><th>Input set</th><th>Value</th><th>From</th></tr>' + rp.applied.map(a => '<tr><td>' + esc(a.label) + '</td><td>' + esc(String(a.value)) + (a.unit ? ' ' + esc(a.unit) : '') + '</td><td>' + esc(a.from) + (a.note ? ' (' + esc(a.note) + ')' : '') + '</td></tr>').join('') + '</table>';
    const g = [];
    if (wb.Ns) g.push(['Pole combination', wb.Ns + ' stator / ' + wb.Nr + ' rotor, ' + wb.m + ' phases', '']);
    if (wb.Do_mm) g.push(['Stator outer diameter', fmt(wb.Do_mm, 4), 'mm']);
    if (wb.stack_mm) g.push(['Stack length', fmt(wb.stack_mm, 4), 'mm']);
    if (wb.gap_mm) g.push(['Air gap', fmt(wb.gap_mm, 3), 'mm']);
    if (wb.turns) g.push(['Turns per coil', fmt(wb.turns, 4), '']);
    if (wb.lam) g.push(['Lamination', esc(wb.lam) + (wb.lamThk_mm ? ', ' + wb.lamThk_mm + ' mm' : ''), '']);
    if (wb.IpkWb) g.push(['Workbench design peak current', fmt(wb.IpkWb, 4), 'A']);
    if (wb.Tc != null) g.push(['Torque targets in the study', fmt(wb.Tc, 3) + ' continuous, ' + fmt(wb.Tpk, 3) + ' peak', 'N m']);
    if (wb.Tamb != null) g.push(['Ambient, winding limit', wb.Tamb + ', ' + wb.Tmax, '°C']);
    if (g.length) h += '<h3>Machine data read (kept for the checks)</h3>' + kv(g);
    const R = wb.res;
    if (R) {
      const rr = [];
      if (R.IpkDesign != null) rr.push(['Design peak current, trip', R.IpkDesign + ', ' + R.Itrip, 'A']);
      if (R.Rhot != null) rr.push(['Phase resistance', fmt(R.Rhot, 4) + ' at ' + R.Tcalc + ' °C, ' + fmt(R.R20, 4) + ' at 20 °C', 'Ω']);
      if (R.turnsPerPhase != null) rr.push(['Winding', R.turnsPerPhase + ' turns per phase, fill ' + fmt(R.fill, 3), '']);
      if (R.IhalfInc != null) rr.push(['Incremental inductance halves at', fmt(R.IhalfInc, 3), 'A (table valid to ' + R.tableTo + ' A)']);
      if (R.eta != null) rr.push(['Motor efficiency at the rated point', fmt(R.eta * 100, 4), '% (copper ' + fmt(R.Pcu, 3) + ' W, iron ' + fmt(R.Pfe, 3) + ' W, friction ' + fmt(R.Pfw, 2) + ' W)']);
      if (R.Tmax_em_design != null) rr.push(['Largest mean torque at the rated speed', fmt(R.Tmax_em_design, 4) + ' at the design peak, ' + fmt(R.Tmax_em_trip, 4) + ' at the trip', 'N m (air gap)']);
      if (R.Vmin_design != null) rr.push(['Lowest bus for rated torque', fmt(R.Vmin_design, 4) + ' within the design peak, ' + fmt(R.Vmin_trip, 3) + ' at the trip', 'V']);
      if (R.nBase != null) rr.push(['Base speed', fmt(R.nBase, 4), 'rpm']);
      if (R.extMargin != null) rr.push(['Current extinguished before alignment by', fmt(R.extMargin, 3) + ' (latest turn-off ' + R.thOffLatest + ')', '°']);
      if (R.dTboth != null) rr.push(['Torque change per degree of firing shift', fmt(R.dTon, 3) + ' turn-on, ' + fmt(R.dToff, 3) + ' turn-off, ' + fmt(R.dTboth, 3) + ' both (' + fmt(R.dTbothPct, 2) + '% of the mean)', 'N m']);
      if (R.Mopp != null) rr.push(['Mutual inductance, adjacent and opposite phase', fmt(R.Madj, 3) + ' and ' + fmt(R.Mopp, 3), 'mH, at the design peak']);
      if (R.ripple != null) rr.push(['Torque ripple at the rated point', fmt(R.ripple, 3) + ' (peak ' + fmt(R.TpkInst, 3) + ' N m)', '%']);
      h += '<h3>Results read from the workbench (kept for the checks)</h3>' + kv(rr);
      if (R.assumptions && R.assumptions.length) h += '<p class="note"><b>Workbench assumptions:</b> ' + R.assumptions.map(esc).join(' ') + '</p>';
    }
    if (rp.missing.length) h += '<p class="note"><b>Not in these files, still to come from the FE results:</b> ' + rp.missing.map(m => esc(m[1])).join('; ') + '.</p>';
    if (rp.warnings.length) h += '<ul class="checks">' + rp.warnings.map(w => '<li class="warn">' + esc(w) + '</li>').join('') + '</ul>';
    return h;
  }
  const SRM_TOPO = [['asym', 'Asymmetric half-bridge per phase (2 switches, 2 diodes)'], ['hbridge', 'H-bridge per phase (4 switches)'], ['sync6', 'Six half-bridges, synchronous rectification (3 H-bridges, or 4 phases on shared legs; 12 switches)']];
  function buildSrm() {
    const p = $('#v-stage'); p.innerHTML = '';
    p.appendChild(el('div', { id: 'o-srm-head' }));
    p.appendChild(el('h3', { text: 'Import from the SRM workbench' }));
    p.appendChild(el('p', { class: 'note', text: 'Choose the study file, the FEMM README, the assembly DXF and the results files (scalars .json, operating points .csv) together, or one at a time; they are recognised by their content. Only values the files hold are set; the rest stay as they are and are listed below.' }));
    const sf = el('input', { type: 'file', id: 'srm-files', multiple: 'multiple', accept: '.json,.txt,.dxf,.csv,.md,application/json,text/plain,text/csv', 'aria-label': 'SRM workbench files' });
    sf.addEventListener('change', () => { const fl = Array.from(sf.files || []); if (!fl.length) return; Promise.all(fl.map(f => new Promise(res => { const rd = new FileReader(); rd.onload = () => res({ name: f.name, text: String(rd.result) }); rd.onerror = () => res({ name: f.name, text: '' }); rd.readAsText(f); }))).then(srmImport); });
    p.appendChild(sf);
    p.appendChild(el('p', { class: 'note', text: 'or paste the text of one file here:' }));
    const sp = el('textarea', { id: 'srm-paste', rows: '3', 'aria-label': 'Pasted workbench file' }); sp.addEventListener('change', () => { if (sp.value.trim()) { srmImport([{ name: 'pasted text', text: sp.value }]); sp.value = ''; } }); p.appendChild(sp);
    p.appendChild(el('div', { id: 'o-srm-imp', class: 'out' }));
    p.appendChild(el('h3', { text: 'Derived from the system' })); p.appendChild(el('div', { id: 'o-srm-in' }));
    p.appendChild(el('h3', { text: 'Machine (placeholders until the pre-design workbench or the FE results are entered)' }));
    let r = el('div', { class: 'row' });
    [['srm.m', 'Phases', ''], ['srm.Nr', 'Rotor poles', ''], ['srm.rpm', 'Rated (top) speed', 'rpm'], ['srm.loadExp', 'Load torque exponent (2: torque ~ speed², power ~ speed³)', ''], ['srm.Pfe_W', 'Iron, friction and windage loss at rated speed', 'W'], ['srm.Lu_mH', 'Unaligned inductance', 'mH'], ['srm.La_mH', 'Aligned inductance, unsaturated', 'mH'], ['srm.ksatA', 'Aligned inductance at peak current, fraction of unsaturated', ''], ['srm.ku', 'Energy utilisation of the inductance rise', ''], ['srm.Rph', 'Phase resistance, hot', 'Ω'], ['srm.q', 'Conduction fraction of one stroke period', '']].forEach(f => r.appendChild(input(f[0], f[1], f[2], { step: 'any' }))); p.appendChild(r);
    p.appendChild(el('h3', { text: 'Converter and control choices' }));
    r = el('div', { class: 'row' });
    const tl = el('label', { class: 'fld' }, [el('span', { text: 'Phase leg topology' })]), ts = el('select', { id: 'srm-topology', 'aria-label': 'Phase leg topology' });
    SRM_TOPO.forEach(o => ts.appendChild(el('option', { value: o[0], text: o[1] }))); ts.addEventListener('change', () => { S.srm.topology = ts.value; update(); }); tl.appendChild(ts); r.appendChild(tl);
    const cl = el('label', { class: 'fld' }, [el('span', { text: 'Chopping' })]), cs = el('select', { id: 'srm-chop', 'aria-label': 'Chopping' });
    [['soft', 'Soft (one switch chops, current freewheels)'], ['hard', 'Hard (both switches chop, current returns to the link)']].forEach(o => cs.appendChild(el('option', { value: o[0], text: o[1] }))); cs.addEventListener('change', () => { S.srm.chop = cs.value; update(); }); cl.appendChild(cs); r.appendChild(cl);
    [['srm.dI', 'Hysteresis band', 'A'], ['srm.busTol', 'Bus variation', '±%'], ['srm.Clink_uF', 'Link capacitance at the legs', 'µF'], ['srm.ripple_pct', 'Link droop allowed', '% of bus']].forEach(f => r.appendChild(input(f[0], f[1], f[2], { step: 'any' }))); p.appendChild(r);
    p.appendChild(el('h3', { text: 'Devices (placeholders until chosen)' }));
    r = el('div', { class: 'row' });
    [['srm.Rds', 'Rds(on) hot', 'Ω'], ['srm.Vf', 'Diode forward drop (body diode on synchronous legs)', 'V'], ['srm.Ith_A', 'Synchronous rectifier cut-off current (diode carries it below this)', 'A'], ['srm.Eon_uJ', 'Turn-on energy at the reference point', 'µJ'], ['srm.Eoff_uJ', 'Turn-off energy at the reference point', 'µJ'], ['srm.Eref_A', 'Reference current', 'A'], ['srm.Eref_V', 'Reference voltage', 'V'], ['srm.td_ns', 'Dead time (H-bridge legs)', 'ns'], ['srm.tprop_ns', 'Driver delay mismatch', 'ns'], ['srm.tf_ns', 'Fall time', 'ns'], ['srm.VdsRating', 'Switch voltage rating', 'V'], ['srm.overshoot', 'Switch overshoot', '%'], ['srm.derate', 'Derating limit', '%'], ['srm.IdRating', 'Switch current rating', 'A'], ['srm.IcapRating', 'Link capacitor rms current rating', 'A'], ['srm.ILimit_A', 'Current trip setting', 'A']].forEach(f => r.appendChild(input(f[0], f[1], f[2], { step: 'any' }))); p.appendChild(r);
    p.appendChild(el('div', { id: 'o-srm-body' }));
  }
  function drawSrm(b) {
    const o = b.res.outputs, q = b.p;
    $('#o-srm-head').innerHTML = head(b);
    if ($('#o-srm-imp')) $('#o-srm-imp').innerHTML = srmImpHtml(q);
    const ts = $('#srm-topology'), cs = $('#srm-chop'); if (ts) ts.value = q.topology; if (cs) cs.value = q.chop;
    $('#o-srm-in').innerHTML = kv([['Shaft power', fmt(q.Pshaft, 4), 'W (from the system outputs)'], ['Bus', fmt(q.Vdc, 4), 'V nominal, ±' + q.busTol + '%']]);
    let h = '<h3>Machine duty</h3>' + kv([['Shaft torque', fmt(o.T, 4), 'N m'], ['Air-gap power (shaft plus iron and friction)', fmt(o.Pag, 4), 'W'], ['Electrical power into the machine', fmt(o.Pe, 4), 'W (motor efficiency ' + fmt(o.etaM * 100, 3) + '%)'], ['Strokes per second per phase', fmt(o.fph, 4), 'Hz (period ' + si(o.Tph, 's') + ')'], ['Energy per stroke', fmt(o.Wst, 4), 'J'], ['Peak phase current', fmt(o.Ipk, 3), 'A'], ['Flux linkage at the peak', fmt(o.lam, 3), 'V s']]);
    h += '<h3>Timing of one stroke (low bus)</h3>' + kv([['Conduction window', si(o.Tc, 's'), ''], ['Flux build', si(o.tr, 's'), ''], ['Held at the peak', si(Math.max(o.thold, 0), 's'), ''], ['Flux removal', si(o.tfall, 's'), ''], ['Highest speed the window holds the flux', fmt(o.nMax, 4), 'rpm'], ['Voltage needed to hold the current', fmt(o.e + o.Ipk * q.Rph, 3), 'V'], ['Highest speed the current can be held', fmt(o.nHold, 4), 'rpm']]);
    h += '<h3>Chopping and currents</h3>' + kv([['Chopping frequency', si(o.fchop, 'Hz'), fmt(o.Nchop, 2) + ' events per stroke'], ['On-time fraction while holding', fmt(o.Don * 100, 3), '%'], ['Phase rms current', fmt(o.Irms, 3), 'A'], ['Link ripple current', fmt(o.Icap, 3), 'A rms'], ['Link droop per stroke', fmt(o.dV, 3), 'V (' + fmt(o.dVpct, 3) + '%)'], ['Switches / diodes', o.nsw + ' / ' + o.ndiode, '']]);
    h += srmOpTable(q);
    h += '<h3>Where the power goes</h3>' + kv([['Winding copper', fmt(o.Cwdg, 3), 'W'], ['Converter conduction', fmt(q.m * (o.Pc_on + o.Pc_fw + o.Pc_dem), 3), 'W'], ['Converter switching', fmt(q.m * o.Psw, 3), 'W'], ['Body-diode conduction (dead time, low-current tail)', fmt(q.m * (o.Pdead || 0), 3), 'W'], ['Efficiency, shaft over bus', fmt(o.eta * 100, 4), '%']]);
    h += '<h3>Checks</h3><ul class="checks">' + checksHtml(b.checks) + '</ul><h3>To reach pass</h3>' + toDoHtml(blockToDo(b)) + '<p class="note">Draft model: the inductance rise is described by two numbers and a utilisation factor, the current by a rise, a held top and a fall. Take the machine values from the SRM pre-design workbench and later from measured flux-linkage curves; the converter losses are small next to the winding loss, so the efficiency is set mostly by the motor.</p>';
    $('#o-srm-body').innerHTML = h;
  }

  // ---- PFC
  function buildPfc() {
    const p = $('#v-pfc'); p.innerHTML = '';
    p.appendChild(el('div', { id: 'o-pfc-head' }));
    p.appendChild(el('h3', { text: 'Derived from the system' })); p.appendChild(el('div', { id: 'o-pfc-in' }));
    p.appendChild(el('h3', { text: 'Design choices' }));
    const r = el('div', { class: 'row' });
    [['pfc.fsw', 'Switching frequency', 'kHz'], ['pfc.phases', 'Interleaved phases', ''], ['pfc.rippleRatio', 'Ripple ratio at low line, full load', '% of peak'], ['pfc.Cbulk_mF', 'Bulk capacitance', 'mF'], ['pfc.tolC', 'Capacitor tolerance', '-%'], ['pfc.ripple_V', 'Bulk ripple target', 'V pk-pk'], ['pfc.Vhold_min', 'Lowest bus voltage the load accepts', 'V'], ['pfc.VdsRating', 'Switch voltage rating', 'V'], ['pfc.derate', 'Derating limit', '%'], ['pfc.overshoot', 'Bus overshoot', '%']].forEach(f => r.appendChild(input(f[0], f[1], f[2])));
    p.appendChild(r); p.appendChild(el('div', { id: 'o-pfc-body' }));
  }
  function drawPfc() {
    const b = E.blocks.find(x => x.id === 'pfc'); if (!b) return; const o = b.res.outputs, q = b.p;
    $('#o-pfc-head').innerHTML = head(b);
    $('#o-pfc-in').innerHTML = kv([['Power at the DC link', AUX.num(E.Plink, 4), 'W (stage ' + AUX.num(E.Plink - E.blocks.find(x => x.id === 'aux').Pin, 4) + ' W plus auxiliary ' + AUX.num(E.blocks.find(x => x.id === 'aux').Pin, 3) + ' W)'], ['Mains', q.Vac_min + ' to ' + q.Vac_max, 'V rms, ' + q.fline + ' Hz'], ['Bus', q.Vbulk, 'V'], ['Hold-up', q.holdMs, 'ms'], ['Efficiency used', AUX.num(q.eta, 4), '(placeholder from the system tab)']]);
    $('#o-pfc-body').innerHTML = '<h3>Result</h3>' + kv([['Input power', AUX.num(o.Pin, 4), 'W'], ['Line current at low line', AUX.num(o.Iin_rms, 3), 'A rms (' + AUX.num(o.Iin_pk, 3) + ' A peak)'], ['Peak per phase', AUX.num(o.Ipk_ph, 3), 'A'], ['Inductance per phase', AUX.si(o.L, 'H'), 'ripple ' + AUX.num(o.dI, 3) + ' A pk-pk'], ['Inductor peak current', AUX.num(o.Ipk_L, 3), 'A'], ['Inductor rms current (no ripple term)', AUX.num(o.Irms_L, 3), 'A'], ['Capacitance for ripple target', AUX.si(o.Crip, 'F'), ''], ['Capacitance for hold-up (ideal)', AUX.si(o.Chold, 'F'), ''], ['Bulk ripple', AUX.num(o.ripple, 3) + ' V', 'at -' + q.tolC + '%: ' + AUX.num(o.rippleLow, 3) + ' V'], ['Switch voltage', AUX.num(o.Vds, 4), 'V']]) + '<h3>Checks</h3><ul class="checks">' + checksHtml(b.checks) + '</ul><h3>To reach pass</h3>' + toDoHtml(blockToDo(b)) + '<p class="note">Draft model: continuous-conduction sizing. Zero-crossing behaviour, switching and conduction loss, and the EMI the stage produces are not modelled. The hold-up figure uses the ideal energy formula; the factor needed to match the Infineon reference is still unresolved.</p>';
  }

  // ---- Enclosure and heatsink: the space the product gives the power board, and what it means for the heatsink and fan
  function buildMech() {
    const p = $('#v-mech'); p.innerHTML = '';
    p.appendChild(el('div', { id: 'o-mech-head' }));
    const sel = (path, label, opts) => { const id = 'f-' + path.replace(/\./g, '-'), lb = el('label', { class: 'fld', for: id }, [el('span', { text: label })]), s = el('select', { id: id }); opts.forEach(o => s.appendChild(el('option', { value: o[0], text: o[1] }))); s.value = get(S, path); s.addEventListener('change', () => { set(S, path, isNaN(+s.value) ? s.value : +s.value); update(); }); lb.appendChild(s); return lb; };
    const edges = M.mech.EDGES.map(e => [e, e]);
    const group = (title, fields) => { p.appendChild(el('h3', { text: title })); const r = el('div', { class: 'row' }); fields.forEach(f => r.appendChild(f)); p.appendChild(r); };
    group('Enclosure', [sel('mech.confirmed', 'Enclosure confirmed', [[0, 'no: provisional defaults'], [1, 'yes: from the enclosure drawing']]), input('mech.boxL', 'Space for the power board: length (along the airflow)', 'mm'), input('mech.boxW', 'Width', 'mm'), input('mech.boxH', 'Height above the enclosure floor', 'mm'), input('mech.margin', 'Board edge to wall', 'mm'), input('mech.standoff', 'Board standoff', 'mm'), input('mech.tallest', 'Tallest part above the board', 'mm')]);
    group('Where things are', [sel('mech.inlet', 'Mains inlet edge', edges), sel('mech.coil', 'Coil terminals edge', edges), input('mech.coilPos', 'Coil terminals along that edge', '%'), sel('mech.heatsinkEdge', 'Heatsink edge', edges)]);
    group('Heatsink and fan', [input('mech.hsL', 'Heatsink length', 'mm'), input('mech.hsD', 'Depth into the board', 'mm'), input('mech.hsH', 'Fin height', 'mm'), input('mech.fanCfm', 'Fan free-air flow (0: not chosen)', 'cfm'), input('mech.fanMm', 'Fan size', 'mm'), input('mech.fanFactor', 'Flow at the operating point', 'of free air (0 to 1)'), sel('mech.ducted', 'Air path', [[1, 'ducted through the fins'], [0, 'through the whole enclosure']]), input('mech.airRise', 'Allowed air temperature rise', 'K')]);
    group('Devices', [input('mech.Tj', 'Junction temperature target', '°C'), input('mech.Rjc', 'Junction to case', 'K/W'), input('mech.Rcs', 'Case to heatsink (insulating pad)', 'K/W'), input('mech.pfcDevShare', 'Share of the PFC loss in its switches', '%')]);
    p.appendChild(el('div', { id: 'o-mech-body' }));
  }
  function drawMech() {
    if (!E.mech) return; const m = E.mech, o = m.outputs, st = { ok: 'pass', warn: 'check', bad: 'fail' }[AUX.worst(m.checks)];
    $('#o-mech-head').innerHTML = '<h2>Enclosure and heatsink ' + badge(st === 'pass' ? 'ok' : st === 'check' ? 'warn' : 'bad', st) + '</h2><p class="note">' + (m.p.confirmed ? 'Enclosure confirmed.' : 'Provisional: the enclosure is not confirmed, so these are default dimensions. Nothing else in the study depends on this tab.') + ' The board outline, edges and heatsink keep-out go to the layout script (<code>node tests/harness.js study.json --mech outline.json</code>).</p>';
    $('#o-mech-body').innerHTML = '<h3>Result</h3>' + kv([['Board', AUX.num(o.boardL, 4) + ' x ' + AUX.num(o.boardW, 4), 'mm; ' + AUX.num(o.headroom, 3) + ' mm above it'], ['Heatsink-mounted loss', AUX.num(o.Pdev, 3), 'W: ' + o.dev.map(d => d.n + ' x ' + d.name + ' ' + AUX.num(d.loss, 3) + ' W').join(', ')], ['Sink to air needed', AUX.num(o.RsaReq, 3), 'K/W (sink at ' + AUX.num(o.Ths, 3) + ' °C)'], ['This heatsink, estimated', AUX.num(o.RsaEst, 3), 'K/W at ' + AUX.num(o.vAir, 2) + ' m/s, ' + AUX.num(o.vol, 3) + ' cm³ (±30 %)'], ['Loss inside the enclosure', AUX.num(o.Ptot, 3), 'W'], ['Fan needed', AUX.num(o.cfmNeed, 3), 'cfm free-air']]) + '<h3>Checks</h3><ul class="checks">' + checksHtml(m.checks) + '</ul><p class="note">Draft model: one heatsink for all power devices; volumetric heatsink estimate for extruded profiles; lumped air rise. Confirm with the chosen profile\'s datasheet curve and a thermal test on the prototype. The PFC switch loss is a share of the PFC loss until the PFC loss model is split per device.</p>';
  }

  // ---- Aux block head and sub-tabs
  function buildAux() {
    const p = $('#v-aux'); p.innerHTML = '';
    p.appendChild(el('div', { id: 'o-aux-head' }));
    const bar = el('div', { class: 'subtabs', role: 'tablist' });
    [['a-req', 'Loads'], ['a-fb', 'Flyback'], ['a-om', 'Magnetics hand-off'], ['a-mc', 'Monte Carlo'], ['a-der', 'Derating']].forEach(t => { const b = el('button', { type: 'button', text: t[1], 'data-s': t[0], role: 'tab' }); b.addEventListener('click', () => showSub(t[0])); bar.appendChild(b); });
    p.appendChild(bar);
    ['a-req', 'a-fb', 'a-om', 'a-mc', 'a-der'].forEach(id => p.appendChild(el('section', { id: id, class: 'sub', hidden: 'hidden' })));
  }
  function showSub(id) { document.querySelectorAll('.subtabs button').forEach(b => b.setAttribute('aria-selected', b.dataset.s === id)); document.querySelectorAll('.sub').forEach(s => s.hidden = s.id !== id); S._sub = id; }
  function drawAuxHead() {
    const b = E.blocks.find(x => x.id === 'aux');
    $('#o-aux-head').innerHTML = head(b, '<h3>To reach pass</h3>' + toDoHtml(blockToDo(b)));
  }

  // ---- Calculation sheet: all the equations with the current values and their acceptance criteria
  let calcFilter = 'all';
  function buildCalcs() {
    const p = $('#v-calcs'); p.innerHTML = '';
    p.appendChild(el('p', { class: 'lead', text: 'Every calculation behind the results for the ' + M.system.TEMPLATES[S.sys.app].name + ': the equation, the values put into it, the result, and the criterion it is judged against. It recalculates with every entry. A row with a status is tied to a check, so it always agrees with the rest of the workbench; rows without one are intermediate values.' }));
    const r = el('div', { class: 'row' }), lb = el('label', { class: 'fld' }, [el('span', { text: 'Show' })]), sl = el('select', { id: 'calc-filter', 'aria-label': 'Show' });
    [['all', 'every row'], ['judged', 'only rows with an acceptance criterion'], ['open', 'only rows that are not passing']].forEach(o => sl.appendChild(el('option', { value: o[0], text: o[1] }))); sl.value = calcFilter; sl.addEventListener('change', () => { calcFilter = sl.value; drawCalcs(); }); lb.appendChild(sl); r.appendChild(lb); p.appendChild(r);
    p.appendChild(el('div', { id: 'o-calcs' }));
  }
  function drawCalcs() {
    const host = $('#o-calcs'); if (!host) return;
    const secs = M.calcs.build(S, E); let h = '';
    secs.forEach(sc => {
      const rows = sc.rows.filter(r => calcFilter === 'all' || (calcFilter === 'judged' ? !!r.crit : (r.level === 'warn' || r.level === 'bad')));
      if (!rows.length) return;
      h += '<h3>' + esc(sc.title) + '</h3>' + (sc.note ? '<p class="note">' + esc(sc.note) + '</p>' : '') + '<table class="data calc"><tr><th>Quantity</th><th>Equation</th><th>With the values</th><th>Result</th><th>Acceptance criterion</th><th>Status</th></tr>';
      rows.forEach(r => { const v = r.val == null ? '–' : (isFinite(r.val) ? fmt(r.val, 4) : 'no finite value'); h += '<tr><td>' + esc(r.name) + '</td><td class="eq">' + esc(r.eq) + '</td><td class="eq">' + esc(r.sub) + '</td><td><b>' + v + '</b> ' + esc(r.unit) + '</td><td>' + esc(r.crit) + '</td><td>' + (r.level ? badge(r.level === 'ok' ? 'ok' : r.level, r.level === 'ok' ? 'pass' : r.level === 'warn' ? 'check' : 'fail') : '') + '</td></tr>'; });
      h += '</table>';
    });
    host.innerHTML = h || '<p class="note">No rows match.</p>';
  }

  // ---- Application notes: user interface and control system (heater first)
  const notesKey = () => S.sys.app;
  function ensureIo() { if (!S.notes.io) S.notes.io = {}; if (!S.notes.io[notesKey()]) S.notes.io[notesKey()] = S.sys.app === 'ind' ? M.control.IO_DEFAULT.map(r => r.slice()) : S.sys.app === 'srm' ? M.control.srm.IO.map(r => r.slice()) : []; if (S.sys.app === 'srm') { const mm = S.srm.m || 3; S.notes.io[notesKey()].forEach(r => { r[0] = String(r[0]).replace(/\{m\}/, mm).replace(/^(Phase current( comparator)? 1 to )\d+$/, '$1' + mm); }); } return S.notes.io[notesKey()]; }
  function noteBox(section, label) {
    const k = notesKey() + '.' + section, t = el('textarea', { rows: '4', 'aria-label': label, placeholder: 'Notes and decisions from the discussion' });
    t.value = S.notes.disc[k] || ''; t.addEventListener('input', () => { S.notes.disc[k] = t.value; persist(); });
    return el('div', {}, [el('div', { class: 'note', text: label }), t]);
  }
  function buildNotes() {
    const p = $('#v-notes'); p.innerHTML = '';
    if (S.sys.app === 'srm') return buildNotesSrm(p);
    if (S.sys.app !== 'ind') { p.appendChild(el('p', { class: 'lead', text: 'The notes for the ' + M.system.TEMPLATES[S.sys.app].name + ' are written after the 2 kW heater is through its dry runs. Until then this tab holds only your own notes.' })); p.appendChild(noteBox('free', 'Notes')); return; }
    p.appendChild(el('p', { class: 'lead', text: 'What is specific to the 2 kW induction heater and has to be settled with the team before schematic work: the user interface, the control system and its signals, and the microcontroller firmware. Everything listed here is a proposal to discuss, not a decision.' }));
    p.appendChild(el('h3', { text: '1. User interface and power setpoint' }));
    const r = el('div', { class: 'row' });
    [['ctl.PsetMin_W', 'Lowest power the user can ask for', 'W'], ['ctl.PsetMax_W', 'Highest power the user can ask for', 'W'], ['ctl.adcBits', 'Setpoint converter resolution', 'bits'], ['ctl.noise_lsb', 'Noise on the setpoint input', 'counts'], ['ctl.hyst_pct', 'Hysteresis on the setpoint', '% of full power'], ['ctl.filter_ms', 'Setpoint filter', 'ms'], ['ctl.ramp_pct_s', 'Power ramp rate', '% per s'], ['ctl.timer_MHz', 'PWM timer clock', 'MHz'], ['ctl.hires', 'High-resolution timer factor (0 for none)', 'x'], ['ctl.stepTarget_pct', 'Largest acceptable power step per timer count', '%']].forEach(f => r.appendChild(input(f[0], f[1], f[2])));
    const lb = el('label', { class: 'fld' }, [el('span', { text: 'Setpoint to power mapping' })]); const sl = el('select', { id: 'f-ctl-taper', 'aria-label': 'Mapping' }); [['linear', 'linear'], ['log', 'logarithmic']].forEach(o => sl.appendChild(el('option', { value: o[0], text: o[1] }))); sl.value = S.ctl.taper; sl.addEventListener('change', () => { S.ctl.taper = sl.value; update(); }); lb.appendChild(sl); r.appendChild(lb);
    p.appendChild(r); p.appendChild(el('div', { id: 'o-ctl' }));
    p.appendChild(el('h4', { text: 'Questions for the discussion' })); p.appendChild(el('ul', { html: M.control.QUESTIONS.ui.map(q => '<li>' + esc(q) + '</li>').join('') })); p.appendChild(noteBox('ui', 'Notes on the interface'));
        p.appendChild(el('h3', { text: '2. Safe start and the knob' }));
    p.appendChild(el('p', { text: 'Rule proposed by the team: whenever power appears, whether restored after an outage or by the user switching on, the heater stays off until the knob has been taken low and then set to the wanted level. Try the logic below; the same state machine will later be checked against the firmware.' }));
    const r2 = el('div', { class: 'row' }); [['ctl.knobLow_pct', 'Knob counts as low at or below', '% of travel'], ['ctl.knobDwell_ms', 'Knob must stay low for', 'ms'], ['ctl.mainsLost_ms', 'Mains loss longer than this counts as a power cut', 'ms'], ['ctl.resumeAfterRemoval_s', 'Resume on its own if the vessel returns within (0: never)', 's'], ['ctl.removalCut_ms', 'Stop the drive within, after the vessel is lifted', 'ms']].forEach(f => r2.appendChild(input(f[0], f[1], f[2]))); p.appendChild(r2);
    p.appendChild(el('div', { id: 'o-sim' }));
    p.appendChild(el('h3', { text: '3. Utensils and vessel detection' }));
    p.appendChild(el('p', { text: 'Which utensils are allowed, how the heater notices one is present, and how it notices the vessel being lifted. The multipliers below scale the coil resistance reflected by the vessel and the coil inductance from the values on the Half-bridge tab. They are assumptions for now: Vaidahi should replace them with measurements of real utensils on the real coil.' }));
    p.appendChild(el('div', { id: 'o-ut' }));
    const r3 = el('div', { class: 'row' }); [['ctl.fProbe_kHz', 'Probe frequency', 'kHz'], ['ctl.Vprobe_V', 'Probe bus voltage', 'V'], ['ctl.probeCycles', 'Probe length', 'cycles'], ['ctl.detectMargin', 'Separation wanted between accepted and rejected', 'ratio']].forEach(f => r3.appendChild(input(f[0], f[1], f[2]))); p.appendChild(r3);
    p.appendChild(el('div', { id: 'o-vessel' }));
    p.appendChild(el('h3', { text: '4. Control system' }));
    p.appendChild(el('dl', { html: M.control.LOOPS.map(l => '<dt><b>' + esc(l[0]) + '</b></dt><dd>' + esc(l[1]) + '</dd>').join('') }));
    p.appendChild(el('h4', { text: 'Signals the controller needs' })); p.appendChild(el('p', { class: 'note', text: 'Editable. Add what is missing and delete what is not needed; the list feeds the schematic stage.' })); p.appendChild(el('div', { id: 'o-io' }));
    const add = el('button', { type: 'button', id: 'io-add', text: 'Add a signal' }); add.addEventListener('click', () => { ensureIo().push(['', 'in', 'analog', '', '', '']); persist(); drawIo(); }); p.appendChild(add);
    p.appendChild(el('h4', { text: 'Questions for the discussion' })); p.appendChild(el('ul', { html: M.control.QUESTIONS.ctl.map(q => '<li>' + esc(q) + '</li>').join('') })); p.appendChild(noteBox('ctl', 'Notes on the control system'));
    p.appendChild(el('h3', { text: '5. Microcontroller firmware' }));
    p.appendChild(el('p', { class: 'note', text: 'Proposed modules. Mark each as it moves from proposal to agreed to written to tested on the bench.' })); p.appendChild(el('div', { id: 'o-fw' }));
    p.appendChild(el('h4', { text: 'Questions for the discussion' })); p.appendChild(el('ul', { html: M.control.QUESTIONS.fw.map(q => '<li>' + esc(q) + '</li>').join('') })); p.appendChild(noteBox('fw', 'Notes on the firmware'));
    drawIo(); drawFw(); drawUt(); drawSim();
  }
  function buildNotesSrm(p) {
    p.appendChild(el('p', { class: 'lead', text: 'What is specific to the SRM drive board and has to be settled with the team before schematic work: how the rotor position is sensed, how each phase is commutated, how the phase current is held, the signals the controller needs and the firmware modules. The numbers below follow from the phase-leg model, so they change when the machine or the converter entries change.' }));
    p.appendChild(el('h3', { text: '1. Position sensing, commutation and current loop' }));
    const r = el('div', { class: 'row' });
    [['srmc.encCounts', 'Position counts per revolution', ''], ['srmc.fsample_kHz', 'Current sampling rate', 'kHz'], ['srmc.adcBits', 'Current converter resolution', 'bits'], ['srmc.Irange_A', 'Current measuring range, plus and minus', 'A'], ['srmc.loopDelay_us', 'Delay from the current crossing to the gate', 'µs'], ['srmc.thetaOn_deg', 'Turn-on advance', '° mech'], ['srmc.dwell_deg', 'Dwell while the inductance rises', '° mech']].forEach(f => r.appendChild(input(f[0], f[1], f[2], { step: 'any' }))); p.appendChild(r);
    p.appendChild(el('div', { id: 'o-srmc' }));
    p.appendChild(el('h4', { text: 'Questions for the discussion' })); p.appendChild(el('ul', { html: M.control.srm.QUESTIONS.ui.map(q => '<li>' + esc(q) + '</li>').join('') })); p.appendChild(noteBox('ui', 'Notes on the interface'));
    p.appendChild(el('h3', { text: '2. Control system' }));
    p.appendChild(el('dl', { html: M.control.srm.LOOPS.map(l => '<dt><b>' + esc(l[0]) + '</b></dt><dd>' + esc(l[1]) + '</dd>').join('') }));
    p.appendChild(el('h4', { text: 'Signals the controller needs' })); p.appendChild(el('p', { class: 'note', text: 'Editable. Add what is missing and delete what is not needed; the list feeds the schematic stage.' })); p.appendChild(el('div', { id: 'o-io' }));
    const add = el('button', { type: 'button', id: 'io-add', text: 'Add a signal' }); add.addEventListener('click', () => { ensureIo().push(['', 'in', 'analog', '', '', '']); persist(); drawIo(); }); p.appendChild(add);
    p.appendChild(el('h4', { text: 'Questions for the discussion' })); p.appendChild(el('ul', { html: M.control.srm.QUESTIONS.ctl.map(q => '<li>' + esc(q) + '</li>').join('') })); p.appendChild(noteBox('ctl', 'Notes on the control system'));
    p.appendChild(el('h3', { text: '3. Microcontroller firmware' }));
    p.appendChild(el('p', { class: 'note', text: 'Proposed modules. Mark each as it moves from proposal to agreed to written to tested on the bench.' })); p.appendChild(el('div', { id: 'o-fw' }));
    p.appendChild(el('h4', { text: 'Questions for the discussion' })); p.appendChild(el('ul', { html: M.control.srm.QUESTIONS.fw.map(q => '<li>' + esc(q) + '</li>').join('') })); p.appendChild(noteBox('fw', 'Notes on the firmware'));
    drawIo(); drawFw();
  }
  function drawNotesSrm() {
    const host = $('#o-srmc'); if (!host || !E.srmc) return; const o = E.srmc.outputs;
    host.innerHTML = kv([['Stroke angle', fmt(o.step, 3), '° mechanical'], ['Position resolution', fmt(o.dTh, 3), '° per count, ' + fmt(o.cps, 3) + ' counts per stroke'], ['Time per count at rated speed', fmt(o.tCount * 1e6, 3), 'µs'], ['Current converter step', fmt(o.lsb * 1e3, 3), 'mA'], ['Samples in one on-pulse', fmt(o.sampPerOn, 2), ''], ['Overshoot from the loop delay', fmt(o.dIdelay, 3), 'A'], ['Conduction window of the power-stage model', fmt(o.window, 3), '° mechanical']]) + '<h4>Checks</h4><ul class="checks">' + checksHtml(E.srmc.checks) + '</ul>';
  }
  function drawIo() {
    const host = $('#o-io'); if (!host) return; const io = ensureIo(); host.innerHTML = '';
    const t = el('table', { class: 'data' }); t.appendChild(el('tr', { html: '<th>Signal</th><th>Direction</th><th>Type</th><th>Range or form</th><th>Rate</th><th>Used for</th><th></th>' }));
    io.forEach((row, i) => {
      const tr = el('tr');
      [0, 1, 2, 3, 4, 5].forEach(c => {
        const td = el('td'); let ctl;
        if (c === 1 || c === 2) { ctl = el('select', { 'aria-label': ['', 'Direction', 'Type'][c] + ' of signal ' + (i + 1) }); (c === 1 ? ['in', 'out'] : ['analog', 'digital', 'serial']).forEach(o => ctl.appendChild(el('option', { value: o, text: o }))); ctl.value = row[c]; }
        else { ctl = el('input', { type: 'text', 'aria-label': ['Signal', '', '', 'Range or form', 'Rate', 'Used for'][c] + ' ' + (i + 1) }); ctl.value = row[c]; }
        ctl.addEventListener('input', () => { row[c] = ctl.value; persist(); }); ctl.addEventListener('change', () => { row[c] = ctl.value; persist(); });
        td.appendChild(ctl); tr.appendChild(td);
      });
      const td = el('td'); const b = el('button', { type: 'button', text: 'Delete', 'aria-label': 'Delete signal ' + (i + 1) }); b.addEventListener('click', () => { io.splice(i, 1); persist(); drawIo(); }); td.appendChild(b); tr.appendChild(td); t.appendChild(tr);
    });
    host.appendChild(t);
    const n = k => io.filter(r => r[1] === k).length; host.appendChild(el('p', { class: 'note', text: io.length + ' signals: ' + n('in') + ' inputs (' + io.filter(r => r[1] === 'in' && r[2] === 'analog').length + ' analog) and ' + n('out') + ' outputs.' }));
  }
  function drawFw() {
    const host = $('#o-fw'); if (!host) return; host.innerHTML = '';
    const t = el('table', { class: 'data' }); t.appendChild(el('tr', { html: '<th>Module</th><th>What it does</th><th>Status</th>' }));
    (S.sys.app === 'srm' ? M.control.srm.FW : M.control.FW).forEach(m => {
      const tr = el('tr', { html: '<td>' + esc(m[0]) + '</td><td>' + esc(m[1]) + '</td>' }), td = el('td'), sl = el('select', { 'aria-label': 'Status of ' + m[0] });
      ['proposed', 'agreed', 'written', 'tested'].forEach(o => sl.appendChild(el('option', { value: o, text: o }))); sl.value = S.notes.fw[m[0]] || 'proposed'; sl.addEventListener('change', () => { S.notes.fw[m[0]] = sl.value; persist(); });
      td.appendChild(sl); tr.appendChild(td); t.appendChild(tr);
    });
    host.appendChild(t);
  }
  let simS = { state: 'OFF', knob: 50 }, simLog = [];
  function simEv(ev) { const p = Object.assign({}, M.control.defaults, S.ctl), after = simS.state; simS = M.control.step(simS, ev, p); simLog.push({ ev: ev, from: after, to: simS.state, note: simS.note }); if (simLog.length > 12) simLog.shift(); drawSim(); }
  function drawSim() {
    const host = $('#o-sim'); if (!host) return;
    if (host.dataset.built !== '1') {
      host.dataset.built = '1';
      const bar = el('div', { class: 'row' });
      [['Power restored after an outage', { t: 'powerRestored' }], ['Switch on', { t: 'switchOn' }], ['Switch off', { t: 'switchOff' }], ['Mains lost', { t: 'mainsLost' }], ['Fault', { t: 'fault' }], ['Clear fault', { t: 'clear' }], ['Place a suitable vessel', { t: 'vessel', v: 'good' }], ['Place an unsuitable utensil', { t: 'vessel', v: 'bad' }], ['Lift the vessel', { t: 'vessel', v: 'none' }]].forEach(b => { const x = el('button', { type: 'button', text: b[0] }); x.addEventListener('click', () => simEv(Object.assign({}, b[1], b[1].v === 'good' ? { after: +($('#sim-after').value || 0) } : {}))); bar.appendChild(x); });
      host.appendChild(bar);
      const kr = el('div', { class: 'row' }); const kl = el('label', { class: 'fld' }, [el('span', { text: 'Knob position' })]); const k = el('input', { type: 'range', id: 'sim-knob', min: '0', max: '100', value: String(simS.knob), 'aria-label': 'Knob position' }); k.addEventListener('change', () => simEv({ t: 'knob', v: +k.value })); k.addEventListener('input', () => { $('#sim-kv').textContent = k.value + '%'; }); kl.appendChild(k); kl.appendChild(el('i', { id: 'sim-kv', text: simS.knob + '%' })); kr.appendChild(kl);
      kr.appendChild(el('label', { class: 'fld', for: 'sim-after' }, [el('span', { text: 'Seconds since the vessel was lifted (for placing it back)' }), el('input', { id: 'sim-after', type: 'number', value: '0', min: '0' })]));
      const rs = el('button', { type: 'button', text: 'Reset the test' }); rs.addEventListener('click', () => { simS = { state: 'OFF', knob: 50 }; simLog = []; $('#sim-knob').value = 50; $('#sim-kv').textContent = '50%'; drawSim(); }); kr.appendChild(rs);
      host.appendChild(kr); host.appendChild(el('div', { id: 'sim-out' }));
    }
    const st = simS.state; $('#sim-out').innerHTML = '<p><b>State:</b> ' + esc(M.control.STATES[st]) + ' ' + badge(simS.heat ? 'warn' : 'ok', simS.heat ? 'heater ON' : 'heater off') + '</p>' + (simLog.length ? '<table class="data"><tr><th>Event</th><th>From</th><th>To</th><th>Why</th></tr>' + simLog.slice().reverse().map(l => '<tr><td>' + esc(l.ev.t + (l.ev.v != null ? ' ' + l.ev.v : '')) + '</td><td>' + esc(l.from) + '</td><td>' + esc(l.to) + '</td><td>' + esc(l.note) + '</td></tr>').join('') + '</table>' : '<p class="note">Press an event to start. The heater can only turn on after power appears, the knob is taken low, then raised with a suitable vessel on the coil.</p>');
  }
  function drawUt() {
    const host = $('#o-ut'); if (!host) return; host.innerHTML = '';
    const t = el('table', { class: 'data' }); t.appendChild(el('tr', { html: '<th>Utensil class</th><th>Reflected resistance, x entered</th><th>Inductance, x entered</th><th>Allowed</th><th></th>' }));
    S.ctl.utensils.forEach((u, i) => {
      const tr = el('tr'); const mk = (c, type) => { const td = el('td'), x = el('input', { type: type, 'aria-label': ['Class', 'Resistance multiplier', 'Inductance multiplier'][c] + ' ' + (i + 1) }); x.value = u[c]; x.addEventListener('input', () => { u[c] = type === 'number' ? parseFloat(x.value) : x.value; if (type === 'number' && !isFinite(u[c])) u[c] = 0; update(); }); td.appendChild(x); tr.appendChild(td); };
      mk(0, 'text'); mk(1, 'number'); mk(2, 'number');
      const td = el('td'), sl = el('select', { 'aria-label': 'Allowed ' + (i + 1) }); [[1, 'allowed'], [0, 'refused']].forEach(o => sl.appendChild(el('option', { value: o[0], text: o[1] }))); sl.value = u[3] ? 1 : 0; sl.addEventListener('change', () => { u[3] = +sl.value; update(); }); td.appendChild(sl); tr.appendChild(td);
      const td2 = el('td'), b = el('button', { type: 'button', text: 'Delete', 'aria-label': 'Delete class ' + (i + 1) }); b.addEventListener('click', () => { S.ctl.utensils.splice(i, 1); drawUt(); update(); }); td2.appendChild(b); tr.appendChild(td2); t.appendChild(tr);
    });
    host.appendChild(t);
    const add = el('button', { type: 'button', id: 'ut-add', text: 'Add a utensil class' }); add.addEventListener('click', () => { S.ctl.utensils.push(['New class', 1, 1, 0]); drawUt(); update(); }); host.appendChild(add);
  }
  function drawNotes() {
    const host = $('#o-ctl'); if (!host || !E.ctl) { if ($('#v-notes') && !host && S.sys.app === 'ind' && !$('#o-io')) buildNotes(); return; }
    const o = E.ctl.outputs;
    let h = '<h4>What the setpoint does to the stage</h4><table class="data"><tr><th>Knob position</th><th>Power</th><th>Frequency (nominal bus)</th><th>Frequency step per timer count</th><th>Power step per count</th></tr>';
    o.rows.forEach(r => { h += '<tr><td>' + r.sp + '%</td><td>' + fmt(r.P, 4) + ' W</td><td>' + (r.f ? si(r.f, 'Hz') : 'not reachable') + '</td><td>' + (r.df != null ? fmt(r.df, 3) + ' Hz' : '–') + '</td><td>' + (r.step != null ? fmt(r.step, 3) + '%' : '–') + '</td></tr>'; });
    h += '</table>' + kv([['Lowest power frequency control can hold', fmt(o.Pfloor, 4), 'W, at the highest frequency and bus'], ['Highest power available at low bus', fmt(o.PmaxLo, 4), 'W'], ['Setpoint converter step', fmt(o.adcStep, 3), 'W per count (' + fmt(o.adcStepPct, 3) + '% of full power)'], ['Timer clock used', fmt(o.fclk / 1e6, 4), 'MHz effective']]);
    h += '<h4>Checks</h4><ul class="checks">' + checksHtml(E.ctl.checks.filter(c => /^ctl\.(floor|max|step|noise)$/.test(c.id))) + '</ul><p class="note">Draft: first-harmonic power model of the stage and ideal timer quantisation. Loop dynamics, the setpoint filter and the pan changing the resonance are not modelled.</p>';
    host.innerHTML = h;
    const v = E.ctl.vessel, vh = $('#o-vessel');
    if (v && vh) {
      let t = '<h4>What each utensil does to the stage</h4><table class="data"><tr><th>Utensil class</th><th>Resistance seen by the probe</th><th>Coil inductance</th><th>Refused by</th><th>Probe current</th><th>If heated at the full-power frequency</th><th>Coil current then</th></tr>';
      v.rows.forEach(r => { t += '<tr><td>' + esc(r.name) + ' ' + badge(r.accept ? 'ok' : 'warn', r.accept ? 'allowed' : 'refused') + '</td><td>' + fmt(r.Rtot, 3) + ' Ω</td><td>' + fmt(r.L, 4) + ' µH</td><td>' + (r.reject ? esc(r.reject.by) + ', ' + fmt(r.reject.margin, 3) + ' ×' : (r.accept ? '–' : '')) + '</td><td>' + fmt(r.Ipk_probe, 3) + ' A</td><td>' + fmt(r.P_heat, 4) + ' W</td><td>' + fmt(r.Ipk_work, 3) + ' A</td></tr>'; });
      t += '</table><h4>Checks</h4><ul class="checks">' + checksHtml(E.ctl.checks.filter(c => /^ctl\.(detect|phase|remove)$/.test(c.id))) + '</ul><p class="note">Draft. Presence is read from the impedance the coil sees (current amplitude and its phase against the drive): its real part is the resistance, and its reactance gives the inductance once the resonant capacitor is subtracted. A pan is accepted only if its resistance is at least the weakest accepted one and its inductance lies in the accepted range (widened by the capacitor tolerance). "Refused by" names the test that rejects each refused class with the most margin. Load the field-model result on this tab to replace assumed utensil data with computed values. Continuous presence checking while heating uses the same measurement, and a sudden rise in current is also caught by the hardware over-current trip.</p>';
      vh.innerHTML = t;
    }
  }

  // ---- Failures and fixes: each failing or open item, with the inputs that fix it editable right below
  const P = {
    'pfc.boost': [['sys.link.Vnom', 'DC link nominal', 'V'], ['sys.src.Vmax', 'Mains maximum', 'V rms']],
    'pfc.hiline': [['sys.link.Vnom', 'DC link nominal', 'V'], ['sys.src.Vmax', 'Mains maximum', 'V rms']],
    'pfc.ripple': [['pfc.Cbulk_mF', 'Bulk capacitance', 'mF'], ['pfc.tolC', 'Capacitor tolerance', '%'], ['pfc.ripple_V', 'Ripple allowed', 'V pk-pk']],
    'pfc.hold': [['pfc.Cbulk_mF', 'Bulk capacitance', 'mF'], ['pfc.tolC', 'Capacitor tolerance', '%'], ['sys.holdMs', 'Hold-up time', 'ms'], ['pfc.Vhold_min', 'Lowest bus voltage after hold-up', 'V']],
    'pfc.vds': [['pfc.VdsRating', 'Switch voltage rating', 'V'], ['pfc.derate', 'Derating limit', '%'], ['pfc.overshoot', 'Bus overshoot', '%']],
    'pfc.L': [['pfc.rippleRatio', 'Per-phase ripple', '%'], ['pfc.fsw', 'Switching frequency', 'kHz'], ['pfc.phases', 'Interleaved phases', '']],
    'fb.dcm': [['flyback.Dmax', 'Duty at minimum input', ''], ['flyback.Vr', 'Reflected voltage', 'V'], ['flyback.fsw', 'Switching frequency', 'kHz']],
    'fb.vds': [['flyback.Vr', 'Reflected voltage', 'V'], ['flyback.clampFactor', 'Clamp factor', ''], ['flyback.VdsRating', 'Switch voltage rating', 'V']],
    'fb.clamp': [['flyback.clampFactor', 'Clamp factor', ''], ['flyback.llkPct', 'Leakage inductance', '% of Lp']],
    'fb.loss': [['flyback.fsw', 'Switching frequency', 'kHz'], ['flyback.Rds_hot', 'Switch Rds(on), hot', 'Ω'], ['flyback.llkPct', 'Leakage inductance', '% of Lp']],
    'fb.cout': [['flyback.ESR_mohm', 'Output capacitor ESR', 'mΩ'], ['flyback.ripple_mV', 'Ripple allowed', 'mV']],
    'srm.flux': [['srm.q', 'Conduction fraction of a stroke', ''], ['sys.link.Vmin', 'DC link minimum', 'V'], ['srm.La_mH', 'Aligned inductance', 'mH'], ['srm.rpm', 'Rated speed', 'rpm']],
    'srm.hold': [['sys.link.Vmin', 'DC link minimum', 'V'], ['srm.Rph', 'Phase resistance', 'Ω'], ['srm.Lu_mH', 'Unaligned inductance', 'mH'], ['srm.La_mH', 'Aligned inductance', 'mH']],
    'srm.chop': [['srm.dI', 'Hysteresis band', 'A']],
    'srm.vds': [['srm.VdsRating', 'Switch voltage rating', 'V'], ['srm.derate', 'Derating limit', '%'], ['srm.overshoot', 'Overshoot', '%']],
    'srm.id': [['srm.IdRating', 'Switch current rating', 'A'], ['srm.derate', 'Derating limit', '%']],
    'srm.icap': [['srm.IcapRating', 'Link capacitor rms current rating', 'A']],
    'srm.ripple': [['srm.Clink_uF', 'Link capacitance at the legs', 'µF'], ['srm.ripple_pct', 'Link droop allowed', '%']],
    'srm.loss': [['srm.Rds', 'Rds(on) hot', 'Ω'], ['srm.dI', 'Hysteresis band', 'A'], ['srm.Vf', 'Diode drop', 'V']],
    'srm.cu': [['srm.Rph', 'Phase resistance', 'Ω'], ['srm.Pfe_W', 'Iron, friction and windage loss', 'W']],
    'srm.ilim': [['srm.ILimit_A', 'Current trip setting', 'A']],
    'hb.power': [['hbres.Rwork', 'Workpiece resistance', 'Ω'], ['hbres.L_uH', 'Coil inductance', 'µH'], ['hbres.C_uF', 'Resonant capacitor', 'µF']],
    'hb.auth': [['hbres.C_uF', 'Resonant capacitor', 'µF'], ['hbres.L_uH', 'Coil inductance', 'µH'], ['hbres.fLoRatio', 'Lowest frequency over resonance', ''], ['hbres.Rcoil', 'Coil winding resistance', 'Ω']],
    'hb.freq': [['hbres.C_uF', 'Resonant capacitor', 'µF'], ['hbres.fmax', 'Highest frequency allowed', 'kHz'], ['hbres.fLoRatio', 'Lowest frequency over resonance', '']],
    'hb.zvs': [['hbres.td_ns', 'Dead time', 'ns'], ['hbres.Qoss_nC', 'Switch output charge', 'nC'], ['hbres.fLoRatio', 'Lowest frequency over resonance', '']],
    'hb.vds': [['hbres.VdsRating', 'Switch voltage rating', 'V'], ['hbres.derate', 'Derating limit', '%'], ['hbres.overshoot', 'Overshoot', '%']],
    'hb.id': [['hbres.IdRating', 'Switch current rating', 'A'], ['hbres.derate', 'Derating limit', '%']],
    'hb.vc': [['hbres.VcRating', 'Capacitor voltage rating', 'V'], ['hbres.derate', 'Derating limit', '%']],
    'hb.ic': [['hbres.IcRating', 'Capacitor rms current rating', 'A'], ['hbres.derate', 'Derating limit', '%']],
    'hb.vcoil': [['hbres.Vcoil_limit', 'Coil insulation limit', 'V']],
    'emi.dm': [['emi.stages', 'Stages', ''], ['emi.Ldm_uH', 'Inductance per stage', 'µH'], ['emi.Cx_uF', 'X capacitance per stage', 'µF'], ['emi.cancel_dB', 'Interleaving cancellation credited', 'dB'], ['emi.margin_dB', 'Margin required', 'dB']],
    'emi.leak': [['emi.Cy_nF', 'Y capacitance, total', 'nF'], ['emi.leakLimit_mA', 'Leakage limit', 'mA']],
    'emi.dis': [['emi.Rdis_kohm', 'X discharge resistor', 'kΩ'], ['emi.tDis_s', 'Discharge time', 's'], ['emi.vDis', 'Discharge voltage', 'V']],
    'emi.disstd': [['emi.tDis_s', 'Discharge time', 's'], ['emi.vDis', 'Discharge voltage', 'V']],
    'emi.inrush': [['emi.ntcR', 'Limiter resistance, cold', 'Ω'], ['emi.inrushLimit', 'Inrush peak limit', 'A']],
    'emi.ntcj': [['emi.ntcJ', 'Limiter energy rating', 'J']],
    'emi.mova': [['emi.movA', 'Varistor surge-current rating', 'A'], ['emi.surge_kV', 'Surge level', 'kV']],
    'emi.movv': [['emi.movVac', 'Varistor continuous rating', 'V ac']],
    'emi.clamp': [['emi.movClamp', 'Varistor clamp voltage', 'V'], ['emi.downV', 'Voltage rating of parts behind it', 'V']],
    'emi.line': [['emi.breaker_A', 'Supply rating', 'A'], ['sys.src.Vmin', 'Mains minimum', 'V rms']],
    'emi.bypass': [],
    'ctl.detect': [['ctl.detectMargin', 'Separation wanted', 'ratio'], ['ctl.fProbe_kHz', 'Probe frequency', 'kHz'], ['ctl.Vprobe_V', 'Probe bus voltage', 'V']],
    'ctl.phase': [['ctl.fProbe_kHz', 'Probe frequency', 'kHz'], ['ctl.timer_MHz', 'PWM timer clock', 'MHz'], ['ctl.hires', 'High-resolution timer factor', 'x']],
    'ctl.remove': [['ctl.removalCut_ms', 'Stop within', 'ms']],
    'ctl.floor': [['ctl.PsetMin_W', 'Lowest power the user can ask for', 'W'], ['hbres.fmax', 'Highest frequency allowed', 'kHz']],
    'ctl.max': [['ctl.PsetMax_W', 'Highest power the user can ask for', 'W']],
    'ctl.step': [['ctl.timer_MHz', 'PWM timer clock', 'MHz'], ['ctl.hires', 'High-resolution timer factor', 'x'], ['ctl.stepTarget_pct', 'Largest acceptable step', '%']],
    'ctl.noise': [['ctl.hyst_pct', 'Hysteresis', '%'], ['ctl.adcBits', 'Converter resolution', 'bits'], ['ctl.noise_lsb', 'Setpoint noise', 'counts']],
    'sys.eff': [['sys.effTarget', 'Overall efficiency target', '0 to 1']]
  };
  P['hb.model'] = []; P['emi.cm'] = []; P['emi.band'] = [['pfc.fsw', 'PFC switching frequency', 'kHz']];
  let failN = 0;
  function failEditors(t) {
    const list = t.implaus ? [[t.path, t.label, t.unit]] : (P[t.id] || []); if (!list.length) return null; failN++;
    const row = el('div', { class: 'row' }); list.forEach(f => row.appendChild(input(f[0], f[1], f[2], { prefix: 'x' + failN + '-' }))); return row;
  }
  function buildFail() { const p = $('#v-failures'); p.innerHTML = ''; p.appendChild(el('div', { id: 'o-fail' })); }
  function drawFail() {
    const host = $('#o-fail'); if (!host) return;
    const active = document.activeElement, keep = active && host.contains(active) ? active.id : null, pos = keep ? active.selectionStart : null;
    const items = E.todo.filter(t => !t.implaus).sort((a, b) => (a.level === 'bad' ? 0 : 1) - (b.level === 'bad' ? 0 : 1)), imp = E.todo.filter(t => t.implaus);
    host.innerHTML = ''; failN = 0;
    const nb = items.filter(t => t.level === 'bad').length;
    host.appendChild(el('p', { class: 'lead', text: items.length + imp.length ? imp.length + ' unreasonable value(s), ' + nb + ' failing and ' + (items.length - nb) + ' to check for the ' + E.tpl.name + '. Unreasonable values come first, then failures. Under each one are the inputs that move it to pass: change them here and the result updates at once.' : 'Nothing failing or open for the ' + E.tpl.name + '.' }));
    if (imp.length) {
      host.appendChild(el('h3', { text: 'Entered values that look unreasonable (' + imp.length + ')' }));
      host.appendChild(el('p', { class: 'note', text: 'These are more likely a slipped unit or digit than a design choice. Correct each one below; they stay open until the value is inside the usual range.' }));
      imp.forEach(t => { const card = el('div', { class: 'failcard bad', html: '<div class="fh">' + badge('bad', 'check the value') + '</div><div>' + esc(t.msg) + '</div>' }); const ed = failEditors(t); if (ed) card.appendChild(ed); host.appendChild(card); });
    }
    ['bad', 'warn'].forEach(lv => {
      const part = items.filter(t => t.level === lv); if (!part.length) return;
      host.appendChild(el('h3', { text: lv === 'bad' ? 'Failing' : 'To check' }));
      part.forEach(t => {
        const card = el('div', { class: 'failcard ' + lv });
        card.appendChild(el('div', { class: 'fh', html: badge(lv === 'bad' ? 'bad' : 'warn', lv === 'bad' ? 'fail' : 'check') + ' <b>' + esc(t.blockTitle) + '</b>' }));
        card.appendChild(el('div', { text: t.msg }));
        if (t.fix) card.appendChild(el('div', { class: 'fix', html: '<b>To reach pass:</b> ' + esc(t.fix) }));
        const ed = failEditors(t);
        if (ed) { card.appendChild(el('div', { class: 'note', text: 'Change:' })); card.appendChild(ed); }
        else card.appendChild(el('div', { class: 'note', text: t.id === 'emi.cm' ? 'No input moves this: it closes with a measurement.' : 'Edit this on its own tab.' }));
        host.appendChild(card);
      });
    });
    if (E.deferred.length) {
      host.appendChild(el('h3', { text: 'Carried to bring-up (these do not hold the design back)' }));
      E.deferred.forEach(t => host.appendChild(el('div', { class: 'failcard', html: '<b>' + esc(t.blockTitle) + '</b><div>' + esc(t.msg) + '</div><div class="fix"><b>Closed by:</b> ' + esc(t.plan) + '</div>' })));
    }
    if (keep) { const n = document.getElementById(keep); if (n) { n.focus(); try { n.setSelectionRange(pos, pos); } catch (e) { /* number inputs refuse */ } } }
  }

  // ---- Template values: every input still at its template value or blank, bunched together
  function buildTmpl() { const p = $('#v-template'); p.innerHTML = ''; p.appendChild(el('div', { id: 'o-tmpl' })); }
  function drawTmpl() {
    const host = $('#o-tmpl'); if (!host) return;
    const pl = provList(), t = pl.filter(x => x.status !== 'changed');
    const owners = {}; t.forEach(x => { (owners[x.owner] = owners[x.owner] || []).push(x); });
    let h = '<p class="lead">' + t.length + ' of ' + pl.length + ' inputs for the ' + esc(E.tpl.name) + ' are still template values or blank, grouped by who supplies them. Each line says where the value comes from.</p>';
    Object.keys(owners).forEach(o => {
      h += '<h3>' + esc(o) + '</h3><table class="data"><tr><th>Input</th><th>Now</th><th>Status</th><th>How to get it</th></tr>' + owners[o].map(x => '<tr><td>' + esc(x.label) + (x.unit ? ' (' + esc(x.unit) + ')' : '') + '</td><td>' + (x.value == null ? '–' : fmt(x.value, 4)) + '</td><td>' + badge('warn', x.status) + '</td><td>' + esc(x.how) + '</td></tr>').join('') + '</table>';
    });
    host.innerHTML = h;
  }

  // ---- Dry run
  const COMMON = [
    ['pfc.Cbulk_mF', 'PFC bulk capacitance', 'mF', 'Aman', 'Chosen from the capacitor catalogue against the ripple and hold-up needs'],
    ['pfc.VdsRating', 'PFC switch voltage rating', 'V', 'Aman', 'From the chosen device datasheet'],
    ['flyback.llkPct', 'Flyback leakage inductance', '% of Lp', 'Aman', 'Measure on the wound transformer (short the secondary)'],
    ['flyback.Rds_hot', 'Flyback switch Rds(on), hot', 'Ω', 'Aman', 'Datasheet value at the operating temperature'],
    ['flyback.ESR_mohm', '18 V capacitor ESR', 'mΩ', 'Aman', 'Datasheet at the switching frequency'],
    ['emi.ntcR', 'Inrush limiter cold resistance', 'Ω', 'Aman', 'From the chosen limiter datasheet'],
    ['emi.ntcJ', 'Inrush limiter energy rating', 'J', 'Aman', 'Datasheet'],
    ['emi.movA', 'Varistor surge-current rating', 'A', 'Aman', 'Datasheet'],
    ['emi.dcr_mohm', 'Filter choke resistance', 'mΩ', 'Aman', 'Datasheet or measurement of the chosen chokes'],
    ['sys.effTarget', 'Overall efficiency target', '0 to 1', 'Aman', 'Product requirement']
  ];
  const HEATER = [
    ['hbres.L_uH', 'Coil inductance with the workpiece', 'µH', 'Vaidahi', 'LCR meter at the working frequency, workpiece in place'],
    ['hbres.Rwork', 'Resistance reflected by the workpiece', 'Ω', 'Vaidahi', 'Same measurement: the series resistance minus the empty-coil value'],
    ['hbres.Rcoil', 'Coil winding resistance', 'Ω', 'Vaidahi', 'LCR meter on the empty coil at the working frequency'],
    ['hbres.C_uF', 'Resonant capacitor', 'µF', 'Vaidahi', 'Chosen film capacitor, measured value'],
    ['hbres.Rds', 'Switch Rds(on), hot', 'Ω', 'Vaidahi', 'Datasheet of the chosen switch'],
    ['hbres.Qoss_nC', 'Switch output charge', 'nC', 'Vaidahi', 'Datasheet'],
    ['hbres.tf_ns', 'Switch fall time', 'ns', 'Vaidahi', 'Datasheet at the operating current'],
    ['hbres.ESRc_mohm', 'Resonant capacitor ESR', 'mΩ', 'Vaidahi', 'Datasheet at the operating frequency'],
    ['hbres.IdRating', 'Switch current rating', 'A', 'Vaidahi', 'Datasheet, at the case temperature expected'],
    ['hbres.VcRating', 'Capacitor voltage rating', 'V', 'Vaidahi', 'Datasheet'],
    ['hbres.IcRating', 'Capacitor rms current rating', 'A', 'Vaidahi', 'Datasheet at the operating frequency'],
    ['hbres.Vcoil_limit', 'Coil insulation limit', 'V', 'Vaidahi', 'Coil construction']
  ];
  const SRMLIST = [
    ['srm.Lu_mH', 'Unaligned phase inductance', 'mH', 'Sharat', 'Pre-design workbench or FE result; later an LCR meter at the unaligned rotor position'],
    ['srm.La_mH', 'Aligned phase inductance, unsaturated', 'mH', 'Sharat', 'Same source, rotor aligned, low current'],
    ['srm.ksatA', 'Aligned inductance at peak current, fraction', '', 'Sharat', 'FE flux-linkage curve at the peak current, or a measurement with the rotor locked aligned'],
    ['srm.ku', 'Energy utilisation of the inductance rise', '', 'Sharat', 'Energy per stroke from the FE flux-linkage loop divided by the ideal value'],
    ['srm.Rph', 'Phase resistance, hot', 'Ω', 'Sharat', 'Pre-design workbench, then measured at winding temperature'],
    ['srm.Pfe_W', 'Iron, friction and windage loss', 'W', 'Sharat', 'Workbench loss breakdown at 3000 rpm (iron from the FEMM cycle run)'],
    ['srm.q', 'Conduction fraction of a stroke', '', 'Sharat', 'Chosen turn-on and turn-off angles in the commutation scheme'],
    ['srm.Clink_uF', 'Link capacitance at the legs', 'µF', 'Sharat', 'Chosen film capacitor, from the board'],
    ['srm.Rds', 'Switch Rds(on), hot', 'Ω', 'Sharat', 'Datasheet of the switch on the board'],
    ['srm.Vf', 'Diode forward drop', 'V', 'Sharat', 'Datasheet at the peak current'],
    ['srm.Eon_uJ', 'Switch turn-on energy', 'µJ', 'Sharat', 'Datasheet at the bus voltage and the peak current'],
    ['srm.Eoff_uJ', 'Switch turn-off energy', 'µJ', 'Sharat', 'Datasheet at the bus voltage and the peak current'],
    ['srm.IdRating', 'Switch current rating', 'A', 'Sharat', 'Datasheet at the case temperature expected'],
    ['srm.VdsRating', 'Switch voltage rating', 'V', 'Sharat', 'Datasheet of the switch on the board'],
    ['srm.IcapRating', 'Link capacitor rms current rating', 'A', 'Sharat', 'Datasheet at the ripple frequency'],
    ['srm.ILimit_A', 'Current trip setting', 'A', 'Sharat', 'Set in the protection circuit or the firmware']
  ];
  function provList() {
    const f = fresh(), list = [];
    const mk = (r, extra) => { const v = get(S, r[0]), d = get(f, r[0]); const entered = v != null && isFinite(v); const imp = r[0].indexOf('srm.') === 0 && S.srm && S.srm.wbSet && S.srm.wbSet.indexOf(r[0].slice(4)) >= 0; const same = entered && !imp && d != null && v === d; list.push({ label: r[1], unit: r[2], owner: r[3], how: r[4], value: v, status: !entered ? 'not entered' : (same ? 'template value' : 'changed') }); };
    if (S.sys.app === 'ind') HEATER.forEach(mk);
    if (S.sys.app === 'srm') SRMLIST.forEach(mk);
    COMMON.forEach(mk);
    const R = M.requirements, app = R.APPS.find(a => a.id === S.sys.app);
    R.RAILS.forEach(r => { const v = S.req.loads[app.id] && S.req.loads[app.id][r.id]; const ok = v != null && isFinite(v); list.push({ label: r.name + ' load', unit: 'mA', owner: app.owner, how: 'Measure on a prototype, or add the datasheet currents of the parts on the rail', value: v, status: ok ? 'changed' : 'not entered' }); });
    return list;
  }
  const RUNSHEET = [
    ['Vaidahi', 'Measure the coil with the workpiece in place and enter L and the resistances on the Half-bridge tab.'],
    ['Vaidahi', 'Choose the switch and the resonant capacitor; enter their ratings and datasheet values on the same tab.'],
    ['Vaidahi', 'Enter the rail currents of the heater control board under Auxiliary supply, Loads.'],
    ['Aman', 'Confirm the mains range, the efficiency target and the supply rating on the System tab; choose the inrush limiter and varistor and enter their ratings on the filter tab.'],
    ['Aman', 'Export the auxiliary-supply job from Magnetics hand-off, run om_runner.py on your computer, and load the result.'],
    ['Aman', 'Read the list on the System tab, and for each open item decide: change the design, or accept it with a reason written down.'],
    ['Everyone', 'Compare what the workbench predicts with the first bench measurements and record the differences: they are what raises a model from Draft.']
  ];
  const RUNSHEET_SRM = [
    ['Sharat', 'Enter the machine inductances, phase resistance and efficiency from the pre-design workbench on the SRM phase legs tab.'],
    ['Sharat', 'Enter the devices on the board (switch, diode, link capacitor) with their datasheet values and ratings.'],
    ['Sharat', 'Confirm the topology: the bridge is six half-bridges (12 switches) for 3 H-bridges or 4 phases, but the board file shows nine switch packages and eleven gate drivers; confirm the count and which legs serve which phases.'],
    ['Sharat', 'Enter the rail currents of the control and driver circuits under Auxiliary supply, Loads.'],
    ['Aman', 'Read the list on the System tab, and for each open item decide: change the design, or accept it with a reason written down.'],
    ['Everyone', 'Compare what the workbench predicts with the first bench measurements and record the differences.']
  ];
  function snapshotText() {
    const L = []; L.push('Dry-run snapshot: ' + S.name + ' (' + E.tpl.name + ')');
    L.push('Output ' + fmt(E.Pout, 4) + ' W; power at the DC link ' + fmt(E.Plink, 4) + ' W; ' + E.gate.pass + ' of ' + E.gate.of + ' sections passing.');
    E.blocks.forEach(b => L.push('- ' + b.title + ': ' + b.status + (b.model ? ' (' + b.model.status + ' model)' : ' (not built)') + '. ' + (b.summary || '')));
    if (E.implaus.length) { L.push('Entered values that look unreasonable:'); E.implaus.forEach(v => L.push('- ' + v.label + ': ' + fmt(v.value, 4) + (v.unit ? ' ' + v.unit : ''))); }
    L.push('Open items:'); E.todo.forEach((t, i) => L.push((i + 1) + '. [' + (t.level === 'bad' ? 'fail' : 'check') + '] ' + t.blockTitle + ': ' + t.msg + (t.fix ? ' To reach pass: ' + t.fix : '')));
    if (E.deferred.length) { L.push('Carried to bring-up:'); E.deferred.forEach(t => L.push('- ' + t.blockTitle + ': ' + t.plan)); }
    L.push('Inputs still at template value or not entered:'); provList().filter(x => x.status !== 'changed').forEach(x => L.push('- ' + x.label + ' (' + x.owner + '): ' + x.status));
    return L.join('\n');
  }
  function buildDry() {
    const p = $('#v-dryrun'); p.innerHTML = '';
    p.appendChild(el('p', { class: 'lead', text: 'A dry run takes the workbench from template values to real ones, one application at a time. This page lists who enters what, which inputs are still template values, and a snapshot of the current results to paste into notes or a review. The Failures and fixes and Template values tabs hold the working lists.' }));
    p.appendChild(el('h3', { text: 'Run sheet' })); p.appendChild(el('div', { id: 'o-run' }));
    p.appendChild(el('h3', { text: 'Snapshot' }));
    p.appendChild(el('textarea', { id: 'dry-snap', rows: '12', readonly: 'readonly', 'aria-label': 'Dry-run snapshot' }));
    const b = el('button', { type: 'button', id: 'dry-copy', text: 'Copy snapshot' }); b.addEventListener('click', () => { const t = $('#dry-snap'); t.select(); let ok = false; try { ok = navigator.clipboard && navigator.clipboard.writeText(t.value); } catch (e) { /* refused */ } try { if (!ok) document.execCommand('copy'); } catch (e) { /* refused */ } $('#dry-copy').textContent = 'Copied (or select the text and copy)'; setTimeout(() => $('#dry-copy').textContent = 'Copy snapshot', 2500); });
    p.appendChild(b);
  }
  function drawDry() {
    if (!$('#o-run')) return;
    $('#o-run').innerHTML = '<ol class="todo">' + (S.sys.app === 'ind' ? RUNSHEET : S.sys.app === 'srm' ? RUNSHEET_SRM : [['Aman', 'Work through the inputs below for this application, then read the list on the System tab.']]).map(r => '<li class="ok"><b>' + esc(r[0]) + '</b>: ' + esc(r[1]) + '</li>').join('') + '</ol>';
    $('#dry-snap').value = snapshotText();
  }

  // ---- Next stages
  function buildNext() {
    const p = $('#v-next'); p.innerHTML = '';
    p.appendChild(el('p', { class: 'lead', text: 'The stages after system design. Each opens only when the one before has passed, so nothing is selected, drawn or laid out on top of an unresolved design.' }));
    p.appendChild(el('div', { id: 'o-next' }));
    p.appendChild(el('h3', { text: 'Parts requirements for component selection' }));
    p.appendChild(el('p', { class: 'note', html: 'What every part must withstand, from this study, with the rule behind each limit. Save the file and run <code>uv run python select_parts.py &lt;file&gt;</code> in the <code>parts</code> folder: it searches the vendors and proposes parts for an engineer to approve. The file can be written at any time, but parts chosen while checks are open may have to change.' }));
    const pb = el('button', { type: 'button', id: 'parts-save', text: 'Save parts requirements' });
    pb.addEventListener('click', () => { const r = M.partsreq.build(E, S, { date: new Date().toISOString().slice(0, 10) }); const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([JSON.stringify(r, null, 1)], { type: 'application/json' })); a.download = (S.name || 'study').replace(/[^\w.-]+/g, '-') + '.parts.json'; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 0); });
    p.appendChild(pb);
    p.appendChild(el('div', { id: 'o-parts', class: 'out' }));
  }
  function drawParts() {
    const box = $('#o-parts'); if (!box) return;
    const r = M.partsreq.build(E, S, {});
    if (!r.parts.length) { box.innerHTML = '<p class="note">' + esc(r.status) + '</p>'; return; }
    const u = k => (k.match(/_(F|H)$/) || [])[1], val = (k, x) => u(k) ? si(x, u(k)) : fmt(x, 4);
    const lim = q => Object.keys(q).map(k => { const v = q[k]; return esc(k) + ' ' + (v.oneOf ? 'one of ' + v.oneOf.join(', ') : [v.min != null ? '≥ ' + val(k, v.min) : '', v.max != null ? '≤ ' + val(k, v.max) : ''].filter(Boolean).join(', ')); }).join('<br>');
    box.innerHTML = '<div style="overflow-x:auto"><table class="data"><tr><th>Ref</th><th>Part</th><th>Qty</th><th>Must meet</th></tr>' + r.parts.map(x => '<tr><td>' + esc(x.ref) + '</td><td>' + esc(x.desc) + (x.custom ? ' ' + badge('warn', 'made, not bought') : '') + '</td><td>' + (x.parallel ? 'as needed' : x.qty) + '</td><td>' + lim(x.require) + '</td></tr>').join('') + '</table></div>' + (r.open_checks ? '<p class="note">' + r.open_checks + ' checks are still open in this study: parts chosen now may change.</p>' : '');
  }
  const STAGES = [
    ['System design', 'Every block passes its checks and the system checks pass. This is the stage in progress.', ['The block models agree with their references', 'No fail or check outstanding in the list on the System tab']],
    ['Component selection', 'Parts chosen automatically in this order of preference: LCSC, then Digi-Key, then Mouser. A custom inductor only for the special cases that OpenMagnetics flags.', ['Each part meets the derated stress for its role', 'Availability, price and footprint recorded with the source and date', 'Constraint: vendor catalogues need their own API access or an exported parts list; this page cannot fetch them, so this stage runs as a local script on your computer, like the OpenMagnetics runner. Keys stay with you.']],
    ['Schematic acceptance', 'The schematic is generated in KiCad from the selected parts and accepted by a named engineer against a checklist.', ['Electrical rules check clean', 'Every net and value traces to a block result', 'Sign-off recorded by a person']],
    ['PCB placement and routing', 'Placement and routing against the layout rules for each switching cell, with EMI-driven constraints.', ['Hot-loop area, creepage and clearance, return-path and decoupling rules checked', 'Design rules check clean', 'Review by a named engineer']],
    ['Bring-up and tuning', 'A bring-up document: power-up sequence, sequential tests with expected values and limits. Measured results come back into the workbench to tune the models and requalify the system and application.', ['First power-up and anything on mains stays with a named person', 'Each test has an expected value from the models', 'Measured values update the model status from Draft toward Bench-validated']]
  ];
  function drawNext() {
    const ready = E.gate.ready; drawParts();
    $('#o-next').innerHTML = '<ol class="stages">' + STAGES.map((s, i) => '<li class="' + (i === 0 ? (ready ? 'done' : 'now') : 'lock') + '"><b>' + (i + 1) + '. ' + esc(s[0]) + '</b> ' + badge(i === 0 ? (ready ? 'ok' : 'warn') : 'warn', i === 0 ? (ready ? 'ready to hand over' : 'in progress') : 'locked') + '<p>' + esc(s[1]) + '</p><ul>' + s[2].map(x => '<li>' + esc(x) + '</li>').join('') + '</ul></li>').join('') + '</ol>' + (ready && E.deferred.length ? '<p class="note">Carried into the bring-up plan: ' + E.deferred.map(t => esc(t.plan)).join(' ') + '</p>' : '');
  }

  // ---- navigation
  let navSig = '';
  function buildNav() {
    const ids = ['system'].concat(E.blocks.map(b => b.id)).concat(E.mech ? ['mech'] : []).concat(['calcs', 'notes', 'failures', 'template', 'dryrun', 'reference', 'next']);
    const sig = ids.join(',');
    if (sig !== navSig) {
      navSig = sig; const bar = $('#tabs'); bar.innerHTML = '';
      ids.forEach(id => { const b = el('button', { type: 'button', 'data-t': id, role: 'tab' }); b.addEventListener('click', () => showView(id)); bar.appendChild(b); });
    }
    document.querySelectorAll('#tabs button').forEach(b => {
      const id = b.dataset.t, blk = id === 'system' ? E.sysBlock : id === 'mech' ? { title: 'Enclosure and heatsink', status: { ok: 'pass', warn: 'check', bad: 'fail' }[AUX.worst(E.mech.checks)] } : E.blocks.find(x => x.id === id);
      const name = id === 'system' ? 'System' : id === 'calcs' ? 'Calculations' : id === 'notes' ? 'Application notes' : id === 'failures' ? 'Failures and fixes' : id === 'template' ? 'Template values' : id === 'dryrun' ? 'Dry run' : id === 'reference' ? 'Reference checks' : id === 'next' ? 'Next stages' : blk.title;
      const st = id === 'reference' || id === 'next' || id === 'dryrun' || id === 'template' || id === 'notes' || id === 'calcs' ? null : id === 'failures' ? (E.todo.some(t => t.level === 'bad') ? 'fail' : E.todo.length ? 'check' : 'pass') : (id === 'system' ? (E.gate.ready ? 'pass' : (E.todo.some(t => t.level === 'bad') ? 'fail' : 'check')) : blk.status);
      b.innerHTML = esc(name) + (st ? ' <span class="dot ' + st + '" title="' + st + '"></span><span class="sr">' + st + '</span>' : '');
    });
    const cur = S._view && ids.indexOf(S._view) >= 0 ? S._view : 'system'; showView(cur, true);
  }
  function showView(id, quiet) {
    if (!document.getElementById('v-' + id)) id = 'system';
    S._view = id;
    document.querySelectorAll('#tabs button').forEach(b => b.setAttribute('aria-selected', b.dataset.t === id));
    document.querySelectorAll('.view').forEach(p => p.hidden = p.id !== 'v-' + id);
    if (!quiet) try { history.replaceState(null, '', '#' + id); } catch (e) { /* sandboxed frame */ }
  }
  // ---- Requirements
  function buildReq() {
    const p = $('#a-req'); p.innerHTML = '';
    p.appendChild(el('p', { class: 'lead', html: 'Rail currents in mA for the selected application only. The grey line under each box is the typical range for similar boards (hover for the reasoning): <b>engineering estimates, not measurements</b>, to catch order-of-magnitude slips. Nothing is pre-filled: until at least one load is entered the whole supply is sized on the 30 W placeholder from the requirements document.' }));
    const R = M.requirements, t = el('table', { class: 'grid' });
    const head = el('tr', {}, [el('th', { text: 'Rail' })]);
    R.APPS.filter(a => a.id === S.sys.app).forEach(a => head.appendChild(el('th', { html: esc(a.name) + '<br><small>' + esc(a.owner) + '</small>' })));
    head.appendChild(el('th', { text: 'Regulator' })); t.appendChild(head);
    R.RAILS.forEach(r => {
      const tr = el('tr', {}, [el('th', { text: r.name })]);
      R.APPS.filter(a => a.id === S.sys.app).forEach(a => { const td = el('td'); td.appendChild(input('req.loads.' + a.id + '.' + r.id, '', 'mA', { ph: 'not entered' })); const hn = R.HINTS[a.id][r.id]; td.appendChild(el('div', { class: 'hint', id: 'h-' + a.id + '-' + r.id, title: hn.basis, text: 'typically ' + hn.lo + ' to ' + hn.hi + ' mA' })); tr.appendChild(td); });
      const td = el('td');
      if (r.main) td.textContent = 'flyback output';
      else { const sel = el('select', { id: 'f-reg-' + r.id, 'aria-label': 'Regulator for ' + r.name }); ['buck', 'ldo'].forEach(o => sel.appendChild(el('option', { value: o, text: o === 'buck' ? 'buck' : 'LDO' }))); sel.value = S.req.reg[r.id]; sel.addEventListener('change', () => { S.req.reg[r.id] = sel.value; update(); }); td.appendChild(sel); }
      tr.appendChild(td); t.appendChild(tr);
    });
    p.appendChild(t);
    const g = el('div', { class: 'row' });
    g.appendChild(input('req.placeholderW', 'Placeholder power', 'W')); g.appendChild(input('req.marginPct', 'Margin', '%')); g.appendChild(input('req.buckEta', 'Buck efficiency', '(0 to 1)', { step: '0.01' }));
    p.appendChild(g);
    p.appendChild(el('div', { id: 'o-req', class: 'out' }));
  }
  function drawReq() {
    const r = M.requirements.solve(reqIn()), o = r.outputs;
    let h = '<h3>Envelope (largest load on each rail across the applications)</h3><table class="data"><tr><th>Rail</th><th>Current</th><th>Set by</th><th>Output power</th><th>Drawn from 18 V rail</th></tr>';
    o.rows.forEach(w => { h += '<tr><td>' + esc(w.rail.name) + '</td><td>' + (w.I == null ? 'not entered' : si(w.I, 'A')) + '</td><td>' + (w.by ? esc(M.requirements.APPS.find(a => a.id === w.by).owner) : '') + '</td><td>' + (w.Pout == null ? '' : si(w.Pout, 'W')) + '</td><td>' + (w.Pin == null ? '' : si(w.Pin, 'W') + (w.eta < 1 ? ' (η ' + fmt(w.eta, 2) + ')' : '')) + '</td></tr>'; });
    h += '</table>' + kv([['Net load on the 18 V rail', fmt(o.Pnet, 4) + ' W' + (o.placeholder ? ' (placeholder)' : '')], ['Target with margin', fmt(o.Ptarget, 4) + ' W'], ['Main rail current at target', si(o.Imain, 'A')]]);
    h += '<label class="chk"><input type="checkbox" id="f-useReq"' + (S.useReq ? ' checked' : '') + '> Size the flyback on this target power</label><ul class="checks">' + checksHtml(r.checks) + '</ul>';
    $('#o-req').innerHTML = h;
    $('#f-useReq').addEventListener('change', e => { S.useReq = e.target.checked; update(); });
  }

  // ---- Flyback
  function buildFb() {
    const p = $('#a-fb'); p.innerHTML = '';
    p.appendChild(el('p', { class: 'lead', html: 'Discontinuous-conduction flyback from the 400 V link, sized at the lowest input. <b>Draft</b>: DCM/BCM only; the loss terms are first-pass estimates. Values marked as placeholders are proposals from the requirements document, not measurements.' }));
    const groups = [
      ['Output (the input range comes from the system tab)', [['flyback.Pout', 'Output power (when not linked)', 'W'], ['flyback.Vo', 'Output voltage', 'V'], ['flyback.Vf', 'Rectifier drop', 'V'], ['flyback.eta', 'Target efficiency', '(0 to 1)']]],
      ['Design choices', [['flyback.fsw', 'Switching frequency', 'kHz'], ['flyback.Dmax', 'Duty at minimum input', ''], ['flyback.Vr', 'Reflected voltage', 'V'], ['flyback.clampFactor', 'Clamp / reflected voltage', ''], ['flyback.llkPct', 'Leakage (placeholder)', '% of Lp']]],
      ['Parts and limits', [['flyback.VdsRating', 'Switch rating', 'V'], ['flyback.derate', 'Derating limit', '%'], ['flyback.Rds_hot', 'Rds(on) hot (placeholder)', 'Ω'], ['flyback.tsw', 'Turn-off time (placeholder)', 'ns'], ['flyback.Coss', 'Coss (placeholder)', 'pF'], ['flyback.ripple_mV', '18 V ripple target', 'mV'], ['flyback.ESR_mohm', 'Output capacitor ESR (placeholder)', 'mΩ']]]
    ];
    groups.forEach(g => { p.appendChild(el('h3', { text: g[0] })); const row = el('div', { class: 'row' }); g[1].forEach(f => row.appendChild(input(f[0], f[1], f[2]))); p.appendChild(row); });
    p.appendChild(el('div', { id: 'o-fb', class: 'out' }));
  }
  function drawFb() {
    const p = M.system.effFlyback(S), r = M.flyback.solve(p), o = r.outputs;
    let h = '<h3>Result' + (S.useReq ? ' at ' + fmt(p.Pout, 4) + ' W from the requirements tab' : '') + '</h3>' + kv([
      ['Magnetizing inductance Lp', si(o.Lp, 'H')], ['Turns ratio Np:Ns', fmt(o.n, 4)], ['Input power', fmt(o.Pin, 4), 'W'], ['Loss budget', fmt(o.budget, 3), 'W'],
      ['Switch peak Vds', fmt(o.Vds_pk, 4), 'V (' + fmt(o.VdsRatio * 100, 3) + '% of rating)'], ['Rectifier reverse voltage', fmt(o.PIV, 4), 'V'],
      ['Output capacitance (minimum)', isFinite(o.Cmin) ? si(o.Cmin, 'F') : 'ESR too high', ''], ['ESR limit for the ripple target', fmt(o.ESRmax, 3), 'mΩ']]);
    h += '<h3>Operating points</h3><table class="data"><tr><th>Input</th><th>Mode</th><th>Duty</th><th>Primary peak</th><th>Primary rms</th><th>Secondary peak</th><th>Secondary rms</th><th>Switch + diode + clamp loss</th></tr>';
    o.ops.forEach((q, i) => { h += '<tr><td>' + q.Vin + ' V</td><td>' + q.mode + '</td><td>' + fmt(q.D, 3) + '</td><td>' + fmt(q.Ipk, 3) + ' A</td><td>' + fmt(q.Irms_p, 3) + ' A</td><td>' + fmt(q.Isec_pk, 3) + ' A</td><td>' + fmt(q.Isec_rms, 3) + ' A</td><td>' + fmt(o.loss[i].total, 3) + ' W</td></tr>'; });
    h += '</table><ul class="checks">' + checksHtml(r.checks) + '</ul>';
    const freqs = []; for (let f = S.sweep.lo; f <= S.sweep.hi; f += Math.max(5, (S.sweep.hi - S.sweep.lo) / 30)) freqs.push(Math.round(f));
    const sw = M.flyback.sweepFsw(p, freqs).map(x => ({ x: x.fsw, Lp: x.Lp * 1e6, loss: x.loss, Ipk: x.Ipk }));
    h += '<h3>Frequency sweep</h3><div class="charts">' + lineChart(sw, 'Switching frequency (kHz)', 'Lp and loss', [{ key: 'Lp', label: 'Lp, µH', color: 'var(--acc)', fmt: x => fmt(x, 3) + ' µH' }]) + lineChart(sw, 'Switching frequency (kHz)', 'Switch loss', [{ key: 'loss', label: 'Switch, diode, clamp loss, W', color: 'var(--bad)', fmt: x => fmt(x, 3) + ' W' }]) + '</div>';
    h += '<p class="note">Higher frequency shrinks Lp and the core but raises switching loss; the peak current is set by power, input and duty, not by frequency. Core and winding loss come from the hand-off tab.</p>';
    $('#o-fb').innerHTML = h;
    return r;
  }

  // ---- Hand-off
  function buildOm() {
    const p = $('#a-om'); p.innerHTML = '';
    p.appendChild(el('p', { class: 'lead', html: 'File hand-off to OpenMagnetics. This page cannot call your computer directly, so: (1) copy the job below into a file called <code>job.json</code>; (2) run <code>python om_runner.py job.json</code> on your computer (needs <code>pip install PyOpenMagnetics</code>); (3) load the <code>job.result.json</code> it writes. The search for cores and windings takes about a minute.' }));
    p.appendChild(el('h3', { text: 'Quickest route: one file' }));
    p.appendChild(el('p', { class: 'note', html: 'Copy the whole script below into a file called <code>run_workbench.py</code> and run it (<code>python run_workbench.py</code>). It holds this study\'s job, offers to install PyOpenMagnetics if it is missing, runs the auxiliary-supply transformer and the PFC inductor, and writes a result file next to itself. Then load that file in step 3. Add <code>--no-advise</code> to skip the core search (seconds instead of minutes). OpenMagnetics designs the magnetic parts and returns their waveforms and losses; the switches, control, clamp, thermal design and EMI stay in the workbench.' }));
    p.appendChild(el('textarea', { id: 'om-pkg', rows: '8', readonly: 'readonly', 'aria-label': 'Single-file run package' }));
    const bp = el('button', { type: 'button', id: 'om-pkg-copy', text: 'Copy script' }); bp.addEventListener('click', () => { const t = $('#om-pkg'); t.select(); let ok = false; try { ok = navigator.clipboard && navigator.clipboard.writeText(t.value); } catch (e) { /* refused */ } try { if (!ok) document.execCommand('copy'); } catch (e) { /* refused */ } $('#om-pkg-copy').textContent = 'Copied (or select the text and copy)'; setTimeout(() => $('#om-pkg-copy').textContent = 'Copy script', 2500); });
    p.appendChild(bp);
    p.appendChild(el('h3', { text: 'Or step by step: 1. Job file' }));
    p.appendChild(el('textarea', { id: 'om-job', rows: '10', readonly: 'readonly', 'aria-label': 'Job JSON' }));
    const b = el('button', { type: 'button', id: 'om-copy', text: 'Copy job' }); b.addEventListener('click', () => { const t = $('#om-job'); t.select(); let ok = false; try { ok = navigator.clipboard && navigator.clipboard.writeText(t.value); } catch (e) { /* refused */ } try { if (!ok) document.execCommand('copy'); } catch (e) { /* refused */ } $('#om-copy').textContent = 'Copied (or select the text and copy)'; setTimeout(() => $('#om-copy').textContent = 'Copy job', 2500); });
    p.appendChild(b);
    p.appendChild(el('h3', { text: '2. Runner' }));
    p.appendChild(el('p', { class: 'note', html: 'The runner script is in the project files next to this workbench (<code>runner/om_runner.py</code>). Use <code>--no-advise</code> to skip the core search and get only the inductance and currents in a few seconds.' }));
    p.appendChild(el('h3', { text: '3. Result file' }));
    const fi = el('input', { type: 'file', id: 'om-file', accept: '.json,application/json', 'aria-label': 'Result file' });
    fi.addEventListener('change', () => { const f = fi.files[0]; if (!f) return; const rd = new FileReader(); rd.onload = () => loadResult(String(rd.result)); rd.readAsText(f); });
    p.appendChild(fi);
    p.appendChild(el('p', { class: 'note', text: 'or paste the result JSON here:' }));
    const ta = el('textarea', { id: 'om-paste', rows: '4', 'aria-label': 'Pasted result' }); ta.addEventListener('change', () => loadResult(ta.value)); p.appendChild(ta);
    p.appendChild(el('div', { id: 'o-om', class: 'out' }));
  }
  function loadResult(text) {
    try { S.om = M.handoff.parseResult(text); S.omErr = null; } catch (e) { S.omErr = e.message; }
    drawOm(); persist();
  }
  function drawOm() {
    const pb = E.blocks.filter(b => b.id === 'pfc')[0], fbp = M.system.effFlyback(S);
    const job = M.handoff.buildJob({ name: S.name, flyback: fbp }, M.flyback.solve(fbp).outputs, pb ? M.handoff.pfcSpec(pb.p, pb.res.outputs) : null);
    $('#om-job').value = JSON.stringify(job, null, 1);
    if ($('#om-pkg')) $('#om-pkg').value = M.handoff.packageText(job);
    let h = '';
    if (S.omErr) h += '<p class="err">' + esc(S.omErr) + '</p>';
    if (S.om) {
      let c; try { c = M.handoff.compare({ flyback: M.system.effFlyback(S) }, S.om); } catch (e) { $('#o-om').innerHTML = '<p class="err">' + esc(e.message) + '</p>'; return; }
      if (c.stale) h += '<p class="err">These results were made for ' + fmt(c.Pout, 4) + ' W and the inductance proposed at that time. The study has changed since: export a new job and run it again before relying on this.</p>';
      h += '<h3>Two independent routes</h3><p class="note">OpenMagnetics designed at its own inductance and turns ratio at ' + c.Vin + ' V for ' + fmt(c.Pout, 4) + ' W. The workbench evaluates its own model at the same Lp and n, so the currents are compared like for like.</p>';
      h += '<table class="data"><tr><th>Quantity</th><th>Workbench</th><th>OpenMagnetics</th><th>Difference</th></tr>';
      c.rows.forEach(r => { h += '<tr><td>' + esc(r.name) + '</td><td>' + fmt(r.analytic, 4) + ' ' + r.unit + '</td><td>' + fmt(r.om, 4) + ' ' + r.unit + '</td><td>' + badge(r.level, r.diffPct == null ? 'n/a' : (r.diffPct > 0 ? '+' : '') + fmt(r.diffPct, 2) + '%') + '</td></tr>'; });
      h += '</table><h3>Design values: workbench against OpenMagnetics</h3><table class="data"><tr><th>Quantity</th><th>Workbench</th><th>OpenMagnetics</th></tr>';
      c.design.forEach(d => { h += '<tr><td>' + esc(d.name) + '</td><td>' + (d.unit === 'H' ? si(d.mine, 'H') : fmt(d.mine, 4)) + '</td><td>' + (d.unit === 'H' ? si(d.om, 'H') : fmt(d.om, 4)) + '</td></tr>'; });
      h += '</table><p class="note">The design values differ by construction: OpenMagnetics sizes at the nominal input and picks its own turns ratio from the maximum Vds, while the workbench sizes at the minimum input. Match them (or compare the currents above) before reading anything into the difference.</p>';
      const cands = S.om.flyback.candidates || [];
      if (cands.length) {
        h += '<h3>Candidate magnetics (OpenMagnetics adviser)</h3><table class="data"><tr><th>#</th><th>Core</th><th>Material</th><th>Gaps</th><th>Windings</th><th>Core loss</th><th>Winding loss</th><th>Core temp.</th></tr>';
        cands.forEach(k => { h += '<tr><td>' + k.rank + '</td><td>' + esc(k.core.shape) + '</td><td>' + esc(k.core.material) + '</td><td>' + k.core.gaps + '</td><td>' + k.windings.map(w => esc(w.name) + ': ' + w.turns + ' turns, ' + esc(w.wire)).join('<br>') + '</td><td>' + (k.losses.core_W == null ? '' : fmt(k.losses.core_W, 3) + ' W') + '</td><td>' + (k.losses.winding_W == null ? '' : fmt(k.losses.winding_W, 3) + ' W') + '</td><td>' + (k.temperature_C == null ? '' : fmt(k.temperature_C, 3) + ' °C') + '</td></tr>'; });
        h += '</table><p class="note">Adviser results are candidates, not a design. Check saturation, the bobbin fit, isolation distances and the leakage inductance on the real part before ordering.</p>';
      } else h += '<p class="note">No core search in this result (run without <code>--no-advise</code> for candidates).</p>';
      const pf = S.om.pfc;
      if (pf) {
        h += '<h3>PFC inductor (one phase)</h3>';
        if (pf.error) h += '<p class="err">OpenMagnetics could not process the PFC inductor: ' + esc(pf.error) + '</p>';
        else { const pb = E.blocks.filter(b => b.id === 'pfc')[0], wo = pb && pb.res.outputs, cu = pf.operatingPoint.current;
          h += '<table class="data"><tr><th>Quantity</th><th>Workbench</th><th>OpenMagnetics</th></tr><tr><td>Inductance</td><td>' + (wo ? si(wo.L, 'H') : '–') + '</td><td>' + si(pf.designRequirements.L_nominal_H, 'H') + ' (' + si(pf.designRequirements.L_min_H, 'H') + ' to ' + si(pf.designRequirements.L_max_H, 'H') + ')</td></tr><tr><td>Peak current</td><td>' + (wo ? fmt(wo.Ipk_L, 4) : '–') + ' A</td><td>' + fmt(cu.peak, 4) + ' A</td></tr><tr><td>Rms current</td><td>' + (wo ? fmt(wo.Irms_L, 4) : '–') + ' A</td><td>' + fmt(cu.rms, 4) + ' A</td></tr></table><p class="note">The two are not at the same operating point. OpenMagnetics designs a DC-equivalent boost at the lowest mains peak; the workbench sizes at the point of maximum ripple on a line cycle. Use the difference to see how sensitive the inductor is, not as a pass or fail.</p>';
          if ((pf.candidates || []).length) { h += '<table class="data"><tr><th>#</th><th>Core</th><th>Material</th><th>Gaps</th><th>Windings</th><th>Core loss</th><th>Winding loss</th></tr>'; pf.candidates.forEach(k => { h += '<tr><td>' + k.rank + '</td><td>' + esc(k.core.shape) + '</td><td>' + esc(k.core.material) + '</td><td>' + k.core.gaps + '</td><td>' + k.windings.map(w => esc(w.name) + ': ' + w.turns + ' turns, ' + esc(w.wire)).join('<br>') + '</td><td>' + (k.losses.core_W != null ? fmt(k.losses.core_W, 3) + ' W' : '–') + '</td><td>' + (k.losses.winding_W != null ? fmt(k.losses.winding_W, 3) + ' W' : '–') + '</td></tr>'; }); h += '</table>'; } }
      }
      h += '<p class="note">Run with PyOpenMagnetics ' + esc(S.om.runner && S.om.runner.PyOpenMagnetics || '?') + ', finished ' + esc(S.om.runner && S.om.runner.finished || '?') + '.</p>';
    }
    $('#o-om').innerHTML = h;
  }

  // ---- Monte Carlo
  function buildMc() {
    const p = $('#a-mc'); p.innerHTML = '';
    p.appendChild(el('p', { class: 'lead', text: 'The sized flyback is built with real parts: inductance, frequency, reflected voltage and efficiency all drift. Samples are uniform between the limits, with the input voltage and load drawn across their whole ranges. Seeded, so a run repeats.' }));
    const row = el('div', { class: 'row' });
    [['mc.N', 'Samples', ''], ['mc.seed', 'Seed', ''], ['mc.tolL', 'Inductance tolerance', '±%'], ['mc.tolF', 'Frequency tolerance', '±%'], ['mc.tolV', 'Reflected-voltage tolerance', '±%'], ['mc.tolE', 'Efficiency tolerance', '±%'], ['mc.loadMin', 'Lightest load', '% of full']].forEach(f => row.appendChild(input(f[0], f[1], f[2])));
    p.appendChild(row); p.appendChild(el('div', { id: 'o-mc', class: 'out' }));
  }
  function drawMc() {
    const mc = AUX.clone(S.mc); mc.N = Math.max(100, Math.min(50000, mc.N || 5000));
    const p = M.system.effFlyback(S), r = M.montecarlo.run(p, mc);
    let h = kv([['Samples that leave DCM (D + D2 above 1)', fmt(r.pCCM * 100, 3) + '%'], ['Worst-corner D + D2 (all tolerances stacked)', fmt(r.cornerSum, 3)], ['99th percentile of D + D2', fmt(r.sum.p99, 3)], ['Primary peak current, median / 99th / largest', fmt(r.Ipk.p50, 3) + ' / ' + fmt(r.Ipk.p99, 3) + ' / ' + fmt(r.Ipk.max, 3) + ' A'], ['Switch peak Vds, median / largest', fmt(r.Vds.p50, 4) + ' / ' + fmt(r.Vds.max, 4) + ' V']]);
    const lvl = r.cornerSum > 1 ? 'bad' : (r.cornerSum > 0.9 ? 'warn' : 'ok');
    h += '<ul class="checks"><li class="' + lvl + '">' + (r.cornerSum > 1 ? 'The stacked worst corner reaches CCM: this model no longer applies there and the design needs more margin.' : r.cornerSum > 0.9 ? 'The stacked worst corner is within 10% of the DCM boundary.' : 'Stays in DCM even with every tolerance at its worst.') + '</li></ul>';
    h += '<div class="charts"><div><b>D + D2 (1.0 is the DCM limit)</b>' + bars(r.histSum.bins, 'D + D2', r.histSum.lo, r.histSum.hi, 1, x => fmt(x, 2)) + '</div><div><b>Primary peak current</b>' + bars(r.histIpk.bins, 'Ipk (A)', r.histIpk.lo, r.histIpk.hi, null, x => fmt(x, 3)) + '</div></div>';
    $('#o-mc').innerHTML = h;
  }

  // ---- Derating
  function buildDer() {
    const p = $('#a-der'); p.innerHTML = '';
    p.appendChild(el('p', { class: 'lead', text: 'Enter each part\'s rating from its datasheet. A blank rating is flagged as not entered, never as a pass. Prefilled: the switch (1200 V) and the 18 V capacitor (100 V) from the SRM board netlist.' }));
    const row = el('div', { class: 'row' }); row.appendChild(input('der.limitV', 'Voltage limit', '% of rating')); row.appendChild(input('der.limitI', 'Current limit', '% of rating')); p.appendChild(row);
    p.appendChild(el('div', { id: 'o-der', class: 'out' }));
  }
  function drawDer(fb) {
    const rows = M.derating.autoRows(fb, M.system.effFlyback(S), S.der).map(r => Object.assign(r, { rating: S.der.ratings[r.ratingKey] }));
    const ev = M.derating.evaluate(rows);
    let h = '<table class="data"><tr><th>Part</th><th>Stress</th><th>Applied</th><th>Rating</th><th>Limit</th><th>Used</th><th></th></tr>';
    ev.forEach(r => { h += '<tr><td>' + esc(r.ref) + '</td><td>' + esc(r.desc) + '</td><td>' + fmt(r.applied, 4) + ' ' + r.unit + '</td><td><input class="rt" data-k="' + r.ratingKey + '" type="number" step="any" aria-label="Rating for ' + esc(r.ref + ' ' + r.desc) + '" value="' + (r.rating == null ? '' : r.rating) + '"> ' + r.unit + '</td><td>' + r.limitPct + '%</td><td>' + (r.ratio == null ? '' : fmt(r.ratio, 3) + '%') + '</td><td>' + badge(r.level, r.msg) + '</td></tr>'; });
    h += '</table>';
    const box = $('#o-der'); const active = document.activeElement && document.activeElement.dataset ? document.activeElement.dataset.k : null;
    box.innerHTML = h;
    box.querySelectorAll('.rt').forEach(i => { i.addEventListener('input', () => { const v = parseFloat(i.value); if (isFinite(v)) S.der.ratings[i.dataset.k] = v; else delete S.der.ratings[i.dataset.k]; update(i.dataset.k); }); if (i.dataset.k === active) { i.focus(); const l = i.value.length; try { i.setSelectionRange(l, l); } catch (e) { /* number input */ } } });
  }

  // ---- Reference checks
  function buildRef() { const p = $('#v-reference'); p.innerHTML = ''; p.appendChild(el('div', { id: 'o-ref', class: 'out' })); }
  function drawRef() {
    const ts = M.reference.runTests(S.sys.app), nAll = M.reference.runTests().length;
    let h = '<p class="lead">Showing the ' + ts.length + ' of ' + nAll + ' checks that apply to the ' + E.tpl.name + '. Each test reproduces a number from outside the workbench, or an identity the model must satisfy. <b>Draft</b> means the target is a figure we derived earlier, not an independent source: it checks the arithmetic, not the physics.</p><table class="data"><tr><th>Check</th><th>Result</th><th>Target</th><th>Source</th><th>Status</th><th></th></tr>';
    ts.forEach(t => { h += '<tr><td>' + esc(t.title) + '</td><td>' + fmt(t.got, 5) + ' ' + esc(t.unit) + '</td><td>' + fmt(t.want, 5) + '</td><td>' + esc(t.source) + '</td><td>' + statusBadge(t.status) + '</td><td>' + badge(t.pass ? 'ok' : 'bad', t.pass ? 'pass' : 'FAIL') + '</td></tr>'; });
    h += '</table>' + (S.sys.app === 'psu' ? '<p class="note">Open item: the Infineon 8 kW bulk-ripple and hold-up figures cannot yet be reproduced independently, so the bulk-ripple checks stay Draft until the test condition, capacitor tolerance and an ngspice run are pinned down. Efficiency 0.963 is back-calculated, not from the application note.</p>' : '');
    const rp = M.reference.solve(M.reference.defaults).outputs;
    if (S.sys.app === 'psu') h += '<h3>PFC inductor and bulk capacitor (reference design, 5.5 kW target)</h3>' + kv([['Input power at η 0.963', fmt(rp.Pin, 4), 'W'], ['Bulk ripple, 3.4 mF', fmt(rp.ripple, 3), 'V pk-pk'], ['Bulk ripple, capacitance 20% low', fmt(rp.rippleLow, 3), 'V pk-pk'], ['PFC inductor ripple, 157 µH, 65 kHz', fmt(rp.dI, 3), 'A pk-pk'], ['Ideal hold-up capacitance, 20 ms to 300 V', si(rp.Chold, 'F')]]);
    $('#o-ref').innerHTML = h;
  }

  // ---- header, studies, update
  function markHints() {
    M.requirements.APPS.forEach(a => M.requirements.RAILS.forEach(r => { const h = $('#h-' + a.id + '-' + r.id); if (!h) return; const hn = M.requirements.HINTS[a.id][r.id], v = S.req.loads[a.id] && S.req.loads[a.id][r.id]; const out = v != null && isFinite(v) && (v < hn.lo * 0.5 || v > hn.hi * 2); h.classList.toggle('out', out); h.textContent = out ? 'outside the typical ' + hn.lo + ' to ' + hn.hi + ' mA: check' : 'typically ' + hn.lo + ' to ' + hn.hi + ' mA'; }));
  }
  function drawSummary() {
    const eta = E.blocks.length && E.blocks[0].Pin ? E.Pout / E.blocks[0].Pin : null;
    const g = E.gate, worst = g.ready ? 'ok' : (E.todo.some(t => t.level === 'bad') ? 'bad' : 'warn');
    const tiles = [['Output power', S.sys.app === 'aux' ? fmt(M.system.effFlyback(S).Pout, 3) + ' W' : fmt(E.Pout, 4) + ' W'], ['Power at the DC link', fmt(E.Plink, 4) + ' W'], ['Overall efficiency', eta ? fmt(eta * 100, 4) + '%' : '–'], ['Sections passing', g.pass + ' of ' + g.of]];
    $('#glance').innerHTML = tiles.map(t => '<div class="tile"><small>' + t[0] + '</small><b>' + t[1] + '</b></div>').join('') + '<div class="tile"><small>System design</small>' + badge(worst, g.ready ? 'pass: ready for component selection' + (E.deferred.length ? ' (' + E.deferred.length + ' carried to bring-up)' : '') : worst === 'bad' ? 'fail: ' + E.todo.filter(t => t.level === 'bad').length + ' to fix' + (E.todo.length > E.todo.filter(t => t.level === 'bad').length ? ', ' + (E.todo.length - E.todo.filter(t => t.level === 'bad').length) + ' more open' : '') : 'check: ' + E.todo.length + ' open') + (E.implaus.length ? ' ' + badge('bad', E.implaus.length + ' unreasonable value' + (E.implaus.length > 1 ? 's' : '')) : '') + '</div>';
    const rqo = M.requirements.solve(reqIn()).outputs, ph = rqo.placeholder; $('#banner').hidden = !ph; $('#banner').textContent = 'No rail currents entered yet for the ' + E.tpl.name + ': the auxiliary supply is sized on a ' + fmt(rqo.Pnet != null ? rqo.Pnet : 30, 3) + ' W placeholder. ' + E.tpl.owner + ' needs to enter the loads under Auxiliary supply, Loads.';
  }
  function update() {
    E = M.system.evaluate(S);
    markHints(); drawReq(); const fb = drawFb(); drawMc(); drawDer(fb); drawOm(); drawAuxHead(); drawPfc(); drawMech(); drawStub('emi'); drawStub('stage'); drawSystem(); drawDry(); drawNotes(); drawNotesSrm(); drawCalcs(); drawFail(); drawTmpl(); drawRef(); drawNext(); buildNav(); drawSummary(); bindGo(document); persist();
  }
  const KEY = 'aux-workbench/studies/2';
  function readStudies() { try { return JSON.parse(localStorage.getItem(KEY) || '{}'); } catch (e) { return {}; } }
  function writeStudies(o) { try { localStorage.setItem(KEY, JSON.stringify(o)); return true; } catch (e) { return false; } }
  function persist() { try { window.claude && window.claude.hot && window.claude.hot.snapshot && window.claude.hot.snapshot(() => ({ S: S })); } catch (e) { /* ignore */ } }
  function buildStudies() {
    const sel = $('#studies'); const st = readStudies(); sel.innerHTML = '<option value="">Saved studies</option>';
    Object.keys(st).sort().forEach(k => sel.appendChild(el('option', { value: k, text: k })));
  }
  function merge(saved) { const f = fresh(); if (saved.sys && !M.system.TEMPLATES[saved.sys.app]) delete saved.sys; const s = Object.assign(f, saved); s.hbres = Object.assign(f.hbres, saved.hbres || {}); s.srm = Object.assign(f.srm, saved.srm || {}); withBundle(s.srm, s.sys); if (s.sys && s.sys.outputs && s.sys.outputs[0] && /3-phase SRM at/.test(s.sys.outputs[0].name || '') && s.sys.app === 'srm') s.sys.outputs[0].name = 'Motor, SRM at ' + (s.srm.rpm || 3000) + ' rpm (fan load)'; s.srmc = Object.assign(f.srmc, saved.srmc || {}); s.emi = Object.assign(f.emi, saved.emi || {}); s.ctl = Object.assign(f.ctl, saved.ctl || {}); if (!s.ctl.utensils) s.ctl.utensils = AUX.clone(M.control.UTENSILS); s.notes = Object.assign(f.notes, saved.notes || {}); s.notes.disc = s.notes.disc || {}; s.notes.fw = s.notes.fw || {}; s.sys = Object.assign(f.sys, saved.sys || {}); s.pfc = Object.assign(f.pfc, saved.pfc || {}); s.mech = Object.assign(f.mech, saved.mech || {}); return s; }
  function wireHeader() {
    $('#sname').value = S.name; $('#sname').addEventListener('input', e => { S.name = e.target.value; persist(); });
    $('#save').addEventListener('click', () => { const st = readStudies(); st[S.name || 'untitled'] = S; const ok = writeStudies(st); $('#smsg').textContent = ok ? 'Saved in this browser.' : 'This browser would not store it. Use Export to keep a copy.'; buildStudies(); });
    $('#studies').addEventListener('change', e => { const st = readStudies(); if (st[e.target.value]) { S = merge(AUX.clone(st[e.target.value])); rebuild(); } });
    $('#del').addEventListener('click', () => { const k = $('#studies').value; if (!k) return; const st = readStudies(); delete st[k]; writeStudies(st); buildStudies(); });
    $('#export').addEventListener('click', () => { const t = $('#xfer'); t.value = JSON.stringify(S); t.hidden = false; $('#xnote').hidden = false; $('#xnote').textContent = 'Copy this text to keep the study.'; t.select(); });
    $('#import').addEventListener('click', () => { const t = $('#xfer'); t.hidden = false; $('#xnote').hidden = false; $('#xnote').textContent = 'Paste an exported study here, then press Load.'; $('#xload').hidden = false; });
    $('#xload').addEventListener('click', () => { try { S = merge(JSON.parse($('#xfer').value)); rebuild(); $('#smsg').textContent = 'Loaded.'; } catch (e) { $('#smsg').textContent = 'Could not read that: ' + e.message; } });
    $('#reset').addEventListener('click', () => { S = fresh(); rebuild(); });
  }
  function rebuild() {
    $('#sname').value = S.name; navSig = '';
    buildSystem(); buildMech(); buildPfc(); buildStub('emi'); buildStub('stage'); buildAux(); buildDry(); buildNotes(); buildCalcs(); buildFail(); buildTmpl(); buildReq(); buildFb(); buildOm(); buildMc(); buildDer(); buildRef(); buildNext();
    showSub(S._sub || 'a-req'); update();
  }
  function start(d) {
    if (d && d.S) S = merge(d.S);
    const h = (location.hash || '').slice(1); if (h) S._view = h;
    wireHeader(); buildStudies(); rebuild();
    addEventListener('hashchange', () => { const x = location.hash.slice(1); if (x && document.getElementById('v-' + x)) showView(x, true); });
  }
  window.__aux = { start: start, state: () => S, loadResult: loadResult, update: update, showView: showView, ev: () => E };
  const hot = window.claude && window.claude.hot;
  if (hot && hot.ready) hot.ready(d => start(d)); else start({});
})();
