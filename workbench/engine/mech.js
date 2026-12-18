/* Enclosure, board outline and heatsink: first-pass mechanical and thermal checks from the space the product gives the power board.
   Draft. The enclosure is an input with provisional defaults: while it is not confirmed the checks run on the defaults and say so,
   and nothing else in the study waits for it. Heatsink sizing uses the volumetric-resistance method for extruded heatsinks, which
   is good to about ±30 %: it says whether a heatsink of the space available can work, not which profile to buy. */
(function (root) {
  'use strict';
  const AUX = root.AUX;
  const EDGES = ['left', 'right', 'top', 'bottom'];
  const defaults = {
    confirmed: 0,                                      // 1 once the enclosure drawing is agreed; until then the defaults below are placeholders
    boxL: 200, boxW: 150, boxH: 60,                     // mm: space for the power board (length along the airflow, width, height above the enclosure floor)
    margin: 5,                                          // mm: board edge to enclosure wall
    standoff: 6, board: 1.6,                            // mm: board standoff height and thickness
    tallest: 45,                                        // mm: tallest part above the board (450 V snap-in bulk capacitor, 35 x 45 mm, until the parts are chosen)
    inlet: 'left', coil: 'right', heatsinkEdge: 'top',  // board edges: mains inlet, coil terminals, heatsink
    coilPos: 50,                                        // % along the coil edge where the coil terminals sit
    hsL: 150, hsD: 40, hsH: 45,                         // mm: heatsink length along its edge, depth into the board, fin height
    fanCfm: 0, fanMm: 80,                               // fan free-air flow (0: not chosen, the workbench says what is needed) and size
    fanFactor: 0.5,                                     // flow at the operating point as a share of the free-air figure (fan curve against the enclosure's pressure drop)
    ducted: 1,                                          // 1: the fan blows through the heatsink fins (shroud or baffle); 0: the air passes the whole cross-section
    airRise: 15,                                        // K: allowed air temperature rise from inlet to outlet
    Tj: 110, Rjc: 0.5, Rcs: 0.6,                        // °C junction target (150 °C parts, 40 K margin); K/W junction-case (TO-247) and case-sink (insulating pad)
    pfcDevShare: 50,                                    // % of the PFC loss in its switches (the rest in the inductors) until the PFC loss model is split
    holes: []                                           // optional mounting holes [{x, y, d}] in mm from the board's bottom-left corner
  };
  // Volumetric thermal resistance of extruded heatsinks, cm³·K/W, against air speed (m/s): the upper end of the usual design-guide
  // ranges (natural 500-800, 1 m/s 150-250, 2.5 m/s 80-150, 5 m/s 50-80), so the estimate errs towards a bigger heatsink.
  const RV = [[0, 800], [1, 250], [2.5, 150], [5, 80]];
  function rv(v) {
    if (v <= 0) return RV[0][1];
    for (let i = 1; i < RV.length; i++) if (v <= RV[i][0]) { const a = RV[i - 1], b = RV[i], t = (v - a[0]) / (b[0] - a[0]); return a[1] + t * (b[1] - a[1]); }
    return RV[RV.length - 1][1];
  }
  const CFM = 4.719e-4, RHOCP = 1.2 * 1005; // m³/s per cfm; air volumetric heat capacity J/(m³·K)
  // dev: [{name, loss (W) per device, n}], Ptot: all losses inside the enclosure (W), Tamb: ambient (°C)
  function solve(p, dev, Ptot, Tamb) {
    const checks = [], C = AUX.check, num = AUX.num;
    const Pdev = dev.reduce((s, d) => s + d.loss * d.n, 0), hot = dev.reduce((a, d) => d.loss > a.loss ? d : a, { loss: 0, name: '-' });
    const Ths = p.Tj - hot.loss * (p.Rjc + p.Rcs);                 // hottest device sets the sink temperature
    const RsaReq = Pdev > 0 ? (Ths - Tamb) / Pdev : Infinity;
    const vol = p.hsL * p.hsD * p.hsH / 1000;                      // cm³
    const Qneed = Ptot / (RHOCP * p.airRise), cfmNeed = Qneed / CFM / p.fanFactor;
    const fanSet = p.fanCfm > 0, Qeff = (fanSet ? p.fanCfm : cfmNeed) * CFM * p.fanFactor; // m³/s at the operating point; until a fan is chosen, the one it needs
    const area = p.ducted ? p.hsL * p.hsH * 1e-6 : p.boxW * p.boxH * 1e-6; // m²: across the airflow
    const vAir = Qeff / area, RsaEst = rv(vAir) / vol;
    const airRiseEst = fanSet ? Ptot / (RHOCP * Qeff) : Infinity;
    const boardL = p.boxL - 2 * p.margin, boardW = p.boxW - 2 * p.margin;
    const along = (e) => e === 'top' || e === 'bottom' ? boardL : boardW;
    const hsArea = p.hsL * p.hsD, free = boardL * boardW - hsArea;
    const headroom = p.boxH - p.standoff - p.board;
    if (!p.confirmed) checks.push(C('warn', 'mech.prov', 'Enclosure not confirmed: the board outline, heights and fan are the defaults (' + p.boxL + ' x ' + p.boxW + ' x ' + p.boxH + ' mm). Every result on this tab is provisional; the rest of the study does not depend on it.', 'Enter the space the enclosure gives the power board, where the coil and the mains inlet are, and the fan, then tick "Enclosure confirmed".'));
    checks.push(C(p.tallest > headroom ? 'bad' : (p.tallest > headroom - 3 ? 'warn' : 'ok'), 'mech.height', 'Tallest part ' + p.tallest + ' mm against ' + num(headroom, 3) + ' mm above the board (' + p.boxH + ' mm less the ' + p.standoff + ' mm standoff and the ' + p.board + ' mm board); 3 mm wanted for the lid and tolerances.', 'Lay the tallest part down, use several shorter capacitors, or raise the enclosure.'));
    checks.push(C(p.hsH > headroom ? 'bad' : 'ok', 'mech.hsfit', 'Heatsink ' + p.hsL + ' x ' + p.hsD + ' x ' + p.hsH + ' mm on the ' + p.heatsinkEdge + ' edge: ' + (p.hsL > along(p.heatsinkEdge) ? 'longer than that edge (' + num(along(p.heatsinkEdge), 3) + ' mm)' : 'fits the edge (' + num(along(p.heatsinkEdge), 3) + ' mm)') + '; height ' + p.hsH + ' mm against ' + num(headroom, 3) + ' mm.', 'Shorten or lower the heatsink, or move it to a longer edge.'));
    if (p.hsL > along(p.heatsinkEdge)) checks[checks.length - 1].level = 'bad';
    if (Pdev > 0) {
      const lvl = Ths <= Tamb ? 'bad' : (RsaEst > RsaReq ? 'bad' : (RsaEst > 0.7 * RsaReq ? 'warn' : 'ok'));
      checks.push(C(lvl, 'mech.hs', 'Heatsink: ' + num(Pdev, 3) + ' W from ' + dev.reduce((s, d) => s + d.n, 0) + ' devices (hottest ' + hot.name + ', ' + num(hot.loss, 3) + ' W) at ' + Tamb + ' °C ambient needs at most ' + num(RsaReq, 3) + ' K/W sink to air (sink at ' + num(Ths, 3) + ' °C for a ' + p.Tj + ' °C junction). This heatsink at ' + num(vAir, 2) + ' m/s' + (fanSet ? '' : ' (with the fan it needs, not yet chosen)') + ' gives about ' + num(RsaEst, 3) + ' K/W (' + num(rv(vAir), 3) + ' cm³·K/W over ' + num(vol, 3) + ' cm³; ±30 %).', 'Raise the airflow (duct the fan through the fins), enlarge the heatsink, or lower the device losses; then confirm with the chosen profile\'s datasheet curve.'));
    }
    if (!(p.fanCfm > 0)) checks.push(C('warn', 'mech.fan', 'Fan not chosen. Removing the ' + num(Ptot, 3) + ' W lost inside the enclosure with at most a ' + p.airRise + ' K air rise needs ' + num(Qneed * 3600, 3) + ' m³/h at the operating point: a fan of at least ' + num(cfmNeed, 3) + ' cfm free-air (at ' + num(p.fanFactor * 100, 2) + ' % of free-air flow).', 'Choose a fan of at least ' + num(Math.ceil(cfmNeed), 3) + ' cfm that fits a ' + p.fanMm + ' mm opening and enter it.'));
    else checks.push(C(airRiseEst > p.airRise ? 'bad' : (airRiseEst > 0.8 * p.airRise ? 'warn' : 'ok'), 'mech.air', 'Air rise ' + num(airRiseEst, 3) + ' K through the enclosure (' + num(Ptot, 3) + ' W, ' + p.fanCfm + ' cfm at ' + num(p.fanFactor * 100, 2) + ' %) against ' + p.airRise + ' K.', 'Use a larger fan or reduce the losses inside the enclosure.'));
    if (p.coil === p.inlet) checks.push(C('warn', 'mech.edges', 'The coil terminals and the mains inlet are on the same edge (' + p.coil + '): the high-frequency coil leads run beside the unfiltered mains wiring and couple noise past the EMI filter.', 'Put the coil terminals on the edge away from the mains inlet.'));
    if (p.heatsinkEdge === p.inlet || p.heatsinkEdge === p.coil) checks.push(C('warn', 'mech.hsedge', 'The heatsink shares the ' + p.heatsinkEdge + ' edge with the ' + (p.heatsinkEdge === p.inlet ? 'mains inlet' : 'coil terminals') + '.', 'Put the heatsink on an edge of its own, along the airflow.'));
    (p.holes || []).forEach((h, i) => { if (!(h.x - h.d / 2 >= 0 && h.y - h.d / 2 >= 0 && h.x + h.d / 2 <= boardL && h.y + h.d / 2 <= boardW)) checks.push(C('bad', 'mech.hole', 'Mounting hole ' + (i + 1) + ' at (' + h.x + ', ' + h.y + ') mm is outside the ' + boardL + ' x ' + boardW + ' mm board.', 'Correct the hole position or the enclosure size.')); });
    return { outputs: { boardL: boardL, boardW: boardW, headroom: headroom, free: free, hsArea: hsArea, Pdev: Pdev, hot: hot, Ths: Ths, RsaReq: RsaReq, RsaEst: RsaEst, vAir: vAir, vol: vol, Ptot: Ptot, cfmNeed: cfmNeed, airRise: airRiseEst, dev: dev }, checks: checks };
  }
  // The outline and keep-outs for the layout script: board corners, edges and what sits on them, the heatsink strip, holes.
  function outline(p, o) {
    return { kind: 'workbench-mechanical', confirmed: !!p.confirmed, board_mm: { L: o.boardL, W: o.boardW }, enclosure_mm: { L: p.boxL, W: p.boxW, H: p.boxH, margin: p.margin },
      headroom_mm: o.headroom, edges: { inlet: p.inlet, coil: p.coil, coilPos_pct: p.coilPos, heatsink: p.heatsinkEdge },
      heatsink_mm: { L: p.hsL, D: p.hsD, H: p.hsH, Rsa_max_KW: o.RsaReq }, fan: { cfm: p.fanCfm || null, size_mm: p.fanMm, cfm_needed: o.cfmNeed, ducted: !!p.ducted }, holes_mm: p.holes || [] };
  }
  AUX.register({ id: 'mech', title: 'Enclosure and heatsink', status: AUX.STATUS.draft, validity: 'First-pass: volumetric heatsink estimate (±30 %), lumped air rise, one heatsink for all power devices', defaults: defaults, EDGES: EDGES, solve: solve, outline: outline, rv: rv });
})(typeof window !== 'undefined' ? window : globalThis);
