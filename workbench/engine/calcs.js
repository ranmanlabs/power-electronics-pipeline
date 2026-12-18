/* Calculation sheet: every equation the workbench uses, with the current values substituted, the result and the acceptance
   criterion it is judged against. The values come from the same solvers that drive the pass/fail status; each row that is
   judged by a check takes its level from that check, so the sheet cannot disagree with the rest of the workbench. */
(function (root) {
  'use strict';
  const AUX = root.AUX, M = AUX.modules, n = AUX.num, si = AUX.si;
  function build(S, E) {
    const secs = [], by = {}; E.blocks.forEach(b => { by[b.id] = b; });
    const lvl = (b, id) => { const c = b && b.checks.filter(x => x.id === id)[0]; return c ? c.level : null; };
    const sec = (id, title, note) => { const s = { id: id, title: title, note: note || '', rows: [] }; secs.push(s); return s; };
    const row = (s, name, eq, sub, val, unit, crit, level) => s.rows.push({ name: name, eq: eq, sub: sub, val: val, unit: unit || '', crit: crit || '', level: level || null });

    // ---- System
    { const s = sec('system', 'System: power chain and efficiency', 'The chain runs from the mains to the output; each block divides its output power by its efficiency.');
      row(s, 'Output power', 'Pout = sum of the outputs', E.Pout + ' W', E.Pout, 'W');
      row(s, 'Power at the DC link', 'Plink = Pstage,in + Paux,in', n(E.Plink, 5) + ' W', E.Plink, 'W');
      const chain = E.blocks.filter(b => b.id !== 'aux');
      const first = chain[0], Pmains = first ? first.Pin : E.Plink, eta = E.Pout / Pmains;
      row(s, 'Power from the mains', 'Pmains = Pin of the first block (' + (first ? first.title : '') + ')', n(Pmains, 5) + ' W', Pmains, 'W');
      row(s, 'Overall efficiency', 'η = Pout / Pmains', n(E.Pout, 5) + ' / ' + n(Pmains, 5), eta, '', 'at least the target ' + n(S.sys.effTarget * 100, 3) + '%', eta >= S.sys.effTarget ? 'ok' : 'bad');
      E.loss.forEach(l => row(s, l.id === 'auxload' ? l.title : 'Loss in ' + l.title, l.eq || 'Ploss = Pin × (1 − η)', '', l.loss, 'W'));
      row(s, 'Check: losses add up', 'Pmains − Pout = sum of the rows above', n(Pmains - E.Pout, 5) + ' W against ' + n(E.loss.reduce((a, l) => a + l.loss, 0), 5) + ' W', (d => Math.abs(d) < 1e-6 ? 0 : d)(Pmains - E.Pout - E.loss.reduce((a, l) => a + l.loss, 0)), 'W'); }

    // ---- EMI filter
    if (by.emi && by.emi.res) { const b = by.emi, p = b.p, o = b.res.outputs, s = sec('emi', 'Mains filter, surge and inrush', 'Differential-mode estimate only. Common-mode noise is not predicted.');
      row(s, 'Filter corner', 'fc = 1 / (2π √(L·C))', 'L = ' + p.Ldm_uH + ' µH, C = ' + p.Cx_uF + ' µF', o.fc, 'Hz');
      row(s, 'First-harmonic ripple current', 'I1 = 4 ΔIpp / π²', 'ΔIpp = ' + n(o.dIpp, 4) + ' A (phases added)', o.I1, 'A');
      const r0 = o.rows[0]; if (r0) {
        row(s, 'Noise at the first harmonic', 'V = 20 log10( 50 Ω × I1 / (n² √2) / 1 µV )', 'n = ' + r0.n + ', f = ' + si(r0.f, 'Hz'), r0.noise, 'dBµV');
        row(s, 'Limit at that frequency', 'Class B average limit, interpolated in log f', p.emcClass, r0.limit, 'dBµV');
        row(s, 'Attenuation needed', 'need = V − limit + margin', n(r0.noise, 4) + ' − ' + n(r0.limit, 4) + ' + ' + p.margin_dB, r0.need, 'dB');
        row(s, 'Attenuation of the filter', 'att = 40 × stages × log10(f / fc)', p.stages + ' × 40 × log10(' + si(r0.f, 'Hz') + ' / ' + si(o.fc, 'Hz') + ')', r0.att, 'dB'); }
      row(s, 'Worst spare attenuation over the harmonics', 'min over n of (att − need)', '', o.worst, 'dB', 'at least 0 dB', lvl(b, 'emi.dm'));
      row(s, 'Earth leakage', 'I = 2π f V Cy', 'f = ' + p.fline + ' Hz, V = ' + p.Vac_max + ' V, Cy = ' + p.Cy_nF + ' nF', o.leak, 'mA', 'at most ' + p.leakLimit_mA + ' mA', lvl(b, 'emi.leak'));
      row(s, 'Largest X-capacitor discharge resistor', 'R = t / (Cx,total × ln(Vpk / Vlimit))', 't = ' + p.tDis_s + ' s, Vlimit = ' + (p.vDis || 34) + ' V, Cx = ' + si(o.CxTot, 'F'), o.RdisMax, 'Ω', 'entered ' + si(p.Rdis_kohm * 1e3, 'Ω') + ' at most this', lvl(b, 'emi.dis'));
      row(s, 'Inrush peak current', 'I = Vpk / Rlimiter', 'Vpk = ' + n(Math.SQRT2 * p.Vac_max, 4) + ' V, R = ' + p.ntcR + ' Ω', o.Iinr, 'A', 'at most ' + p.inrushLimit + ' A', lvl(b, 'emi.inrush'));
      row(s, 'Energy into the limiter per start', 'E = ½ C V²', 'C = ' + si(p.Cbulk, 'F') + ', V = ' + n(Math.SQRT2 * p.Vac_max, 4) + ' V', o.E, 'J', 'at most 70% of its rating', lvl(b, 'emi.ntcj'));
      row(s, 'Varistor continuous rating', 'Vmov ≥ 1.15 × Vac,max', 'needed ' + n(1.15 * p.Vac_max, 4) + ' V', p.movVac, 'V ac', 'at least ' + n(1.15 * p.Vac_max, 4) + ' V', lvl(b, 'emi.movv'));
      row(s, 'Line current', 'I = Pin / (Vac,min × PF)', '', p.Iline, 'A', 'at most 80% of the ' + p.breaker_A + ' A supply = ' + n(0.8 * p.breaker_A, 4) + ' A', lvl(b, 'emi.line'));
      row(s, 'Filter, limiter and discharge loss', 'P = I²·DCR + Plimiter + V² / Rdischarge', '', o.Ploss, 'W'); }

    // ---- PFC
    if (by.pfc) { const b = by.pfc, p = b.p, o = b.res.outputs, s = sec('pfc', 'Totem-pole PFC', 'Continuous-conduction sizing at a set ripple ratio. Capacitor hold-up uses the ideal energy formula.');
      row(s, 'Input power', 'Pin = Pout / η', n(p.Pout, 5) + ' / ' + p.eta, o.Pin, 'W');
      row(s, 'Line current, rms at the lowest mains', 'Iin = Pin / (Vac,min × PF)', n(o.Pin, 5) + ' / (' + p.Vac_min + ' × ' + p.pf + ')', o.Iin_rms, 'A');
      row(s, 'Peak line current per phase', 'Ipk,ph = √2 × Iin / phases', '√2 × ' + n(o.Iin_rms, 4) + ' / ' + p.phases, o.Ipk_ph, 'A');
      row(s, 'Inductor ripple current', 'ΔI = ripple ratio × Ipk,ph', p.rippleRatio + '% × ' + n(o.Ipk_ph, 4), o.dI, 'A pk-pk');
      row(s, 'Inductance per phase', 'L = Vbulk / (4 f ΔI)', n(p.Vbulk, 4) + ' / (4 × ' + si(p.fsw * 1e3, 'Hz') + ' × ' + n(o.dI, 4) + ')', o.L, 'H', 'at least 20 µH (practical)', lvl(b, 'pfc.L') || 'ok');
      row(s, 'Inductor peak current', 'Ipk,L = Ipk,ph + ΔI / 2', '', o.Ipk_L, 'A');
      row(s, 'Inductor rms current', 'Irms,L = Ipk,ph / √2 (ripple neglected)', '', o.Irms_L, 'A');
      row(s, 'Boost headroom', 'Vbulk > √2 × Vac,max', n(p.Vbulk, 4) + ' V against ' + n(Math.SQRT2 * p.Vac_max, 4) + ' V', p.Vbulk - Math.SQRT2 * p.Vac_max, 'V', 'positive', lvl(b, 'pfc.boost') || lvl(b, 'pfc.hiline'));
      row(s, 'Capacitance for the ripple allowed', 'C = Pin / (2π fline × ΔV × Vbulk)', 'ΔV = ' + p.ripple_V + ' V', o.Crip, 'F');
      row(s, 'Capacitance for hold-up', 'C = 2 Pin t / (Vbulk² − Vmin²)', 't = ' + p.holdMs + ' ms, Vmin = ' + p.Vhold_min + ' V', o.Chold, 'F', 'at most the capacitance at −' + p.tolC + '% tolerance', lvl(b, 'pfc.hold'));
      row(s, 'Bulk ripple with the capacitor entered', 'ΔV = Pin / (2π fline × C × Vbulk)', 'C = ' + p.Cbulk_mF + ' mF (low corner ' + n(p.Cbulk_mF * (1 - p.tolC / 100), 4) + ' mF)', o.rippleLow, 'V pk-pk', 'at most ' + p.ripple_V + ' V at the low corner', lvl(b, 'pfc.ripple'));
      row(s, 'Switch voltage', 'Vds = Vbulk × (1 + overshoot)', p.overshoot + '% overshoot', o.Vds, 'V', 'at most ' + p.derate + '% of ' + p.VdsRating + ' V = ' + n(p.VdsRating * p.derate / 100, 4) + ' V', lvl(b, 'pfc.vds')); }

    // ---- Half-bridge
    if (by.stage && by.stage.model && by.stage.res && by.stage.res.outputs.ops) { const b = by.stage, p = b.p, o = b.res.outputs, s = sec('stage', 'Half-bridge series-resonant inverter (induction heater)', 'Exact steady state of the ideal circuit: square wave 0 to Vdc with all its harmonics, load resistance fixed, operation above resonance. The first-harmonic figures are shown alongside for comparison.');
      const nom = o.ops[1], op = nom.op, R = p.Rwork + p.Rcoil;
      row(s, 'Resonant frequency', 'f0 = 1 / (2π √(L·C))', 'L = ' + p.L_uH + ' µH, C = ' + p.C_uF + ' µF', o.f0, 'Hz');
      row(s, 'Quality factor', 'Q = 2π f0 L / (Rwork + Rcoil)', '2π × ' + si(o.f0, 'Hz') + ' × ' + p.L_uH + ' µH / ' + n(R, 4) + ' Ω', o.Q, '');
      row(s, 'Fundamental of the bridge voltage', 'Vf = 2 Vdc / π', 'Vdc = ' + p.Vdc_nom + ' V', 2 * p.Vdc_nom / Math.PI, 'V pk');
      row(s, 'Power', 'P = f × Vdc × C × Δvc over the high half-period × Rwork / R  (exact; y(T/2) = −y(0) with E = exp(A T/2))', 'solved for f with P = ' + p.Pwork + ' W; first-harmonic estimate at that f: ' + n(op.Pfha, 4) + ' W', op.Pwork, 'W', 'equal to the power wanted', lvl(b, 'hb.power') || 'ok');
      row(s, 'Operating frequency, nominal bus', 'f from the power equation (bisection above f0)', '', nom.f, 'Hz', 'between ' + si(o.fLo, 'Hz') + ' and ' + si(o.fHi, 'Hz') + ' at every bus corner', lvl(b, 'hb.freq'));
      row(s, 'Power available at the lowest frequency, low bus', 'P at f = fLo, Vdc low', '', o.Pmax_lo, 'W', 'at least ' + p.Pwork + ' W', lvl(b, 'hb.auth'));
      row(s, 'Coil current, peak', 'largest |i| over the period (exact)', 'first-harmonic estimate ' + n(2 * p.Vdc_nom / Math.PI / Math.hypot(R, 2 * Math.PI * nom.f * p.L_uH * 1e-6 - 1 / (2 * Math.PI * nom.f * p.C_uF * 1e-6)), 4) + ' A', op.Ipk, 'A');
      row(s, 'Phase of the fundamental current', 'φ = atan(X / R)', '', op.phi * 180 / Math.PI, '°');
      row(s, 'Current at turn-off', 'Ioff = i at the end of the high half-period (exact)', 'first-harmonic estimate Ipk × sin φ would give ' + n(2 * p.Vdc_nom / Math.PI / Math.hypot(R, 2 * Math.PI * nom.f * p.L_uH * 1e-6 - 1 / (2 * Math.PI * nom.f * p.C_uF * 1e-6)) * Math.sin(op.phi), 4) + ' A', op.Ioff, 'A');
      const need = 2 * p.Qoss_nC * 1e-9 / (p.td_ns * 1e-9), ioffMin = Math.min.apply(null, o.ops.map(x => x.op.Ioff));
      row(s, 'Current needed for zero-voltage turn-on', 'Ioff ≥ 2 Qoss / td', '2 × ' + p.Qoss_nC + ' nC / ' + p.td_ns + ' ns', need, 'A', 'smallest Ioff at the three bus corners (' + n(ioffMin, 3) + ' A) at least 1.5 × this', lvl(b, 'hb.zvs'));
      row(s, 'Switch rms current', 'Isw = Irms / √2  (each switch conducts half the period)', '', op.Isw, 'A');
      row(s, 'Capacitor peak voltage', 'Vc,pk = Vdc / 2 + largest resonant swing (exact)', 'Vdc / 2 = ' + n(p.Vdc_nom / 2, 4) + ' V, resonant ' + n(op.Vc, 4) + ' V, ' + (p.capTopology === 'split' ? 'split capacitors' : 'single series capacitor'), op.Vc_pk, 'V', 'within the derated rating (worst bus corner)', lvl(b, 'hb.vc'));
      row(s, 'Coil peak voltage', 'Vcoil = Ipk × √(R² + (2π f L)²)', '', op.Vcoil, 'V', 'within the insulation limit', lvl(b, 'hb.vcoil'));
      row(s, 'Switch voltage', 'Vds = Vdc,high × (1 + overshoot)', 'overshoot ' + p.overshoot + '%', o.Vds, 'V', 'at most ' + n(p.VdsRating * p.derate / 100, 4) + ' V', lvl(b, 'hb.vds'));
      row(s, 'Losses at the nominal corner', 'Pcond = 2 Isw² Rds;  Poff = V Ioff tf f;  Pcap = Irms² ESR', '', op.Pin - op.Pwork, 'W (total incl. coil)');
      row(s, 'Efficiency to the workpiece', 'η = Pwork / Pin', '', o.eta, ''); }

    // ---- SRM phase legs
    if (by.stage && by.stage.model === M.srmleg) { const b = by.stage, p = b.p, o = b.res.outputs, s = sec('stage', 'SRM phase legs (switched-reluctance drive)', 'Energy-conversion model with a flux-balance window. The inductance profile is two numbers and a utilisation factor; the current is a rise, a held top and a fall.');
      const Vlow = p.Vdc * (1 - p.busTol / 100), ck = id => lvl(b, id);
      row(s, 'Shaft torque', 'T = Pshaft / ω,  ω = 2π n / 60', n(p.Pshaft, 4) + ' / ' + n(o.w, 4), o.T, 'N m');
      row(s, 'Air-gap power', 'Pag = Pshaft + iron, friction and windage loss', n(p.Pshaft, 4) + ' + ' + n(p.Pfe_W, 4), o.Pag, 'W');
      row(s, 'Strokes per second per phase', 'f = Nr n / 60', p.Nr + ' × ' + p.rpm + ' / 60', o.fph, 'Hz');
      row(s, 'Energy per stroke', 'W = Pag / (m f)', n(o.Pag, 4) + ' / (' + p.m + ' × ' + n(o.fph, 4) + ')', o.Wst, 'J');
      row(s, 'Peak phase current', 'Ipk = √(2 W / (ku (La − Lu)))', 'ku = ' + p.ku + ', La − Lu = ' + n(p.La_mH - p.Lu_mH, 3) + ' mH', o.Ipk, 'A', 'finite and positive', ck('srm.energy'));
      if (p.wb && p.wb.Tc != null && p.wb.Tpk != null) row(s, 'Shaft torque against the workbench targets', 'T = Pshaft / ω', n(p.Pshaft, 4) + ' W / ' + n(o.w, 4) + ' rad/s', o.T, 'N m', 'at most the continuous target ' + p.wb.Tc + ' N m (peak target ' + p.wb.Tpk + ' N m)', ck('srm.torque'));
      if (p.wb && p.wb.IpkWb) row(s, 'Peak current against the workbench design', 'ku (La − Lu) needed = 2 W / Ipk,wb²', 'W = ' + n(o.Wst, 4) + ' J, Ipk,wb = ' + p.wb.IpkWb + ' A', o.kuDLimplied, 'mH', 'model Ipk within 15% of ' + p.wb.IpkWb + ' A', ck('srm.wb'));
      row(s, 'Flux linkage at the peak', 'λ = La × saturation fraction × Ipk', p.La_mH + ' mH × ' + p.ksatA + ' × ' + n(o.Ipk, 4), o.lam, 'V s');
      row(s, 'Minimum time to build and remove the flux', 'trF + tfall = 2 λ / Vlow', '2 × ' + n(o.lam, 4) + ' / ' + n(Vlow, 4), o.trF + o.tfall, 's', 'less than the conduction window ' + n(o.Tc * 1e3, 3) + ' ms', ck('srm.flux'));
      row(s, 'Highest speed the window holds the flux', 'nmax = 60 q Vlow / (2 λ Nr)', 'q = ' + p.q, o.nMax, 'rpm', 'at least 1.3 × rated speed = ' + n(1.3 * p.rpm, 4) + ' rpm', ck('srm.flux'));
      if (p.topology === 'sync6') row(s, 'Body-diode conduction per phase', 'Pd = 2 Vf Ipk td (fchop thold + 2) fph + 2 Vf (Ith / 2) ttail fph', 'Vf = ' + p.Vf + ' V, td = ' + p.td_ns + ' ns, Ith = ' + p.Ith_A + ' A', o.Pdead, 'W', 'small next to the channel loss');
      row(s, 'Voltage to hold the current while L rises', 'e = Ipk ω (La − Lu) / (2π / (m Nr)),  need = e + Ipk Rph', 'e = ' + n(o.e, 4) + ' V, Ipk Rph = ' + n(o.Ipk * p.Rph, 4) + ' V', o.e + o.Ipk * p.Rph, 'V', 'less than the low bus ' + n(Vlow, 4) + ' V (margin 1.3 × in speed)', ck('srm.hold'));
      row(s, 'Highest speed the current can be held', 'n = rated × (Vlow − Ipk Rph) / e', '', o.nHold, 'rpm', 'at least 1.3 × rated speed', ck('srm.hold'));
      row(s, 'Inductance rise covered by the hold', 'ku ≈ ω thold / (2π / (m Nr))', 'thold = ' + n(o.thold * 1e3, 4) + ' ms', Math.min(1, o.w * Math.max(o.thold, 0) / o.stepAng), '', 'within 25% of the entered ' + p.ku, ck('srm.ku'));
      row(s, 'Turn-on time fraction while holding', 'D = voff / (von + voff)', 'von = ' + n(o.vOn, 4) + ' V, voff = ' + n(o.vOff, 4) + ' V', o.Don, '');
      row(s, 'Chopping frequency', 'f = 1 / (ton + toff),  ton = L ΔI / von,  toff = L ΔI / voff', 'L = ' + n(p.La_mH * p.ksatA, 3) + ' mH, ΔI = ' + p.dI + ' A', o.fchop, 'Hz', 'above 16 kHz, or fewer than 3 events per stroke', ck('srm.chop'));
      row(s, 'Phase rms current', 'Irms = Ipk √((tr/3 + thold + tfall/3) / Tph)', '', o.Irms, 'A');
      row(s, 'Winding copper loss', 'Pcu = m Irms² Rph', p.m + ' × ' + n(o.Irms, 4) + '² × ' + p.Rph, o.Cwdg, 'W', p.wb && p.wb.res && p.wb.res.Pcu != null ? 'within 15% of the workbench ' + n(p.wb.res.Pcu, 4) + ' W' : 'motor efficiency of at least 50%', ck('srm.cu'));
      row(s, 'Electrical power into the machine', 'Pe = Pag + Pcu', n(o.Pag, 4) + ' + ' + n(o.Cwdg, 4), o.Pe, 'W');
      row(s, 'Motor efficiency', 'ηm = Pshaft / Pe', n(p.Pshaft, 4) + ' / ' + n(o.Pe, 4), o.etaM, '');
      row(s, 'Link droop per stroke', 'ΔV = Ipk (tr/2 + thold D) / C', 'C = ' + p.Clink_uF + ' µF', o.dV, 'V', 'at most ' + p.ripple_pct + '% = ' + n(p.Vdc * p.ripple_pct / 100, 3) + ' V', ck('srm.ripple'));
      row(s, 'Link capacitor ripple current', 'Icap = √(Ilink,rms² − Idc²)', 'Idc = ' + n(o.Idc, 3) + ' A', o.Icap, 'A rms', 'within the derated rating', ck('srm.icap'));
      row(s, 'Switch peak voltage', 'Vds = Vdc,high × (1 + overshoot)', '', o.Vds, 'V', 'at most ' + n(o.lim, 4) + ' V', ck('srm.vds'));
      row(s, 'Converter conduction loss', 'Pc = m (2 Rds Ipk² (tr/3 + D thold) + freewheel + removal) / Tph', '', p.m * (o.Pc_on + o.Pc_fw + o.Pc_dem), 'W');
      row(s, 'Converter switching loss', 'Psw = m Esw (fchop thold + 2) f,  Esw scaled with current and voltage', 'Esw = ' + n(o.Esw * 1e6, 3) + ' µJ', p.m * o.Psw, 'W');
      row(s, 'Converter loss against budget', 'Ploss = Pconduction + Pswitching', '', o.Ploss, 'W', 'at most 5% of Pe = ' + n(o.Pe * 0.05, 3) + ' W', ck('srm.loss'));
      row(s, 'Efficiency, shaft over bus', 'η = Pshaft / (Pe + Ploss)', '', o.eta, ''); }
    if (E.srmc) { const o = E.srmc.outputs, s = sec('srmc', 'Position sensing and current loop (SRM)', 'How finely the rotor position and the phase current have to be read for the model above to hold.'), cc = id => (E.srmc.checks.filter(x => x.id === id)[0] || {}).level;
      row(s, 'Counts across one stroke', 'N = counts per revolution × stroke angle / 360', '', o.cps, '', 'at least 100', cc('srmc.pos'));
      row(s, 'Samples in one on-pulse', 'N = ton × sampling rate', '', o.sampPerOn, '', 'at least 5', cc('srmc.samp'));
      row(s, 'Overshoot from the loop delay', 'ΔI = von / L × delay', '', o.dIdelay, 'A', 'at most the band', cc('srmc.over'));
      row(s, 'Current converter step', 'step = 2 range / 2^bits', '', o.lsb, 'A', 'at most a tenth of the band', cc('srmc.adc'));
      row(s, 'Conduction window', 'window = Tc × speed × 360', '', o.window, '° mech', 'within 15° of advance + dwell + removal', cc('srmc.angle')); }
    // ---- Auxiliary supply
    if (by.aux && by.aux.fb) { const b = by.aux, p = b.p, o = b.fb.outputs, lo = o.ops[0], s = sec('aux', 'Auxiliary supply (flyback, discontinuous conduction)', 'Sized at the lowest link voltage; checked at the three corners.');
      row(s, 'Input power', 'Pin = Pout / η', n(p.Pout, 4) + ' / ' + p.eta, o.Pin, 'W');
      row(s, 'Primary inductance', 'Lp = η Vin,min² Dmax² / (2 Pout f)', 'Vin,min = ' + p.Vin_min + ' V, Dmax = ' + p.Dmax + ', f = ' + p.fsw + ' kHz', o.Lp, 'H');
      row(s, 'Turns ratio', 'n = Vr / (Vo + Vf)', p.Vr + ' / (' + p.Vo + ' + ' + p.Vf + ')', o.n, '');
      row(s, 'Primary peak current', 'Ipk = √(2 Pin / (Lp f))', '', lo.Ipk, 'A');
      row(s, 'Primary duty', 'D = Ipk Lp f / Vin', '', lo.D, '');
      row(s, 'Secondary conduction time', 'D2 = Ipk Lp f / Vr', '', lo.D2, '');
      row(s, 'Conduction mode margin', 'D + D2 < 1', '', lo.sum, '', 'below 0.9 for margin', lvl(b, 'fb.dcm'));
      row(s, 'Primary rms current', 'Irms = Ipk √(D / 3)', '', lo.Irms_p, 'A');
      row(s, 'Secondary peak and rms current', 'Is,pk = n Ipk;  Is,rms = Is,pk √(D2eff / 3)', 'D2eff = min(D2, 2 Iout / Is,pk)', lo.Isec_rms, 'A rms');
      row(s, 'Switch peak voltage', 'Vds = Vin,max + clamp × Vr', n(p.Vin_max, 4) + ' + ' + p.clampFactor + ' × ' + p.Vr, o.Vds_pk, 'V', 'at most ' + n(p.VdsRating * p.derate / 100, 4) + ' V', lvl(b, 'fb.vds'));
      row(s, 'Rectifier reverse voltage', 'PIV = Vo + Vin,max / n', '', o.PIV, 'V');
      const worst = Math.max.apply(null, o.loss.map(l => l.total));
      row(s, 'Worst-case switch, diode and clamp loss', 'Pcond + Poff + Pcoss + Pdiode + Pclamp', '', worst, 'W', 'at most 70% of the budget ' + n(o.budget, 3) + ' W', lvl(b, 'fb.loss'));
      row(s, 'Output capacitance', 'C = Iout (1 − D2eff) / (f × (ripple − ESR × Is,pk))', '', o.Cmin, 'F', 'finite: ESR below ' + n(o.ESRmax, 3) + ' mΩ', lvl(b, 'fb.cout'));
      row(s, 'Energy balance', '½ Lp Ipk² f / Pin = 1', '', o.energyCheck, '', 'equal to 1 (internal consistency)', Math.abs(o.energyCheck - 1) < 1e-9 ? 'ok' : 'bad'); }

    // ---- Interface and control
    if (E.ctl) { const c = E.ctl, o = c.outputs, p = Object.assign({}, M.control.defaults, S.ctl || {}), s = sec('ctl', 'Interface and control (heater)', 'Power setpoint to frequency, timer resolution, vessel detection. Utensil classes are assumptions until measured.');
      row(s, 'Setpoint converter step', 'ΔP = (Pmax − Pmin) / 2^bits', '(' + p.PsetMax_W + ' − ' + p.PsetMin_W + ') / 2^' + p.adcBits, o.adcStep, 'W');
      row(s, 'Setpoint noise', 'noise = noise counts × step / Pmax', '', o.noisePct, '%', 'at most the hysteresis ' + p.hyst_pct + '%', c.checks.filter(x => x.id === 'ctl.noise')[0].level);
      row(s, 'Lowest power frequency control holds', 'P at f = fmax, high bus', '', o.Pfloor, 'W', 'at most the lowest power asked for (' + p.PsetMin_W + ' W)', c.checks.filter(x => x.id === 'ctl.floor')[0].level);
      row(s, 'Highest power available', 'P at f = fLo, low bus', '', o.PmaxLo, 'W', 'at least ' + p.PsetMax_W + ' W', c.checks.filter(x => x.id === 'ctl.max')[0].level);
      row(s, 'Frequency step per timer count', 'Δf ≈ f² / fclk', 'fclk = ' + n(o.fclk / 1e6, 4) + ' MHz', o.rows[o.rows.length - 1].df, 'Hz (at full power)');
      row(s, 'Power step per count', 'ΔP/P = |dP/df| × Δf / P', '', o.worstStep, '%', 'at most ' + p.stepTarget_pct + '%', c.checks.filter(x => x.id === 'ctl.step')[0].level);
      if (c.vessel) { const v = c.vessel;
        row(s, 'Weakest allowed vessel, resistance seen', 'Rtot = Rwork × multiplier + Rcoil', v.weakest ? v.weakest.name : '', v.rA ? v.rA[0] : null, 'Ω');
        row(s, 'Strongest refused utensil, resistance seen', 'Rtot as above', '', v.rR ? v.rR[1] : null, 'Ω', 'allowed over refused by at least ' + p.detectMargin + ' ×', (c.checks.filter(x => x.id === 'ctl.detect')[0] || {}).level);
        row(s, 'Accepted inductance range', 'L = (X + 1/(ωC)) / ω from the probe reading', '', v.lA ? v.lA[0] : null, 'µH', v.lA ? 'to ' + n(v.lA[1], 4) + ' µH' : '');
        row(s, 'Inductance uncertainty from the capacitor tolerance', 'δL = tolC / (ω² C)', 'ω = 2π × ' + p.fProbe_kHz + ' kHz', v.dL, 'µH');
        row(s, 'Detection margin, resistance and inductance', 'smallest over refused classes of the best of: R_acc,min / R; (L_acc,min − δL) / (L + δL); (L − δL) / (L_acc,max + δL)', v.closest ? 'closest: ' + v.closest.name : '', v.marginRL, '×', 'at least ' + p.detectMargin + ' ×', (c.checks.filter(x => x.id === 'ctl.detect')[0] || {}).level);
        row(s, 'Timing accuracy for a 10% resistance error', 'δt = 0.1 / (tan φ × 2π fprobe)', 'fprobe = ' + p.fProbe_kHz + ' kHz', v.tReq != null ? v.tReq * 1e9 : null, 'ns', 'at least 5 timer counts (' + n(5 * v.tRes * 1e9, 3) + ' ns)', (c.checks.filter(x => x.id === 'ctl.phase')[0] || {}).level);
        row(s, 'Current rise when the vessel is lifted', 'Ipk without the vessel ÷ Ipk with it, at the full-power frequency', '', v.nvFactor, '×', 'trip set below the switch rating at this current', (c.checks.filter(x => x.id === 'ctl.remove')[0] || {}).level); } }
    return secs;
  }
  AUX.register({ id: 'calcs', title: 'Calculation sheet', status: AUX.STATUS.draft, validity: 'Mirrors the solvers; every row tied to a check takes its level from it', build: build });
})(typeof window !== 'undefined' ? window : globalThis);
