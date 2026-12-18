# Parts proposal: induction-heater-2026-12-18

Generated 2026-12-18 from `induction-heater-2026-12-18.parts.json` (requirements dated 2026-12-18), for 5 boards.

Every part here is a **proposal**. An engineer checks it against its datasheet (and anything listed under 'to check') and signs it off in the BOM.

The study still had 7 open checks when the requirements were written: some limits may change.

| Ref | Part | Proposed | Status | Cost per board | Stock |
|---|---|---|---|---|---|
| F1 | Mains input fuse | 1 × SCHURTER Inc. 8020.5023.G | meets | 137.72 INR | 2993 |
| RV1 | Mains surge varistor | 1 × TDK B72214U2321K502 | unverified | 56.14 INR | 2912 |
| CX1-CX2 | X2 capacitor, line to line | 2 × Cornell Dubilier Knowles 155MKP275K | meets | 245.50 INR | 5362 |
| CY1-CY4 | Y capacitor, line or neutral to protective earth | 4 × KEMET C747U392MYVDBA7317 | meets | 230.16 INR | 1941 |
| L1-L2 | Differential-mode filter choke | 2 × TE Connectivity 800414-SF | unverified | 1321.06 INR | 880 |
| L3 | Common-mode choke: NOT SIZED YET (the EMI model covers differential mode only) | made in-house | custom | | |
| RT1 | Inrush-limiting thermistor | 1 × Eaton - Electronics Division ICL121D11MIB | unverified | 21.89 INR | 305 |
| K1 | NTC bypass relay | 1 × Amphenol Anytek AHQSH115LM1F00G | meets | 92.62 INR | 200 |
| R1, R2 | X-capacitor discharge resistors, two in series | 2 × KOA Speer Electronics, Inc. RK73H2ETTD1153F | unverified | 19.27 INR | 9790 |
| Q1-Q4 | Totem-pole PFC fast leg switches (2 phases) | 4 × Littelfuse/IXYS IXSG40N65L2K | meets | 2246.93 INR | 1963 |
| Q5, Q6 | Totem-pole PFC line-frequency leg | 2 × Infineon Technologies IPP60R016CM8XKSA1 | meets | 1815.62 INR | 956 |
| L10-L11 | PFC boost inductor (wound to the OpenMagnetics design) | made in-house | custom | | |
| C10… | Bulk capacitor bank | 11 × Chemi-Con EKMR451VSN471MR45S | meets | 6554.28 INR | 2927 |
| Q20, Q21 | Half-bridge inverter switches | 2 × Infineon Technologies IPP60R016CM8XKSA1 | meets | 1815.62 INR | 956 |
| C20… | Resonant capacitor (single series) | 2 × KEMET C4ASYBW3220A3FJ | unverified | 1847.99 INR | 43 |
| C30… | Film DC-link capacitor at the bridge (switching current) | 2 × Panasonic Industry ECW-FJ60685J | unverified | 345.61 INR | 184 |
| U20 | Isolated half-bridge gate driver | 1 × Infineon Technologies 2ED3140MC12LXUMA1 | meets | 232.96 INR | 2753 |
| L20 | Work coil (wound to the field-model design) | made in-house | custom | | |
| Q40 | Auxiliary flyback switch | 1 × Good-Ark Semiconductor GSJH4N90 | meets | 153.44 INR | 998 |
| D40 | Auxiliary output rectifier | 1 × SMC Diode Solutions DSS110U | meets | 21.52 INR | 302256 |
| C40 | Auxiliary output capacitor | 2 × KEMET ESY337M025AG8AA | meets | 53.14 INR | 9397 |
| T40 | Flyback transformer (wound to the OpenMagnetics design) | made in-house | custom | | |

## F1: Mains input fuse

| Requirement | Limit | Basis |
|---|---|---|
| current_A | ≥ 16 | input RMS current 12 A at 180 V / 0.75 |
| voltage_Vac | ≥ 277 | highest mains 277 V rms |
| i2t_A2s | ≥ 94.81 | inrush pulse 27.49 A²s (32.64 A peak, decaying with the 12 Ω cold limiter and the 4.3 mF bulk capacitor: I²·R·C/2) / 0.29 |
| speed | one of slow | time-delay (slow-blow): the inrush and the X-capacitor charge at every switch-on, and line surges, must not age the element |

- The pulse estimate ignores the line and filter impedance, so it is on the high side.
- Needs a holder or clips unless an axial PCB-mount version is chosen; the power board's footprint decides.
- Rule: Fuse rated current at least the input RMS current divided by 0.75 (fuse rerating at ambient), voltage at least the highest mains RMS voltage. Melting I²t at least the inrush pulse I²t divided by 0.29: a fuse that sees the pulse at every switch-on (about 10,000 times in its life) should be loaded to no more than about 29% of its melting I²t (fuse makers' pulse guidance; confirm with the chosen fuse's pulse curve).

Searched for: `fuse 16A 300VAC`; `fuse 16A 400VAC`; `fuse 16A 500VAC`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [SCHURTER Inc. 8020.5023.G](https://www.digikey.in/en/products/detail/schurter-inc/8020-5023-G/6569079) Bulk | meets | 1 | 137.72 INR | 2993 |  |
| 2 | [SCHURTER Inc. 8020.5023](https://www.digikey.in/en/products/detail/schurter-inc/8020-5023/6568975) Bulk | meets | 1 | 140.15 INR | 1675 |  |
| 3 | [Littelfuse Inc. 0477016.MXP](https://www.digikey.in/en/products/detail/littelfuse-inc/0477016-MXP/1979197) Bulk | meets | 1 | 264.59 INR | 3849 |  |
| 4 | [Littelfuse Inc. 0477016.MXEP](https://www.digikey.in/en/products/detail/littelfuse-inc/0477016-MXEP/1982214) Bulk | meets | 1 | 279.93 INR | 11469 |  |
| 5 | [Eaton - Electronics Division BK-S505H-V-16-R](https://www.digikey.in/en/products/detail/eaton-electronics-division/BK-S505H-V-16-R/16053028) Bulk | meets | 1 | 329.52 INR | 285 |  |

97 parts checked: 9 meet every catalogued requirement.

## RV1: Mains surge varistor

| Requirement | Limit | Basis |
|---|---|---|
| vac_V | ≥ 277, ≤ 320 | continuous rating above the highest mains 277 V, up to the 320 V the study assumes |
| surge_A | ≥ 1k | surge current entered (1000 A, 8/20 µs) |

- Clamping voltage at the expected surge current must stay below what downstream parts withstand (650 V): read it from the V-I curve, not the headline figure.

Searched for: `varistor 320VAC`; `varistor 277VAC`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [TDK B72214U2321K502](https://www.digikey.in/en/products/detail/tdk/B72214U2321K502/10263852) Bulk | unverified | 1 | 56.14 INR | 2912 | check: surge_A |
| 2 | [TDK B72214Q0321K502](https://www.digikey.in/en/products/detail/tdk/B72214Q0321K502/10263032) Bulk | unverified | 1 | 133.79 INR | 2575 | check: surge_A |
| 3 | [TDK B72220X3321K502](https://www.digikey.in/en/products/detail/tdk/B72220X3321K502/11488428) Bulk | unverified | 1 | 771.87 INR | 1300 | check: surge_A |
| 4 | [TDK B72214T2321K106](https://www.digikey.in/en/products/detail/tdk/B72214T2321K106/10263842) Bulk | unverified | 1 | 68.57 INR | 0 | check: surge_A; sold in 1960 minimum |
| 5 | [TDK B72214R2321K501](https://www.digikey.in/en/products/detail/tdk/B72214R2321K501/22594178) Bulk | unverified | 1 | 79.07 INR | 0 | check: vac_V, surge_A; sold in 4800 minimum |

6 parts checked: 0 meet every catalogued requirement.

## CX1-CX2: X2 capacitor, line to line

| Requirement | Limit | Basis |
|---|---|---|
| cap_F | ≥ 1.17µ, ≤ 1.625µ | 1.3 µF per filter stage (-10% / +25% to allow the next standard value) |
| voltage_Vac | ≥ 277 | highest mains |
| safety_class | one of X2, X1 | line-to-line across mains |

- Rule: Safety capacitors (X2, Y2) rated for at least the highest mains RMS voltage.

Searched for: `X2 capacitor 1.2uF 310VAC`; `X2 safety capacitor 1.2uF`; `X2 capacitor 1.5uF 310VAC`; `X2 safety capacitor 1.5uF`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Cornell Dubilier Knowles 155MKP275K](https://www.digikey.in/en/products/detail/cornell-dubilier-knowles/155MKP275K/5411113) Bulk | meets | 2 | 245.50 INR | 5362 |  |
| 2 | [Cornell Dubilier Knowles 155MKP275KG](https://www.digikey.in/en/products/detail/cornell-dubilier-knowles/155MKP275KG/5411114) Bulk | meets | 2 | 266.64 INR | 38 |  |
| 3 | [KEMET R463R415040M1K](https://www.digikey.in/en/products/detail/kemet/R463R415040M1K/18192525) Tray | meets | 2 | 268.14 INR | 178 |  |
| 4 | [Würth Elektronik 890334027012CS](https://www.digikey.in/en/products/detail/würth-elektronik/890334027012CS/5038891) Bulk | meets | 2 | 400.44 INR | 135 |  |
| 5 | [Würth Elektronik 890334026030CS](https://www.digikey.in/en/products/detail/würth-elektronik/890334026030CS/5038888) Bulk | meets | 2 | 456.58 INR | 13773 |  |

40 parts checked: 17 meet every catalogued requirement.

## CY1-CY4: Y capacitor, line or neutral to protective earth

| Requirement | Limit | Basis |
|---|---|---|
| cap_F | ≥ 2.65n, ≤ 5.3n | at most the 5.3 nF that keeps earth leakage under 5 mA |
| voltage_Vac | ≥ 277 | highest mains |
| safety_class | one of Y2, Y1 | line to protective earth |

- Rule: Safety capacitors (X2, Y2) rated for at least the highest mains RMS voltage.

Searched for: `Y2 capacitor 3.9nF 310VAC`; `Y2 safety capacitor 3.9nF`; `Y2 capacitor 4.7nF 310VAC`; `Y2 safety capacitor 4.7nF`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [KEMET C747U392MYVDBA7317](https://www.digikey.in/en/products/detail/kemet/C747U392MYVDBA7317/17838352) Cut Tape (CT) | meets | 4 | 230.16 INR | 1941 |  |
| 2 | [KEMET C741U392MYVDBA7317](https://www.digikey.in/en/products/detail/kemet/C741U392MYVDBA7317/17838359) Cut Tape (CT) | meets | 4 | 278.81 INR | 1487 |  |
| 3 | [KEMET C771U472MYWDBAWL50](https://www.digikey.in/en/products/detail/kemet/C771U472MYWDBAWL50/17838365) Bag | meets | 4 | 308.37 INR | 477 |  |
| 4 | [KEMET C751U472MYVDBA7317](https://www.digikey.in/en/products/detail/kemet/C751U472MYVDBA7317/17838272) Cut Tape (CT) | meets | 4 | 347.67 INR | 3885 |  |
| 5 | [KEMET C751U472MYVDBAWL50](https://www.digikey.in/en/products/detail/kemet/C751U472MYVDBAWL50/17838333) Bag | meets | 4 | 363.38 INR | 315 |  |

40 parts checked: 35 meet every catalogued requirement.

## L1-L2: Differential-mode filter choke

| Requirement | Limit | Basis |
|---|---|---|
| inductance_H | ≥ 139.5µ | 155 µH entered (−10%); check it holds at 16.97 A peak, i.e. not saturating |
| current_A | ≥ 15 | input RMS current / 0.8 |
| dcr_ohm | ≤ 25m | resistance the loss figure assumes |


Searched for: `139.5uH 15A power inductor`; `differential mode choke`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [TE Connectivity 800414-SF](https://www.digikey.in/en/products/detail/wec/800414-SF/29353812) Tray | unverified | 2 | 1321.06 INR | 880 | check: inductance_H, current_A, dcr_ohm |
| 2 | [TE Connectivity 800429-SF](https://www.digikey.in/en/products/detail/wec/800429-SF/29354401) Tube | unverified | 2 | 1412.75 INR | 548 | check: inductance_H, current_A, dcr_ohm |
| 3 | [TE Connectivity AMP Connectors 800421-SF](https://www.digikey.in/en/products/detail/wec/800421-SF/30339425) Tray | unverified | 2 | 596.91 INR | 100 | check: inductance_H, current_A, dcr_ohm; sold in 25 minimum |

3 parts checked: 0 meet every catalogued requirement.

## L3: Common-mode choke: NOT SIZED YET (the EMI model covers differential mode only)

- Size from a pre-compliance scan of the first board, or add a common-mode model. Rated current at least 15 A.

Made in-house: not searched.

## RT1: Inrush-limiting thermistor

| Requirement | Limit | Basis |
|---|---|---|
| r25_ohm | ≥ 9.6, ≤ 14.4 | 12 Ω ±20% |
| energy_J | ≥ 329.9 | energy absorbed charging the bulk capacitor, 329.9 J |

- Bypassed by a relay after start-up, so its steady current rating matters only if the relay fails to close.

Searched for: `inrush current limiter 12 ohm`; `NTC thermistor inrush 12R`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Eaton - Electronics Division ICL121D11MIB](https://www.digikey.in/en/products/detail/eaton-electronics-division/ICL121D11MIB/16904064) Bulk | unverified | 1 | 21.89 INR | 305 | check: energy_J |
| 2 | [Eaton - Electronics Division ICL101D11MIB](https://www.digikey.in/en/products/detail/eaton-electronics-division/ICL101D11MIB/16904081) Bulk | unverified | 1 | 24.89 INR | 933 | check: energy_J |
| 3 | [Eaton - Electronics Division ICL121D13MIC](https://www.digikey.in/en/products/detail/eaton-electronics-division/ICL121D13MIC/16904023) Bulk | unverified | 1 | 28.82 INR | 980 | check: energy_J |
| 4 | [Cantherm MF72-012D7](https://www.digikey.in/en/products/detail/cantherm/MF72-012D7/1190926) Bulk | unverified | 1 | 35.93 INR | 2822 | check: energy_J |
| 5 | [Bourns Inc. BN-LG05Y120MYB](https://www.digikey.in/en/products/detail/bourns-inc/BN-LG05Y120MYB/19241368) Bag | unverified | 1 | 36.30 INR | 389 | check: energy_J |

100 parts checked: 0 meet every catalogued requirement.

## K1: NTC bypass relay

| Requirement | Limit | Basis |
|---|---|---|
| contact_A | ≥ 15 | input RMS current / 0.8 |
| contact_Vac | ≥ 277 | highest mains |

- Coil voltage to match the auxiliary rail chosen in the auxiliary supply.

Searched for: `power relay 16A 277VAC`; `power relay SPST-NO 16A`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Amphenol Anytek AHQSH115LM1F00G](https://www.digikey.in/en/products/detail/amphenol-anytek/AHQSH115LM1F00G/16721951) Box | meets | 1 | 92.62 INR | 200 |  |
| 2 | [GCT RLP20-12H16MF2F](https://www.digikey.in/en/products/detail/gct/RLP20-12H16MF2F/29809034) Tray | meets | 1 | 127.24 INR | 1000 |  |
| 3 | [Amphenol Anytek AHQSH112DM2F00G](https://www.digikey.in/en/products/detail/amphenol-anytek/AHQSH112DM2F00G/16722014) Box | meets | 1 | 154.37 INR | 9139 |  |
| 4 | [Amphenol Anytek AHQSS105DM2FA0G](https://www.digikey.in/en/products/detail/amphenol-anytek/AHQSS105DM2FA0G/16721945) Box | meets | 1 | 170.28 INR | 848 |  |
| 5 | [CIT Relay and Switch J114AF1AS24VDC.53](https://www.digikey.in/en/products/detail/cit-relay-and-switch/J114AF1AS24VDC-53/14002125) Tube | meets | 1 | 195.54 INR | 3313 |  |

192 parts checked: 152 meet every catalogued requirement.

## R1, R2: X-capacitor discharge resistors, two in series

| Requirement | Limit | Basis |
|---|---|---|
| resistance_ohm | ≥ 109.3k, ≤ 120.8k | half of the 230 kΩ total (two in series, so one short circuit leaves a safe part) |
| power_W | ≥ 333.6m | twice the 0.1668 W each dissipates at 277 V |
| voltage_V | ≥ 244.8 | half the mains peak / 0.8 |

- Rule: Resistor power rating at least twice the dissipation; working voltage at least the applied peak divided by 0.8.

Searched for: `115k ohm resistor 0.5W`; `high voltage resistor 115k`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [KOA Speer Electronics, Inc. RK73H2ETTD1153F](https://www.digikey.in/en/products/detail/koa-speer-electronics-inc/RK73H2ETTD1153F/10322850) Cut Tape (CT) | unverified | 2 | 19.27 INR | 9790 | check: voltage_V |
| 2 | [Vishay Dale CRCW1210115KFKEA](https://www.digikey.in/en/products/detail/vishay-dale/CRCW1210115KFKEA/1177448) Cut Tape (CT) | unverified | 2 | 19.46 INR | 2220 | check: voltage_V |
| 3 | [Vishay Beyschlag/Draloric/BC Components HVR3700001153FR500](https://www.digikey.in/en/products/detail/vishay-beyschlag-draloric-bc-components/HVR3700001153FR500/719391) Cut Tape (CT) | unverified | 2 | 61.19 INR | 5805 | check: voltage_V |
| 4 | [TE Connectivity Passive Product RQ73C2B115KBTD](https://www.digikey.in/en/products/detail/te-connectivity-passive-product/RQ73C2B115KBTD/9480913) Cut Tape (CT) | unverified | 2 | 127.62 INR | 14727 | check: voltage_V |
| 5 | [Stackpole Electronics Inc RMCP1206FT115K](https://www.digikey.in/en/products/detail/stackpole-electronics-inc/RMCP1206FT115K/16195412) Tape & Reel (TR) | unverified | 2 | 2.15 INR | 0 | check: voltage_V; sold in 5000 minimum |

129 parts checked: 0 meet every catalogued requirement.

## Q1-Q4: Totem-pole PFC fast leg switches (2 phases)

| Requirement | Limit | Basis |
|---|---|---|
| vds_V | ≥ 525 | peak switch voltage 420 V (bus plus overshoot) / 80% |
| id_A | ≥ 12.46 | phase inductor 6 A rms shared by the two switches of a leg, peak 9.97 A |
| technology | one of GaN, SiC | continuous-conduction totem-pole: the body diode is hard-commutated, so silicon MOSFETs are not usable |

- Rule: Semiconductor continuous current rating (datasheet, 25 °C case) at least twice the RMS current and at least the peak current divided by 0.8: datasheet 25 °C ratings are optimistic at a hot heatsink.

Searched for: `GaN FET 600V`; `SiC MOSFET N-Channel 600V`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Littelfuse/IXYS IXSG40N65L2K](https://www.digikey.in/en/products/detail/littelfuse-ixys/IXSG40N65L2K/27514128) Cut Tape (CT) | meets | 4 | 2246.93 INR | 1963 |  |
| 2 | [Littelfuse/IXYS IXSA40N65L2-7TR](https://www.digikey.in/en/products/detail/littelfuse-ixys/IXSA40N65L2-7TR/27514127) Cut Tape (CT) | meets | 4 | 2275.74 INR | 830 |  |
| 3 | [Littelfuse/IXYS IXSH40N65L2KHV](https://www.digikey.in/en/products/detail/littelfuse-ixys/IXSH40N65L2KHV/27514123) Tube | meets | 4 | 2311.67 INR | 522 |  |
| 4 | [Wolfspeed, Inc. C3M0060065J](https://www.digikey.in/en/products/detail/wolfspeed-inc/C3M0060065J/12525328) Tube | meets | 4 | 2469.60 INR | 971 |  |
| 5 | [Wolfspeed, Inc. C3M0060065J-TR](https://www.digikey.in/en/products/detail/wolfspeed-inc/C3M0060065J-TR/19250288) Cut Tape (CT) | meets | 4 | 2469.60 INR | 650 |  |

125 parts checked: 45 meet every catalogued requirement.

## Q5, Q6: Totem-pole PFC line-frequency leg

| Requirement | Limit | Basis |
|---|---|---|
| vds_V | ≥ 525 | as the fast leg |
| id_A | ≥ 21.21 | input 12 A rms, each switch conducts half the line cycle; peak 16.97 A |
| rds_ohm | ≤ 20.32m | conduction loss of the leg (one switch always on, Iin² × Rds) at most 0.25% of the 2106 W, with Rds at 25 °C rising 1.8 times when hot |

- Rule: Semiconductor continuous current rating (datasheet, 25 °C case) at least twice the RMS current and at least the peak current divided by 0.8: datasheet 25 °C ratings are optimistic at a hot heatsink.

Searched for: `MOSFET N-Channel 600V`; `superjunction MOSFET 600V`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Infineon Technologies IPP60R016CM8XKSA1](https://www.digikey.in/en/products/detail/infineon-technologies/IPP60R016CM8XKSA1/23018570) Tube | meets | 2 | 1815.62 INR | 956 |  |
| 2 | [Infineon Technologies IPW60R016CM8XKSA1](https://www.digikey.in/en/products/detail/infineon-technologies/IPW60R016CM8XKSA1/23018590) Tube | meets | 2 | 3364.40 INR | 607 |  |
| 3 | [Infineon Technologies IPDQ60R007CM8XTMA1](https://www.digikey.in/en/products/detail/infineon-technologies/IPDQ60R007CM8XTMA1/23018550) Cut Tape (CT) | meets | 2 | 3585.20 INR | 1366 |  |
| 4 | [Infineon Technologies IPDQ60R010S7AXTMA1](https://www.digikey.in/en/products/detail/infineon-technologies/IPDQ60R010S7AXTMA1/14321770) Cut Tape (CT) | meets | 2 | 3700.28 INR | 10509 |  |
| 5 | [Microchip Technology APT100N60BC7](https://www.digikey.in/en/products/detail/microchip-technology/APT100N60BC7/29475724) Tube | meets | 2 | 5554.42 INR | 0 |  |

102 parts checked: 5 meet every catalogued requirement.

## L10-L11: PFC boost inductor (wound to the OpenMagnetics design)

| Requirement | Limit | Basis |
|---|---|---|
| inductance_H | ≥ 518µ | PFC stage result |
| current_A | ≥ 6 | RMS |
| peak_A | ≥ 9.97 | must not saturate |


Made in-house: not searched.

## C10…: Bulk capacitor bank

| Requirement | Limit | Basis |
|---|---|---|
| voltage_V | ≥ 442.2 | bus 400 V plus half the ripple, × 1.1 |
| total_cap_F | ≥ 5.16m | 4.3 mF needed for hold-up and ripple, raised by the −20% tolerance |
| total_ripple_A | ≥ 3.723 | second-harmonic current P / (√2 Vbus) = 3.723 A rms at 100 Hz; the inverter's switching current is taken by the film capacitor at the bridge |

- Rule: Aluminium electrolytic voltage rating at least 1.1 times the peak bus voltage (450 V parts on a 400 V bus are normal practice; 80% derating is not achievable for this technology).

Searched for: `1.5mF 450V aluminum electrolytic capacitor`; `2.2mF 450V aluminum electrolytic capacitor`; `3.3mF 450V aluminum electrolytic capacitor`; `4.7mF 450V aluminum electrolytic capacitor`; `450V aluminum electrolytic capacitor`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Chemi-Con EKMR451VSN471MR45S](https://www.digikey.in/en/products/detail/chemi-con/EKMR451VSN471MR45S/4001154) Bulk | meets | 11 | 6554.28 INR | 2927 |  |
| 2 | [Chemi-Con EKMQ451VSN471MA45S](https://www.digikey.in/en/products/detail/chemi-con/EKMQ451VSN471MA45S/758243) Bulk | meets | 11 | 6752.91 INR | 10186 |  |
| 3 | [Nichicon LGX2W471MELC45](https://www.digikey.in/en/products/detail/nichicon/LGX2W471MELC45/3929779) Bulk | meets | 11 | 7533.62 INR | 442 |  |
| 4 | [Nichicon LGU2W471MELC](https://www.digikey.in/en/products/detail/nichicon/LGU2W471MELC/1004530) Bulk | meets | 11 | 7630.16 INR | 2992 |  |
| 5 | [KEMET ALC70A102EH450](https://www.digikey.in/en/products/detail/kemet/ALC70A102EH450/9742526) Bulk | meets | 6 | 8305.85 INR | 2569 |  |

381 parts checked: 212 meet every catalogued requirement.

## Q20, Q21: Half-bridge inverter switches

| Requirement | Limit | Basis |
|---|---|---|
| vds_V | ≥ 577.5 | bus 420 V plus 10% overshoot = 462 V / 80% |
| id_A | ≥ 33.8 | switch 13.74 A rms, coil 27.04 A peak (worst operating corner) |
| rds_ohm | ≤ 20m | on-resistance the loss figure assumes (0.02 Ω at 25 °C); a higher value raises the inverter loss |

- Output charge at most 100 nC (zero-voltage switching check assumes it): read from the datasheet.
- IGBTs are common in induction heaters at this frequency; the loss model is for MOSFETs, so an IGBT needs its own loss figures.
- Rule: Semiconductor continuous current rating (datasheet, 25 °C case) at least twice the RMS current and at least the peak current divided by 0.8: datasheet 25 °C ratings are optimistic at a hot heatsink.

Searched for: `MOSFET N-Channel 600V`; `superjunction MOSFET 600V`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Infineon Technologies IPP60R016CM8XKSA1](https://www.digikey.in/en/products/detail/infineon-technologies/IPP60R016CM8XKSA1/23018570) Tube | meets | 2 | 1815.62 INR | 956 |  |
| 2 | [Infineon Technologies IPW60R016CM8XKSA1](https://www.digikey.in/en/products/detail/infineon-technologies/IPW60R016CM8XKSA1/23018590) Tube | meets | 2 | 3364.40 INR | 607 |  |
| 3 | [Infineon Technologies IPDQ60R007CM8XTMA1](https://www.digikey.in/en/products/detail/infineon-technologies/IPDQ60R007CM8XTMA1/23018550) Cut Tape (CT) | meets | 2 | 3585.20 INR | 1366 |  |
| 4 | [Infineon Technologies IPDQ60R010S7AXTMA1](https://www.digikey.in/en/products/detail/infineon-technologies/IPDQ60R010S7AXTMA1/14321770) Cut Tape (CT) | meets | 2 | 3700.28 INR | 10509 |  |
| 5 | [Microchip Technology APT100N60BC7](https://www.digikey.in/en/products/detail/microchip-technology/APT100N60BC7/29475724) Tube | meets | 2 | 5554.42 INR | 0 |  |

102 parts checked: 5 meet every catalogued requirement.

## C20…: Resonant capacitor (single series)

| Requirement | Limit | Basis |
|---|---|---|
| voltage_V | ≥ 725.4 | peak 580.3 V (DC half-bus plus resonant swing) / 0.8 |
| total_cap_F | ≥ 417.1n, ≤ 442.9n | 0.43 µF ±3% for the bank (sets the resonant frequency) |
| total_ripple_A | ≥ 19.43 | 19.43 A rms at 26.99 kHz |
| tolerance_pct | ≤ 5 | tolerance the frequency limits assume; vessel detection also relies on it |
| dielectric | one of Polypropylene | low loss at tens of amps and tens of kilohertz |

- Check the AC voltage rating at the operating frequency (film capacitors derate it with frequency) against 261.9 V rms.
- Capacitors sold for induction heating ("MKP resonant") are rated for this duty.
- Rule: Film capacitor DC rating at least the peak voltage divided by 0.8.

Searched for: `100nF 750V polypropylene film capacitor`; `150nF 750V polypropylene film capacitor`; `220nF 750V polypropylene film capacitor`; `330nF 750V polypropylene film capacitor`; `750V polypropylene film capacitor`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [KEMET C4ASYBW3220A3FJ](https://www.digikey.in/en/products/detail/kemet/C4ASYBW3220A3FJ/18196737) Box | unverified | 2 | 1847.99 INR | 43 | check: ripple current |
| 2 | [KEMET C4CAYUD3220AA3J](https://www.digikey.in/en/products/detail/kemet/C4CAYUD3220AA3J/6556360) Bulk | unverified | 2 | 1884.30 INR | 375 | check: ripple current |
| 3 | [KEMET C4BSYBX3220ZAFJ](https://www.digikey.in/en/products/detail/kemet/C4BSYBX3220ZAFJ/6558692) Bulk | unverified | 2 | 2173.95 INR | 81 | check: ripple current |
| 4 | [KEMET C4CAYUC2470AA1J](https://www.digikey.in/en/products/detail/kemet/C4CAYUC2470AA1J/6558702) Bulk | unverified | 9 | 4049.35 INR | 1018 | check: ripple current |
| 5 | [KEMET C4BSYBX3220ZBFJ](https://www.digikey.in/en/products/detail/kemet/C4BSYBX3220ZBFJ/18167185) Box | unverified | 2 | 1757.34 INR | 0 | check: ripple current; sold in 288 minimum |

100 parts checked: 0 meet every catalogued requirement.

## C30…: Film DC-link capacitor at the bridge (switching current)

| Requirement | Limit | Basis |
|---|---|---|
| voltage_V | ≥ 525 | bus / 0.8 |
| total_cap_F | ≥ 10.59µ | keeps the switching ripple below 5% of the bus (20 V peak-peak) at the operating frequency |
| total_ripple_A | ≥ 12.7 | AC part of the high-side switch current, √(Isw² − Idc²) |

- Placed tight across the half-bridge to keep the switching loop small.
- Rule: Film capacitor DC rating at least the peak voltage divided by 0.8.

Searched for: `3.3uF 600V polypropylene film capacitor`; `4.7uF 600V polypropylene film capacitor`; `6.8uF 600V polypropylene film capacitor`; `10uF 600V polypropylene film capacitor`; `600V polypropylene film capacitor`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Panasonic Industry ECW-FJ60685J](https://www.digikey.in/en/products/detail/panasonic-industry/ECW-FJ60685J/29305874) Bulk | unverified | 2 | 345.61 INR | 184 | check: ripple current |
| 2 | [Panasonic Industry ECW-FJ60475J](https://www.digikey.in/en/products/detail/panasonic-industry/ECW-FJ60475J/29305751) Bulk | unverified | 3 | 465.64 INR | 189 | check: ripple current |
| 3 | [Panasonic Industry ECW-FG60685J](https://www.digikey.in/en/products/detail/panasonic-industry/ECW-FG60685J/13982786) Bulk | unverified | 2 | 496.99 INR | 188 | check: ripple current |
| 4 | [Panasonic Industry ECW-FJ60335J](https://www.digikey.in/en/products/detail/panasonic-industry/ECW-FJ60335J/29305833) Bulk | unverified | 4 | 504.47 INR | 396 | check: ripple current |
| 5 | [Panasonic Industry ECW-FG60685JA](https://www.digikey.in/en/products/detail/panasonic-industry/ECW-FG60685JA/13982782) Bulk | unverified | 2 | 517.76 INR | 203 | check: ripple current |

214 parts checked: 0 meet every catalogued requirement.

## U20: Isolated half-bridge gate driver

| Requirement | Limit | Basis |
|---|---|---|
| channels | ≥ 2 | high and low side |
| cmti_kV_us | ≥ 28 | twice the switching edge 420 V in 30 ns |

- Isolation class (functional or reinforced) depends on whether the control side is touchable: decide in the safety design before choosing.

Searched for: `isolated half-bridge gate driver`; `isolated gate driver 2 channel`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Infineon Technologies 2ED3140MC12LXUMA1](https://www.digikey.in/en/products/detail/infineon-technologies/2ED3140MC12LXUMA1/24327786) Cut Tape (CT) | meets | 1 | 232.96 INR | 2753 |  |
| 2 | [Infineon Technologies 2ED3144MC12LXUMA1](https://www.digikey.in/en/products/detail/infineon-technologies/2ED3144MC12LXUMA1/24330953) Cut Tape (CT) | meets | 1 | 232.96 INR | 1725 |  |
| 3 | [Infineon Technologies 2ED3141MC12LXUMA1](https://www.digikey.in/en/products/detail/infineon-technologies/2ED3141MC12LXUMA1/24326571) Cut Tape (CT) | meets | 1 | 232.96 INR | 1359 |  |
| 4 | [onsemi NCD57252DWR2G](https://www.digikey.in/en/products/detail/onsemi/NCD57252DWR2G/14545494) Cut Tape (CT) | meets | 1 | 315.30 INR | 1979 |  |
| 5 | [onsemi NCV57252DWR2G](https://www.digikey.in/en/products/detail/onsemi/NCV57252DWR2G/14545461) Cut Tape (CT) | meets | 1 | 315.30 INR | 1947 |  |

103 parts checked: 7 meet every catalogued requirement.

## L20: Work coil (wound to the field-model design)

| Requirement | Limit | Basis |
|---|---|---|
| inductance_H | ≥ 125µ | coil with the reference pan in place |

- No field-model result loaded: the coil values are placeholders.

Made in-house: not searched.

## Q40: Auxiliary flyback switch

| Requirement | Limit | Basis |
|---|---|---|
| vds_V | ≥ 843.8 | peak drain voltage 675 V incl. clamp / 80% |
| id_A | ≥ 468.9m | peak primary current / 0.8 |

- Rule: Semiconductor voltage rating at least the peak applied voltage divided by the stage derating (80% unless the stage says otherwise).

Searched for: `MOSFET N-Channel 900V`; `superjunction MOSFET 900V`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Good-Ark Semiconductor GSJH4N90](https://www.digikey.in/en/products/detail/good-ark-semiconductor/GSJH4N90/26524051) Tube | meets | 1 | 153.44 INR | 998 |  |
| 2 | [Diotec Semiconductor DIJ2A7N90](https://www.digikey.in/en/products/detail/diotec-semiconductor/DIJ2A7N90/29178554) Tube | meets | 1 | 167.47 INR | 1000 |  |
| 3 | [Toshiba Semiconductor and Storage TK2P90E,RQ](https://www.digikey.in/en/products/detail/toshiba-semiconductor-and-storage/TK2P90E-RQ/16678333) Cut Tape (CT) | meets | 1 | 184.31 INR | 3773 |  |
| 4 | [onsemi FQD2N90TM](https://www.digikey.in/en/products/detail/onsemi/FQD2N90TM/1055549) Cut Tape (CT) | meets | 1 | 219.87 INR | 5263 |  |
| 5 | [STMicroelectronics STD4N90K5](https://www.digikey.in/en/products/detail/stmicroelectronics/STD4N90K5/6616042) Cut Tape (CT) | meets | 1 | 241.38 INR | 3823 |  |

100 parts checked: 73 meet every catalogued requirement.

## D40: Auxiliary output rectifier

| Requirement | Limit | Basis |
|---|---|---|
| vrrm_V | ≥ 93 | reverse voltage 74.4 V / 80% |
| if_A | ≥ 881.8m | twice the average current; peak 2.993 A |

- Rule: Semiconductor voltage rating at least the peak applied voltage divided by the stage derating (80% unless the stage says otherwise).

Searched for: `Schottky diode 100V`; `ultrafast rectifier diode 100V`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [SMC Diode Solutions DSS110U](https://www.digikey.in/en/products/detail/smc-diode-solutions/DSS110U/8341863) Cut Tape (CT) | meets | 1 | 21.52 INR | 302256 |  |
| 2 | [MCC (Micro Commercial Components) SMD110PL-TP](https://www.digikey.in/en/products/detail/mcc-micro-commercial-components/SMD110PL-TP/2698532) Cut Tape (CT) | meets | 1 | 24.33 INR | 2892057 |  |
| 3 | [SMC Diode Solutions SS210A](https://www.digikey.in/en/products/detail/smc-diode-solutions/SS210A/7914876) Cut Tape (CT) | meets | 1 | 30.87 INR | 269180 |  |
| 4 | [Vishay General Semiconductor - Diodes Division V1PM10-M3/H](https://www.digikey.in/en/products/detail/vishay-general-semiconductor-diodes-division/V1PM10-M3-H/7594708) Cut Tape (CT) | meets | 1 | 34.62 INR | 87420 |  |
| 5 | [Nexperia USA Inc. PMEG100T10ELXDX](https://www.digikey.in/en/products/detail/nexperia-usa-inc/PMEG100T10ELXDX/16537649) Cut Tape (CT) | meets | 1 | 36.49 INR | 217990 |  |

100 parts checked: 87 meet every catalogued requirement.

## C40: Auxiliary output capacitor

| Requirement | Limit | Basis |
|---|---|---|
| voltage_V | ≥ 22.5 | 18 V / 0.8 |
| total_cap_F | ≥ 468.5µ | ripple requirement |
| esr_ohm | ≤ 30m | ESR the ripple figure assumes (bank) |
| total_ripple_A | ≥ 938m | secondary RMS current |

- ESR limit is for the bank: parts in parallel divide it.

Searched for: `100uF 25V aluminum electrolytic capacitor`; `150uF 25V aluminum electrolytic capacitor`; `220uF 25V aluminum electrolytic capacitor`; `330uF 25V aluminum electrolytic capacitor`; `25V aluminum electrolytic capacitor`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [KEMET ESY337M025AG8AA](https://www.digikey.in/en/products/detail/kemet/ESY337M025AG8AA/2712527) Bulk | meets | 2 | 53.14 INR | 9397 |  |
| 2 | [KEMET ESY227M025AG3AA](https://www.digikey.in/en/products/detail/kemet/ESY227M025AG3AA/18172321) Bulk | meets | 3 | 71.29 INR | 13665 |  |
| 3 | [KEMET ESY157M025AG3AA](https://www.digikey.in/en/products/detail/kemet/ESY157M025AG3AA/18168391) Bulk | meets | 4 | 119.38 INR | 12000 |  |
| 4 | [Panasonic Industry EEE-FP1E221AP](https://www.digikey.in/en/products/detail/panasonic-industry/EEE-FP1E221AP/1701002) Cut Tape (CT) | meets | 3 | 219.77 INR | 417 |  |
| 5 | [Panasonic Industry EEE-FP1E151AL](https://www.digikey.in/en/products/detail/panasonic-industry/EEE-FP1E151AL/12459602) Cut Tape (CT) | meets | 4 | 304.63 INR | 884 |  |

476 parts checked: 9 meet every catalogued requirement.

## T40: Flyback transformer (wound to the OpenMagnetics design)

| Requirement | Limit | Basis |
|---|---|---|
| inductance_H | ≥ 2.479m | primary magnetising inductance |


Made in-house: not searched.
