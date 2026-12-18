/* Switched-reluctance drive: phase-leg power stage, linear-inductance (energy-conversion) model.
   Each phase is one stroke per rotor-pole pitch. The energy converted per stroke is W = Pe / (m f_ph); with the phase current held at Ipk
   over the inductance rise (La - Lu) it is W = ku (La - Lu) Ipk^2 / 2, where ku (utilisation, below 1) collects saturation and the
   imperfect current shape. Flux linkage follows the voltage equation v = R i + d(lambda)/dt, so the time to build and to remove the flux
   is lambda_pk / V whatever the speed; the conduction window of a stroke must hold both. Draft: the inductance profile is two numbers and a
   utilisation factor, the current is a rise, a flat top and a fall, and the mutual coupling and the back-EMF shape are not modelled.
   Replace the machine values with the pre-design workbench / FE results and with measured L(theta, i) when the machine exists. */
(function (root) {
  'use strict';
  const AUX = root.AUX;
  const defaults = {
    // machine (placeholders, to be taken from the SRM pre-design workbench)
    m: 4, Nr: 6, Pshaft: 300, rpm: 3000, loadExp: 2, Pfe_W: 15,
    Lu_mH: 8, La_mH: 28, ksatA: 0.6, ku: 0.6, Rph: 0.4,
    q: 0.36, // conduction fraction of one stroke period
    // converter
    topology: 'sync6', chop: 'soft', dI: 1.0, // hysteresis band, A
    Vdc: 400, busTol: 10, Clink_uF: 330, ripple_pct: 5,
    Rds: 0.06, Vf: 1.5, Eon_uJ: 60, Eoff_uJ: 20, Eref_A: 10, Eref_V: 400, td_ns: 150, tprop_ns: 15, tf_ns: 20,
    Ith_A: 0.5, VdsRating: 650, derate: 80, overshoot: 10, IdRating: undefined, IcapRating: undefined, ILimit_A: undefined
  };
  function solve(p) {
    const checks = [], o = {}, num = AUX.num, si = AUX.si, C = AUX.check;
    const w = 2 * Math.PI * p.rpm / 60, T = p.Pshaft / w;                     // N m
    const fph = p.Nr * p.rpm / 60, Tph = 1 / fph;                              // per-phase stroke frequency and period
    const Pag = p.Pshaft + p.Pfe_W, Wst = Pag / (p.m * fph);                   // air-gap power (shaft plus iron, friction and windage) and the energy converted per stroke, J
    const dL = (p.La_mH - p.Lu_mH) * 1e-3;
    const Ipk = Math.sqrt(2 * Wst / (p.ku * dL));
    const lam = p.La_mH * 1e-3 * p.ksatA * Ipk;                                // flux linkage at the end of the rise
    const Vlow = p.Vdc * (1 - p.busTol / 100), Vhigh = p.Vdc * (1 + p.busTol / 100);
    const trF = lam / Vlow, tfall = lam / Vlow;                                // time to build, and to remove, the whole flux at the low bus
    const tr = Math.min(p.Lu_mH * 1e-3 * Ipk / Vlow, trF);                      // current rise at the unaligned inductance
    const Tc = p.q * Tph, thold = Tc - tr - tfall;
    // highest speed at which the window still holds the flux at the low bus: Tc(n) = q 60/(Nr n) = 2 lam/V
    const nMax = 60 * p.q * Vlow / (2 * lam * p.Nr);
    // chopping at the held current. While the rotor moves the inductance rises, which takes a voltage e = Ipk w dL/dtheta at constant current.
    const stepAng = 2 * Math.PI / (p.m * p.Nr), e = Ipk * w * dL / stepAng;
    // While the current is held the rotor moves through the rise of the inductance (from the unaligned value to the aligned one over stepAng) and then sits on the
    // aligned plateau. The mean inductance over the hold, and the motional voltage averaged over it, set the chopping.
    const Lend = p.La_mH * 1e-3 * p.ksatA, rampFrac = thold > 0 ? Math.min(1, stepAng / (w * thold)) : 1;
    const Lhold = rampFrac * (p.Lu_mH * 1e-3 + Lend) / 2 + (1 - rampFrac) * Lend, eAvg = e * rampFrac;
    const vOn = Vlow - Ipk * p.Rph - eAvg;                                         // net voltage that raises the current while the switches are on
    const vOff = p.chop === 'hard' ? Vlow + p.Vf * 2 + Ipk * p.Rph + eAvg : Ipk * p.Rph + eAvg + p.Vf; // net voltage that lowers it while they are off
    const tOn = Lhold * p.dI / Math.max(vOn, 1), tOff = Lhold * p.dI / Math.max(vOff, 0.5);
    const fchop = 1 / (tOn + tOff), Don = vOn > 0 ? tOn / (tOn + tOff) : 1;
    const nHold = vOn > 0 ? p.rpm * (Vlow - Ipk * p.Rph) / e : p.rpm * (Vlow - Ipk * p.Rph) / e;
    // currents, from the time structure of one stroke: a rise to Ipk, a held top, a fall to zero
    const tHoldPos = Math.max(thold, 0), Nchop = fchop * tHoldPos;             // chopping events per stroke
    const Irms = Ipk * Math.sqrt((tr / 3 + tHoldPos + tfall / 3) / Tph), Iavg = Ipk * (tr / 2 + tHoldPos + tfall / 2) / Tph;
    const Cwdg = p.m * Irms * Irms * p.Rph;                                    // winding copper loss
    const Pe = Pag + Cwdg, etaM = p.Pshaft / Pe;                              // electrical power into the machine, and the motor efficiency that follows
    // link current: drawn while the flux is built and held, returned while it is removed (the phases do not overlap in drawing)
    const Qdraw = Ipk * (tr / 2 + tHoldPos * Don), Qret = Ipk * tfall / 2;
    const Idc = Pe / p.Vdc, Irms_link = Math.sqrt(p.m * Ipk * Ipk * (tr / 3 + tHoldPos * Don + tfall / 3) / Tph);
    const Icap = Math.sqrt(Math.max(Irms_link * Irms_link - Idc * Idc, 0));
    const dV = Math.max(Qdraw, Qret) / (p.Clink_uF * 1e-6), dVpct = dV / p.Vdc * 100;
    // converter losses per phase, as fractions of one stroke period
    const sync = p.topology === 'sync6';                                      // six half-bridges, synchronous rectification
    const Pc_on = (Ipk * Ipk / 3 * 2 * p.Rds * tr + 2 * p.Rds * Ipk * Ipk * Don * tHoldPos) / Tph;
    // Freewheeling and removal: with synchronous rectification the current runs through the switch channels (Rds), not through the diodes.
    // The diode conducts only in the dead time of each transition and in the tail where the current is below the rectifier cut-off.
    const fwDrop = sync ? 2 * p.Rds * Ipk * Ipk : p.chop === 'hard' ? 2 * p.Vf * Ipk : p.Rds * Ipk * Ipk + p.Vf * Ipk;
    const Pc_fw = fwDrop * (1 - Don) * tHoldPos / Tph;
    const Ith = Math.min(Math.max(p.Ith_A || 0, 0), Ipk), tTail = tfall * Ith / Ipk;
    const Pc_dem = sync ? 2 * p.Rds * (Ipk * Ipk + Ipk * Ith + Ith * Ith) / 3 * (tfall - tTail) / Tph : 2 * p.Vf * (Ipk / 2) * tfall / Tph;
    const Pdead = sync ? (2 * p.Vf * Ipk * p.td_ns * 1e-9 * (fchop * tHoldPos + 2) * fph + 2 * p.Vf * (Ith / 2) * tTail * fph) : 0;
    const Esw = (p.Eon_uJ + p.Eoff_uJ) * 1e-6 * (Ipk / p.Eref_A) * (p.Vdc / p.Eref_V);
    const Psw = Esw * (fchop * tHoldPos + 2) * fph;                            // chopping events plus the stroke's own turn-on and turn-off
    const Pph = Pc_on + Pc_fw + Pc_dem + Psw + Pdead, Ploss = p.m * Pph;
    const Pin = Pe + Ploss;
    const Vds = Vhigh * (1 + p.overshoot / 100), lim = p.VdsRating * p.derate / 100;
    const nsw = sync ? 12 : p.topology === 'hbridge' ? 4 * p.m : 2 * p.m, ndiode = (sync || p.topology === 'hbridge') ? 0 : 2 * p.m;
    Object.assign(o, { T, w, fph, Tph, Pag, Pe, etaM, Wst, Ipk, lam, tr, trF, tfall, Tc, thold, nMax, tOn, tOff, fchop, Don, Irms, Iavg, Idc, Irms_link, Icap, dV, dVpct, Pc_on, Pc_fw, Pc_dem, Psw, Pdead, Pph, Ploss, Pin, Vds, lim, nsw, ndiode, Esw, Cwdg, e, vOn, vOff, nHold, stepAng, eta: p.Pshaft / Pin, Nchop });

    checks.push(C(nMax >= p.rpm * 1.3 ? 'ok' : (nMax >= p.rpm ? 'warn' : 'bad'), 'srm.flux', 'Building and removing the flux (' + num(lam, 3) + ' V s at the peak current) takes at least ' + si(trF + tfall, 's') + ' at the low bus; one conduction window is ' + si(Tc, 's') + ' at ' + p.rpm + ' rpm. The window holds the flux up to ' + num(nMax, 4) + ' rpm' + (nMax >= p.rpm * 1.3 ? '.' : ' (margin ' + num(nMax / p.rpm, 3) + ' x).'), 'Raise the bus voltage, lower the peak current (a larger aligned inductance gives the energy at lower current), widen the conduction fraction, or accept a lower top speed.'));
    const kuGeo = Math.min(1, w * Math.max(thold, 0) / stepAng);
    checks.push(C(Math.abs(kuGeo - p.ku) <= 0.25 * p.ku ? 'ok' : 'warn', 'srm.ku', 'The inductance rises over the held part of the stroke, ' + num(w * Math.max(thold, 0) * 180 / Math.PI, 3) + ' of the ' + num(stepAng * 180 / Math.PI, 3) + ' degrees, so the energy utilisation should be near ' + num(kuGeo, 2) + '; ' + p.ku + ' is entered.', 'Set the utilisation near that value, or change the conduction fraction so that the hold covers the rise.'));
    if (p.wb && p.wb.Tc != null && p.wb.Tpk != null && !(p.wb.res && p.wb.res.Tmax_em_design != null)) {
      // The load torque follows T = T_rated (n / n_rated)^loadExp (2 for a fan or pump), so the top speed is the worst point and the continuous
      // torque limit is reached at a speed a little below it.
      const ex = p.loadExp, nC = ex > 0 ? p.rpm * Math.pow(p.wb.Tc / T, 1 / ex) : p.rpm, PC = ex > 0 ? p.Pshaft * Math.pow(nC / p.rpm, ex + 1) : p.wb.Tc * w; o.nTc = nC; o.PTc = PC;
      checks.push(C(T > p.wb.Tpk ? 'bad' : T > p.wb.Tc ? 'warn' : 'ok', 'srm.torque', 'At the top speed the load needs ' + num(T, 3) + ' N m (' + num(p.Pshaft, 4) + ' W at ' + p.rpm + ' rpm). The workbench study was set up for ' + p.wb.Tc + ' N m continuous and ' + p.wb.Tpk + ' N m peak' + (T > p.wb.Tpk ? ': above even the peak.' : T > p.wb.Tc ? ': above the continuous rating, within the peak. With a load torque rising as speed to the power ' + ex + ', the continuous rating is reached at ' + num(nC, 4) + ' rpm (' + num(PC, 4) + ' W).' : '.'), 'Either size the machine in the workbench for ' + num(T, 3) + ' N m continuous, or accept a top speed of ' + num(nC, 4) + ' rpm, or say how long the fan may run at the top speed.'));
    }
    if (p.wb && p.wb.IpkWb && !(p.wb.res && p.wb.res.Ipk != null)) {
      const kdl = 2 * Wst / (p.wb.IpkWb * p.wb.IpkWb) * 1e3, have = p.ku * (p.La_mH - p.Lu_mH), rr = Ipk / p.wb.IpkWb; o.kuDLimplied = kdl;
      checks.push(C(Math.abs(rr - 1) <= 0.15 ? 'ok' : 'warn', 'srm.wb', 'Peak current ' + num(Ipk, 3) + ' A against the ' + p.wb.IpkWb + ' A of the workbench design (' + num((rr - 1) * 100, 2) + '%).', 'The workbench current corresponds to ku (La - Lu) of about ' + num(kdl, 3) + ' mH at this duty; the entered values give ' + num(have, 3) + ' mH. Enter the aligned and unaligned inductance and the utilisation from the workbench FE results.'));
    }
    if (p.wb && p.wb.res) {
      const R = p.wb.res;
      // what the machine can deliver at the top speed, from the workbench's own maximum mean torque at the design peak and at the trip current
      if (R.Tmax_em_design != null) {
        const lossT = p.Pfe_W / w, Tc1 = R.Tmax_em_design - lossT, Tc2 = R.Tmax_em_trip != null ? R.Tmax_em_trip - lossT : Tc1;
        const nC = p.loadExp > 0 ? p.rpm * Math.pow(Tc1 / T, 1 / p.loadExp) : p.rpm;
        checks.push(C(T > Tc2 ? 'bad' : T > Tc1 ? 'warn' : T > 0.9 * Tc1 ? 'warn' : 'ok', 'srm.torque', 'At the top speed the load needs ' + num(T, 3) + ' N m at the shaft (' + num(p.Pshaft, 4) + ' W at ' + p.rpm + ' rpm). The workbench gives ' + num(Tc1, 3) + ' N m at the ' + R.IpkDesign + ' A design peak and ' + num(Tc2, 3) + ' N m at the ' + (R.Itrip || '') + ' A trip current' + (T > Tc2 ? ': above even the trip current.' : T > Tc1 ? ': it needs more than the design peak current, which is only available up to the trip.' : T > 0.9 * Tc1 ? ': within the design peak, with only ' + num((1 - T / Tc1) * 100, 2) + '% in hand.' : ': within the design peak.') + (T > Tc1 ? ' The design-peak torque is reached at ' + num(nC, 4) + ' rpm.' : ''), 'Either raise the current limit and the switch rating, accept a lower top speed, or redesign the machine for more torque at the design peak current.'));
      }
      if (R.IpkDesign != null) checks.push(C(Ipk <= R.IpkDesign ? 'ok' : Ipk <= (R.Itrip || R.IpkDesign) ? 'warn' : 'bad', 'srm.ipk', 'Peak phase current ' + num(Ipk, 3) + ' A in the model against the ' + R.IpkDesign + ' A design peak' + (R.Itrip ? ' and the ' + R.Itrip + ' A trip' : '') + (Ipk > R.IpkDesign ? '. The linear model leaves out saturation, so it can overstate the current by a few per cent; the workbench torque capability above is the better guide.' : '.'), 'Use the workbench capability for the torque decision; if the current really must exceed the design peak, raise the current rating of the switches and the trip.'));
      if (R.Vmin_design != null) checks.push(C(Vlow >= 1.2 * R.Vmin_design ? 'ok' : Vlow >= R.Vmin_design ? 'warn' : 'bad', 'srm.vmin', 'The low bus of ' + num(Vlow, 4) + ' V against the ' + num(R.Vmin_design, 4) + ' V that the workbench needs for rated torque at ' + p.rpm + ' rpm within the design peak current (' + num(Vlow / R.Vmin_design, 3) + ' x).', 'Keep at least 20% above that voltage at the lowest bus; a higher torque than the workbench rated point needs more.'));
      if (R.Ipk != null) {
        // compare at the workbench's own rated point (its shaft power), which can differ from the power asked of the board
        const same = R.PshaftRated == null || Math.abs(R.PshaftRated - p.Pshaft) < 1e-6;
        const q2 = same ? { Ipk: Ipk, Irms: Irms, Cwdg: Cwdg, Idc: Idc } : (function () { const r2 = solve(Object.assign({}, p, { Pshaft: R.PshaftRated, wb: undefined })).outputs; return { Ipk: r2.Ipk, Irms: r2.Irms, Cwdg: r2.Cwdg, Idc: r2.Idc }; })();
        const d = [['peak current', q2.Ipk, R.Ipk, 'A'], ['rms current', q2.Irms, R.Irms, 'A'], ['copper loss', q2.Cwdg, R.Pcu, 'W'], ['link current', q2.Idc, R.Idc, 'A']].filter(x => x[2] != null);
        const worst = Math.max.apply(null, d.map(x => Math.abs(x[1] / x[2] - 1)));
        checks.push(C(worst <= 0.1 ? 'ok' : worst <= 0.2 ? 'warn' : 'bad', 'srm.fe', 'Model against the workbench at its rated point' + (same ? '' : ' (' + num(R.PshaftRated, 4) + ' W at the shaft)') + ': ' + d.map(x => x[0] + ' ' + num(x[1], 3) + ' against ' + num(x[2], 3) + ' ' + x[3] + ' (' + num((x[1] / x[2] - 1) * 100, 2) + '%)').join('; ') + '.', 'Differences come from the conduction window and the current shape; set the conduction fraction to the workbench value and check the utilisation.'));
      }
    }
    checks.push(C(vOn <= 0 ? 'bad' : (nHold >= p.rpm * 1.3 ? 'ok' : 'warn'), 'srm.hold', 'Holding ' + num(Ipk, 3) + ' A while the inductance rises needs ' + num(e + Ipk * p.Rph, 3) + ' V (motional ' + num(e, 3) + ' V plus ' + num(Ipk * p.Rph, 3) + ' V across the winding) of the ' + num(Vlow, 4) + ' V low bus. The current can be held up to ' + num(nHold, 4) + ' rpm' + (nHold >= p.rpm * 1.3 ? '.' : ' (margin ' + num(nHold / p.rpm, 3) + ' x).'), 'Raise the bus, lower the peak current, or accept a lower top speed; above this speed the current falls from its peak and torque is lost.'));
    checks.push(C(Ipk > 0 && isFinite(Ipk) ? 'ok' : 'bad', 'srm.energy', 'Energy per stroke ' + num(Wst, 3) + ' J (' + num(Pag, 4) + ' W at the air gap, ' + num(fph, 4) + ' strokes per second per phase); the inductance rise ' + num(dL * 1e3, 3) + ' mH at utilisation ' + p.ku + ' needs ' + num(Ipk, 3) + ' A.', 'Check the inductance values against the machine design; a small rise needs a high current.'));
    checks.push(C(fchop >= 16e3 || Nchop < 3 ? 'ok' : 'warn', 'srm.chop', 'Chopping at ' + num(fchop / 1e3, 3) + ' kHz (' + p.chop + ' chopping, ' + p.dI + ' A band), ' + num(Nchop, 2) + ' events per stroke: ' + (fchop >= 16e3 ? 'above the audible range.' : Nchop < 3 ? 'the band is hit only a few times per stroke, so the noise is set by the stroke rate and not by a chopping tone.' : 'in the audible range, so expect a whine.'), 'Narrow the hysteresis band, use hard chopping, or fix the chopping frequency above 16 kHz with a PWM current loop.'));
    checks.push(C(Vds > p.VdsRating ? 'bad' : (Vds > lim ? 'warn' : 'ok'), 'srm.vds', 'Switch voltage ' + num(Vds, 4) + ' V (high bus plus ' + p.overshoot + '% overshoot) against a ' + num(lim, 4) + ' V derated limit.', 'Choose a switch with a higher rating or reduce the overshoot with a tighter loop.'));
    if (p.IdRating == null || !isFinite(p.IdRating)) checks.push(C('warn', 'srm.id', 'Switch current rating not entered. Peak phase current is ' + num(Ipk, 3) + ' A.', 'Enter the rating of the chosen switch.'));
    else { const li = p.IdRating * p.derate / 100; checks.push(C(Ipk > p.IdRating ? 'bad' : (Ipk > li ? 'warn' : 'ok'), 'srm.id', 'Peak phase current ' + num(Ipk, 3) + ' A against a ' + num(li, 4) + ' A derated limit.', 'Choose a switch with a higher current rating.')); }
    if (p.ILimit_A != null && isFinite(p.ILimit_A)) checks.push(C(p.ILimit_A >= Ipk * 1.3 ? 'ok' : 'warn', 'srm.ilim', 'Current trip ' + num(p.ILimit_A, 3) + ' A against a working peak of ' + num(Ipk, 3) + ' A.', 'Set the trip at least 30% above the working peak (and below the switch rating).'));
    checks.push(C(dVpct <= p.ripple_pct ? 'ok' : 'warn', 'srm.ripple', 'Link droop over one stroke about ' + num(dV, 3) + ' V (' + num(dVpct, 3) + '%) with ' + num(p.Clink_uF, 3) + ' uF, against ' + p.ripple_pct + '%.', 'Increase the link capacitance or add capacitance close to the legs.'));
    if (p.IcapRating == null || !isFinite(p.IcapRating)) checks.push(C('warn', 'srm.icap', 'Link capacitor ripple rating not entered. Ripple current is about ' + num(Icap, 3) + ' A rms.', 'Enter the rms current rating of the link capacitor.'));
    else checks.push(C(Icap > p.IcapRating ? 'bad' : (Icap > p.IcapRating * p.derate / 100 ? 'warn' : 'ok'), 'srm.icap', 'Link ripple current about ' + num(Icap, 3) + ' A rms against ' + num(p.IcapRating * p.derate / 100, 3) + ' A.', 'Use more capacitors in parallel or a higher rating.'));
    const need = 2 * (p.tprop_ns + p.tf_ns);
    if (p.topology === 'hbridge' || sync) checks.push(C(p.td_ns >= need ? 'ok' : 'bad', 'srm.dead', 'Dead time ' + p.td_ns + ' ns against ' + num(need, 3) + ' ns needed (twice the driver delay mismatch plus the fall time) in each leg of the H-bridge.', 'Raise the dead time or use a driver with a tighter delay match.'));
    if (sync && p.m === 4) {
      // Legs T1-T3 serve phases 1 and 3, legs T4-T6 serve phases 2 and 4. Those two phases are two steps (half a stroke) apart, so their conduction windows must not meet.
      const gap = 2 * Tph / p.m, used = Tc, lvl = used <= 0.9 * gap ? 'ok' : used <= gap ? 'warn' : 'bad';
      checks.push(C(lvl, 'srm.share', 'Phases 1 and 3 share the first three half-bridges and phases 2 and 4 the second three, so each pair must never conduct together. The two phases of a pair are ' + num(gap * 1e3, 3) + ' ms apart and one conduction window is ' + num(used * 1e3, 3) + ' ms (' + num(used / gap * 100, 3) + '% of the gap)' + (lvl === 'ok' ? '. While one phase conducts, the shared middle leg is only its low switch, so that node sits at the low rail, and the idle coil on the same node is blocked by the off-state body diodes of its own leg and carries no current; keep the idle leg\'s switches off. Fast edges on the middle node can still ring into the idle coil through its winding capacitance.' : '.'), 'Shorten the conduction fraction or the flux removal time so that the window stays well inside the gap.'));
    }
    if (p.wb && p.wb.res && p.wb.res.Pcu != null) {
      const rc = Cwdg / p.wb.res.Pcu;
      checks.push(C(Math.abs(rc - 1) <= 0.15 ? 'ok' : 'warn', 'srm.cu', 'Winding copper loss ' + num(Cwdg, 3) + ' W (' + num(Irms, 3) + ' A rms, ' + p.Rph + ' ohm per phase) against ' + num(p.wb.res.Pcu, 3) + ' W in the workbench at the rated point. The motor efficiency that follows is ' + num(etaM * 100, 3) + '% (workbench ' + num(p.wb.res.eta * 100, 3) + '%).', 'The rms current comes from the conduction window and the held current; adjust the conduction fraction to the workbench value, or check the phase resistance.'));
    } else checks.push(C(etaM >= 0.5 ? 'ok' : 'warn', 'srm.cu', 'Winding copper loss ' + num(Cwdg, 3) + ' W (' + num(Irms, 3) + ' A rms, ' + p.Rph + ' ohm per phase); with ' + num(p.Pfe_W, 3) + ' W of iron and friction loss the motor efficiency is ' + num(etaM * 100, 3) + '%.', 'Check the phase resistance and the iron loss against the workbench loss breakdown.'));
    const budget = Pe * 0.05;
    checks.push(C(Ploss <= budget ? 'ok' : (Ploss <= budget * 1.5 ? 'warn' : 'bad'), 'srm.loss', 'Converter loss ' + num(Ploss, 3) + ' W (conduction ' + num(p.m * (Pc_on + Pc_fw + Pc_dem), 3) + ', switching ' + num(p.m * Psw, 3) + ') against a ' + num(budget, 3) + ' W budget (5% of the electrical power).', 'Lower the chopping frequency, choose a lower Rds(on), or use soft chopping.'));
    checks.push(C('warn', 'srm.model', 'The inductance profile is two numbers and a utilisation factor. The current and torque ripple, the mutual coupling and saturation are not modelled.', 'Replace with measured or FE flux-linkage tables from the SRM workbench when they exist, and rerun.'));
    return { outputs: o, checks: checks, notes: ['Energy-conversion model; flux balance sets the conduction window.'] };
  }
  AUX.register({ id: 'srmleg', title: 'SRM phase legs', status: AUX.STATUS.draft, validity: 'Linear-inductance energy conversion with flux-balance window, soft or hard chopping', defaults: defaults, solve: solve });
})(typeof window !== 'undefined' ? window : globalThis);
