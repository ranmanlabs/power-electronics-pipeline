# Parts proposal: power-stage

Generated 2026-12-18 from `power-stage.parts.json` (requirements dated 2026-12-18), for 5 boards.

Every part here is a **proposal**. An engineer checks it against its datasheet (and anything listed under 'to check') and signs it off in the BOM.

| Ref | Part | Proposed | Status | Cost per board | Stock |
|---|---|---|---|---|---|
| J1 | Mains terminal block, 3 way, 5.08 mm, Phoenix 1548129 | 1 × Phoenix Contact 1548129 | meets | 189.93 INR | 210 |
| F1 | Mains fuse 16 A time-delay, 6.3 × 32 mm | 1 × SCHURTER Inc. 8020.5023.G | meets | 137.72 INR | 2993 |
| RV1 | Mains varistor, 14 mm disc, 7.5 mm pitch | 1 × TDK B72214U2321K502 | unverified | 56.14 INR | 2912 |
| CX1, CX2 | X2 capacitor 1.5 µF, 27.5 mm pitch | 2 × Cornell Dubilier Knowles 155MKP275K | meets | 245.50 INR | 5362 |
| CY1, CY2, CY3, CY4 | Y capacitor 3.3 nF, disc, 7.5 mm pitch | 4 × Murata Electronics DE2E3SA332MN3AX02F | meets | 230.16 INR | 1881 |
| RT1 | Inrush NTC 12 Ω, ≥ 108 J, 21 mm disc, 10 mm pitch | 1 × Semitec USA Corp 12D2-15LCS | unverified | 85.14 INR | 72 |
| K1 | NTC bypass relay, Omron G2RL-1-E, 12 V coil | 1 × Aratas (Formerly Omron Components) G2RL-1-E-HA DC12 | meets | 485.57 INR | 95 |
| R1, R2 | X-capacitor discharge resistor 120kΩ, 2512 | 2 × Stackpole Electronics Inc RMCF2512JT120K | unverified | 22.83 INR | 6785 |
| Q1, Q2, Q3, Q4 | PFC fast-leg switch, SiC MOSFET, TO-247-3 | 4 × fastSiC FF07075E-3A | meets | 1703.91 INR | 300 |
| Q5, Q6 | PFC line-frequency leg switch, Si superjunction, TO-247-3 | 2 × Infineon Technologies IPW60R016CM8XKSA1 | meets | 3364.40 INR | 607 |
| Q20, Q21 | Inverter switch, Si superjunction, TO-247-3 | 2 × Infineon Technologies IPW60R016CM8XKSA1 | meets | 3364.40 INR | 607 |
| C10, C11, C12, C13 | Bulk capacitor 470 µF 450 V, snap-in Ø30, 10 mm | 4 × Chemi-Con ESMR451VSN471MR40S | meets | 2224.85 INR | 100 |
| C14, C15 | Film capacitor 470 nF 630 V PP, 22.5 mm pitch | 2 × TDK B32923C3474M000 | meets | 114.89 INR | 10056 |
| C30, C31 | DC-link film capacitor 6.8 µF, 27.5 mm pitch | 2 × TDK B32926C3685M000 | unverified | 717.23 INR | 1008 |
| C20, C21 | Resonant capacitor 0.22 µF ≥ 725 V PP, 37.5 mm pitch | 2 × KEMET R75RW32205030J | unverified | 455.07 INR | 103 |
| U1, U2, U3, U4 | Isolated dual gate driver UCC21520DW, SOIC-16W | 4 × Texas Instruments UCC21520ADWR | meets | 1353.25 INR | 3302 |
| U5, U6 | Current sensor ACS724LLCTR-30AB, SOIC-8 | 2 × Allegro MicroSystems ACS724LLCTR-30AB-T | meets | 684.67 INR | 3882 |
| U7 | Current sensor ACS732KLATR-40AB, SOIC-16W | 1 × Allegro MicroSystems ACS732KLATR-40AB-T | unverified | 354.22 INR | 1668 |
| D10, D11, D12, D13 | Bootstrap diode, ultrafast 1000 V, SMA | 4 × SMC Diode Solutions US1M | meets | 42.29 INR | 5118 |
| D30 | Signal diode 1N4148W, SOD-123 | 1 × Diotec Semiconductor 1N4148WGW | meets | 9.36 INR | 383 |
| Q30 | N-MOSFET 2N7002, SOT-23 | 1 × Diotec Semiconductor 2N7002 | meets | 14.97 INR | 182064 |
| J3 | Bus output terminal block to the aux board, Würth 691404910002B | 1 × Würth Elektronik 691404910002B | meets | 519.26 INR | 328 |
| J4 | 18 V input terminal block, 2 way, 5.08 mm (Phoenix MKDS 1,5/2-5,08) | 1 × Phoenix Contact 1715721 | meets | 108.53 INR | 20729 |
| J5 | Box header 2 × 13, 2.54 mm, vertical | 1 × On Shore Technology Inc. 302-S261 | meets | 34.62 INR | 5370 |
| J6 | JST XH 2 way header, vertical | 1 × JST Sales America Inc. B2B-XH-A | meets | 9.36 INR | 156225 |
| R3 | Resistor 180Ω, 2512 | 1 × Stackpole Electronics Inc RMCF2512JT180R | meets | 20.58 INR | 17165 |
| R4 | Resistor 100Ω, 0805 | 1 × TE Connectivity Passive Product CRG0805F100R | meets | 9.36 INR | 868623 |
| R5, R12, R14, R18, R20, R24, R26, R30, R32, R34, R35 | Resistor 10kΩ, 0805 | 11 × Walsin Technology Corporation WR08X103 JTL | meets | 12.35 INR | 59753 |
| C50, C52, C73, C74, C75 | Ceramic capacitor 1nF, 50 V X7R, 0805 | 5 × Walsin Technology Corporation 0805B102K500CT | meets | 14.50 INR | 29207 |
| C51, C53, C72 | Ceramic capacitor 100nF, 50 V X7R, 0805 | 3 × Walsin Technology Corporation MT21B104K500CT | meets | 11.79 INR | 26382 |
| R10, R16, R36, R37 | Resistor 10kΩ, 0805 | 4 × Stackpole Electronics Inc RNCP0805FTD10K0 | meets | 6.36 INR | 111948 |
| R11, R13, R17, R19 | Resistor 4.7Ω, 1206 | 4 × Stackpole Electronics Inc RNCP1206FTD4R70 | meets | 7.86 INR | 64512 |
| R15, R21, R27, R33 | Resistor 2.2Ω, 1206 | 4 × Stackpole Electronics Inc RMCF1206JT2R20 | meets | 11.23 INR | 82305 |
| C60, C61, C63, C64, C67, C69, C70 | Ceramic capacitor 2.2µF, 35 V X7R, 1206 | 7 × Taiyo Yuden GMK316B7225KLHT | meets | 132.95 INR | 2389 |
| C62, C65, C68, C71 | Ceramic capacitor 1µF, 16 V X7R, 0805 | 4 × Samsung Electro-Mechanics CL21B105KOFNFNE | meets | 22.08 INR | 1217 |
| R22 | Resistor 100kΩ, 0805 | 1 × Panasonic Industry ERA-6AEB104V | meets | 9.36 INR | 448469 |
| R23, R25, R29, R31 | Resistor 10Ω, 1206 | 4 × Stackpole Electronics Inc RMCF1206JG10R0 | meets | 10.10 INR | 34747 |
| C66 | Ceramic capacitor 10µF, 35 V X7R, 1206 | 1 × Samsung Electro-Mechanics CL31B106KLHNNNE | meets | 75.78 INR | 516410 |
| R28 | Resistor 20kΩ, 0805 | 1 × KOA Speer Electronics, Inc. RK73H2ATTD2002F | meets | 9.36 INR | 264346 |
| R38, R39, R40, R41, R43, R44, R45, R46, R48, R49, R50, R51 | Resistor 1MΩ, 1206 | 12 × Walsin Technology Corporation WR12X1004FTL | meets | 19.98 INR | 33251 |
| R42, R47, R52 | Resistor 16kΩ, 0805 | 3 × YAGEO RT0805FRE0716KL | meets | 6.46 INR | 22834 |
| R53, R54 | Resistor 75kΩ, 2512 | 2 × Stackpole Electronics Inc RMCF2512FT75K0 | meets | 26.38 INR | 5344 |
| F1 | Fuse clip 6.3 mm (Littelfuse 102071 footprint) | 2 × Littelfuse Inc. 01020071Z | meets | 48.46 INR | 66212 |

## J1: Mains terminal block, 3 way, 5.08 mm, Phoenix 1548129

| Requirement | Limit | Basis |
|---|---|---|
| positions | ≥ 2.997, ≤ 3.003 |  |
| voltage_V | ≥ 277 |  |
| current_A | ≥ 16 |  |
| pitch_mm | ≥ 5.029, ≤ 5.131 |  |

- Check on the datasheet: pin positions and hole size against the KiCad MKDS 3/3-5,08 footprint
- Check on the datasheet: UL voltage rating at least 277 V (the catalogue gives 400 V, the IEC figure)
- Check on the datasheet: wire range 16-26 AWG: 16 AWG (1.3 mm²) for the 12 A mains leads is the limit; a 2.5 mm² block would give margin
- Must fit the board's footprint `TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-3-3-5.08_1x03_P5.08mm_Horizontal`.

Searched for: `1548129`; `TERM BLK 3POS SIDE ENTRY 5.08MM PCB`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Phoenix Contact 1548129](https://www.digikey.in/en/products/detail/phoenix-contact/1548129/22675425) Bulk | meets | 1 | 189.93 INR | 210 |  |
| 2 | [Phoenix Contact 1424673](https://www.digikey.in/en/products/detail/phoenix-contact/1424673/7808435) Bulk | fails | 1 | 2812.40 INR | 19 | positions 5 above the 3.003 allowed; voltage_V 48 below the 277 needed; current_A 4 below the 16 needed; part number 1424673 is not ^1548129$ |

2 parts checked: 1 meet every catalogued requirement.

## F1: Mains fuse 16 A time-delay, 6.3 × 32 mm

| Requirement | Limit | Basis |
|---|---|---|
| current_A | ≥ 16 | input RMS current 12 A at 180 V / 0.75 |
| voltage_Vac | ≥ 277 | highest mains 277 V rms |
| i2t_A2s | ≥ 31.09 | inrush pulse 9.016 A²s (32.64 A peak, decaying with the 12 Ω cold limiter and the 1.41 mF bulk capacitor: I²·R·C/2) / 0.29 |
| speed | one of slow | time-delay (slow-blow): the inrush and the X-capacitor charge at every switch-on, and line surges, must not age the element |
| package |  |  |

- The pulse estimate ignores the line and filter impedance, so it is on the high side.
- Needs a holder or clips unless an axial PCB-mount version is chosen; the power board's footprint decides.
- Check on the datasheet: breaking capacity against the installation's prospective short-circuit current
- Must fit the board's footprint `Fuse:Fuseholder_Clip-6.3x32mm_Littelfuse_102071_Inline_P34.70x7.60mm_D2.00mm_Horizontal`.

Searched for: `fuse 16A 400VAC`; `fuse 16A 500VAC`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [SCHURTER Inc. 8020.5023.G](https://www.digikey.in/en/products/detail/schurter-inc/8020-5023-G/6569079) Bulk | meets | 1 | 137.72 INR | 2993 |  |
| 2 | [SCHURTER Inc. 8020.5023](https://www.digikey.in/en/products/detail/schurter-inc/8020-5023/6568975) Bulk | meets | 1 | 140.15 INR | 1675 |  |
| 3 | [Bel Fuse Inc. 0ADGC9160-BE](https://www.digikey.in/en/products/detail/bel-fuse-inc/0ADGC9160-BE/14548990) Bulk | unverified | 1 | 456.20 INR | 0 | check: speed |
| 4 | [Altech Corporation 002610009](https://www.digikey.in/en/products/detail/altech-corporation/002610009/8629557) Bulk | unverified | 1 | 316.23 INR | 0 | check: i2t_A2s, speed, package |
| 5 | [Altech Corporation 002611009](https://www.digikey.in/en/products/detail/altech-corporation/002611009/8629567) Bulk | unverified | 1 | 321.47 INR | 0 | check: i2t_A2s, speed, package |

90 parts checked: 2 meet every catalogued requirement.

## RV1: Mains varistor, 14 mm disc, 7.5 mm pitch

| Requirement | Limit | Basis |
|---|---|---|
| vac_V | ≥ 277, ≤ 320 | continuous rating above the highest mains 277 V, up to the 320 V the study assumes |
| surge_A | ≥ 1k | surge current entered (1000 A, 8/20 µs) |
| pitch_mm | ≥ 7.2, ≤ 7.8 |  |
| package |  |  |

- Clamping voltage at the expected surge current must stay below what downstream parts withstand (650 V): read it from the V-I curve, not the headline figure.
- Check on the datasheet: clamping voltage at the design surge: the study's check emi.clamp fails (OPEN, Aman)
- Check on the datasheet: disc thickness fits the 6.4 mm footprint
- Must fit the board's footprint `Varistor:RV_Disc_D15.5mm_W6.4mm_P7.5mm`.

Searched for: `varistor 320VAC 14mm`; `varistor 300VAC 14mm`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [TDK B72214U2321K502](https://www.digikey.in/en/products/detail/tdk/B72214U2321K502/10263852) Bulk | unverified | 1 | 56.14 INR | 2912 | check: surge_A, pitch_mm |
| 2 | [TDK B72214S2301K506](https://www.digikey.in/en/products/detail/tdk/B72214S2301K506/10263847) Bulk | unverified | 1 | 58.94 INR | 1000 | check: surge_A, pitch_mm |
| 3 | [TDK B72214Q0321K502](https://www.digikey.in/en/products/detail/tdk/B72214Q0321K502/10263032) Bulk | unverified | 1 | 133.79 INR | 2575 | check: surge_A, pitch_mm |
| 4 | [Thinking Electronic TVR14471KSARU](https://www.digikey.in/en/products/detail/thinking-electronics/TVR14471KSARU/24612566) Cut Tape (CT) | unverified | 1 | 56.14 INR | 0 | check: vac_V, surge_A, pitch_mm, package |
| 5 | [TDK B72214T2321K106](https://www.digikey.in/en/products/detail/tdk/B72214T2321K106/10263842) Bulk | unverified | 1 | 68.57 INR | 0 | check: surge_A, pitch_mm; sold in 1960 minimum |

8 parts checked: 0 meet every catalogued requirement.

## CX1, CX2: X2 capacitor 1.5 µF, 27.5 mm pitch

| Requirement | Limit | Basis |
|---|---|---|
| cap_F | ≥ 1.485µ, ≤ 1.515µ | 1.3 µF per filter stage (-10% / +25% to allow the next standard value) |
| voltage_Vac | ≥ 277 | highest mains |
| safety_class | one of X2, X1 | line-to-line across mains |
| pitch_mm | ≥ 27.23, ≤ 27.77 |  |
| length_mm | ≤ 32 |  |
| width_mm | ≤ 13.5 |  |

- Must fit the board's footprint `Capacitor_THT:C_Rect_L31.5mm_W13.0mm_P27.50mm_MKS4`.

Searched for: `CAP FILM 1.5UF 10% 310VAC RADIAL`; `155MKP275K`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Cornell Dubilier Knowles 155MKP275K](https://www.digikey.in/en/products/detail/cornell-dubilier-knowles/155MKP275K/5411113) Bulk | meets | 2 | 245.50 INR | 5362 |  |
| 2 | [KEMET C4AF9BU4150A1XK](https://www.digikey.in/en/products/detail/kemet/C4AF9BU4150A1XK/8611232) Bulk | unverified | 2 | 292.83 INR | 0 | check: safety_class; sold in 2106 minimum |
| 3 | [Cornell Dubilier Knowles 155MKP275KG](https://www.digikey.in/en/products/detail/cornell-dubilier-knowles/155MKP275KG/5411114) Bulk | fails | 2 | 266.64 INR | 38 | pitch_mm 22.5 below the 27.23 needed |
| 4 | [Würth Elektronik 890334026030CS](https://www.digikey.in/en/products/detail/würth-elektronik/890334026030CS/5038888) Bulk | fails | 2 | 456.58 INR | 13773 | pitch_mm 22.5 below the 27.23 needed |
| 5 | [KEMET F861DP155K310ZLH0J](https://www.digikey.in/en/products/detail/kemet/F861DP155K310ZLH0J/8346546) Bulk | fails | 2 | 263.46 INR | 0 | pitch_mm 22.5 below the 27.23 needed |

6 parts checked: 1 meet every catalogued requirement.

## CY1, CY2, CY3, CY4: Y capacitor 3.3 nF, disc, 7.5 mm pitch

| Requirement | Limit | Basis |
|---|---|---|
| cap_F | ≥ 3.267n, ≤ 3.333n | at most the 5.3 nF that keeps earth leakage under 5 mA |
| voltage_Vac | ≥ 277 | highest mains |
| safety_class | one of Y2, Y1 | line to protective earth |
| pitch_mm | ≥ 7.2, ≤ 7.8 |  |
| package |  |  |

- Must fit the board's footprint `Capacitor_THT:C_Disc_D11.0mm_W5.0mm_P7.50mm`.

Searched for: `CAP CER 3300PF 300VAC Y2 RADIAL`; `3.3nF Y1 ceramic disc capacitor 7.5mm`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Murata Electronics DE2E3SA332MN3AX02F](https://www.digikey.in/en/products/detail/murata-electronics/DE2E3SA332MN3AX02F/7319224) Cut Tape (CT) | meets | 4 | 230.16 INR | 1881 |  |
| 2 | [Murata Electronics DE6E3KJ332MN3A](https://www.digikey.in/en/products/detail/murata-electronics/DE6E3KJ332MN3A/6555395) Cut Tape (CT) | meets | 4 | 236.52 INR | 61 |  |
| 3 | [TDK CS95ZU2GA332MANKA](https://www.digikey.in/en/products/detail/tdk/CS95ZU2GA332MANKA/4382761) Bulk | meets | 4 | 321.47 INR | 333 |  |
| 4 | [Murata Electronics DE6E3KJ332MB3B](https://www.digikey.in/en/products/detail/murata-electronics/DE6E3KJ332MB3B/4421335) Bulk | meets | 4 | 328.96 INR | 30893 |  |
| 5 | [TDK CS95ZU2GA332MYVKA](https://www.digikey.in/en/products/detail/tdk/CS95ZU2GA332MYVKA/6025427) Tape & Box (TB) | meets | 4 | 55.82 INR | 0 | sold in 1000 minimum |

26 parts checked: 18 meet every catalogued requirement.

## RT1: Inrush NTC 12 Ω, ≥ 108 J, 21 mm disc, 10 mm pitch

| Requirement | Limit | Basis |
|---|---|---|
| r25_ohm | ≥ 9.6, ≤ 14.4 | 12 Ω ±20% |
| energy_J | ≥ 108.2 | energy absorbed charging the bulk capacitor, 108.2 J |
| pitch_mm | ≥ 9.6, ≤ 10.4 |  |
| package |  |  |

- Bypassed by a relay after start-up, so its steady current rating matters only if the relay fails to close.
- Check on the datasheet: steady current rating at least the 12 A line current is not needed (the relay bypasses it), but it must survive a start with the relay failed open
- Must fit the board's footprint `Varistor:RV_Disc_D21.5mm_W7.5mm_P10mm`.

Searched for: `inrush current limiter 12 ohm`; `NTC thermistor inrush 12R 21mm`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Semitec USA Corp 12D2-15LCS](https://www.digikey.in/en/products/detail/semitec-usa-corp/12D2-15LCS/16578919) Bulk | unverified | 1 | 85.14 INR | 72 | check: energy_J, package |
| 2 | [Eaton - Electronics Division ICL250D11MIB](https://www.digikey.in/en/products/detail/eaton-electronics-division/ICL250D11MIB/16904016) Bulk | fails | 1 | 20.58 INR | 1375 | r25_ohm 2.5 below the 9.6 needed; pitch_mm 5 below the 9.6 needed |
| 3 | [Eaton - Electronics Division ICL800D11MIB](https://www.digikey.in/en/products/detail/eaton-electronics-division/ICL800D11MIB/16904084) Bulk | fails | 1 | 20.58 INR | 799 | r25_ohm 8 below the 9.6 needed; pitch_mm 5 below the 9.6 needed |
| 4 | [Eaton - Electronics Division ICL251D11MIB](https://www.digikey.in/en/products/detail/eaton-electronics-division/ICL251D11MIB/16904053) Bulk | fails | 1 | 21.89 INR | 411 | r25_ohm 25 above the 14.4 allowed; pitch_mm 5 below the 9.6 needed |
| 5 | [Eaton - Electronics Division ICL121D11MIB](https://www.digikey.in/en/products/detail/eaton-electronics-division/ICL121D11MIB/16904064) Bulk | fails | 1 | 21.89 INR | 305 | pitch_mm 5 below the 9.6 needed |

100 parts checked: 0 meet every catalogued requirement.

## K1: NTC bypass relay, Omron G2RL-1-E, 12 V coil

| Requirement | Limit | Basis |
|---|---|---|
| contact_A | ≥ 15 | input RMS current / 0.8 |
| contact_Vac | ≥ 277 | highest mains |

- Coil voltage to match the auxiliary rail chosen in the auxiliary supply.
- Check on the datasheet: coil resistance 360 Ω at 12 V (R3 is sized from it)
- Must fit the board's footprint `Relay_THT:Relay_SPDT_Omron_G2RL-1-E`.

Searched for: `G2RL-1-E DC12`; `G2RL-1-E 12VDC`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Aratas (Formerly Omron Components) G2RL-1-E-HA DC12](https://www.digikey.in/en/products/detail/aratas-formerly-omron-components/G2RL-1-E-HA-DC12/11313005) Tube | meets | 1 | 485.57 INR | 95 |  |
| 2 | [Aratas (Formerly Omron Components) G2RL-1-E DC12](https://www.digikey.in/en/products/detail/aratas-formerly-omron-components/G2RL-1-E-DC12/368834) Tube | meets | 1 | 533.29 INR | 4299 |  |
| 3 | [Aratas (Formerly Omron Components) G2RL-1-E-CF-DC12](https://www.digikey.in/en/products/detail/wee/G2RL-1-E-CF-DC12/24893368) Bulk | meets | 1 | 281.61 INR | 343 | sold in 55 minimum |
| 4 | [Aratas (Formerly Omron Components) G2RL-1-E-CF DC12](https://www.digikey.in/en/products/detail/aratas-formerly-omron-components/G2RL-1-E-CF-DC12/368831) Tube | meets | 1 | 426.63 INR | 0 |  |

4 parts checked: 4 meet every catalogued requirement.

## R1, R2: X-capacitor discharge resistor 120kΩ, 2512

| Requirement | Limit | Basis |
|---|---|---|
| resistance_ohm | ≥ 119.9k, ≤ 120.1k | half of the 230 kΩ total (two in series, so one short circuit leaves a safe part) |
| power_W | ≥ 333.6m | twice the 0.1668 W each dissipates at 277 V |
| voltage_V | ≥ 244.8 | half the mains peak / 0.8 |
| package |  |  |
| tolerance_pct | ≤ 5 |  |

- Check on the datasheet: working voltage ≥ 245 V (not in the catalogue: datasheet)
- Check on the datasheet: discharge standard: IEC 60335-1 asks 34 V within 1 s (OPEN, Aman)
- Must fit the board's footprint `Resistor_SMD:R_2512_6332Metric`.

Searched for: `RES 120K OHM 1% 1W 2512`; `RES 120K OHM 2512`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Stackpole Electronics Inc RMCF2512JT120K](https://www.digikey.in/en/products/detail/stackpole-electronics-inc/RMCF2512JT120K/1756982) Cut Tape (CT) | unverified | 2 | 22.83 INR | 6785 | check: voltage_V |
| 2 | [Vishay Dale CRCW2512120KJNEG](https://www.digikey.in/en/products/detail/vishay-dale/CRCW2512120KJNEG/1173491) Cut Tape (CT) | unverified | 2 | 26.76 INR | 3595 | check: voltage_V |
| 3 | [KOA Speer Electronics, Inc. RK73B3ATTE124J](https://www.digikey.in/en/products/detail/koa-speer-electronics-inc/RK73B3ATTE124J/10425233) Cut Tape (CT) | unverified | 2 | 28.07 INR | 2525 | check: voltage_V |
| 4 | [YAGEO RC2512JK-07120KL](https://www.digikey.in/en/products/detail/yageo/RC2512JK-07120KL/5922482) Cut Tape (CT) | unverified | 2 | 28.63 INR | 5240 | check: voltage_V |
| 5 | [YAGEO RC2512FK-07120KL](https://www.digikey.in/en/products/detail/yageo/RC2512FK-07120KL/5921831) Cut Tape (CT) | unverified | 2 | 36.11 INR | 8000 | check: voltage_V |

104 parts checked: 0 meet every catalogued requirement.

## Q1, Q2, Q3, Q4: PFC fast-leg switch, SiC MOSFET, TO-247-3

| Requirement | Limit | Basis |
|---|---|---|
| vds_V | ≥ 525 | peak switch voltage 420 V (bus plus overshoot) / 80% |
| id_A | ≥ 12.46 | phase inductor 6 A rms shared by the two switches of a leg, peak 9.97 A |
| technology | one of GaN, SiC | continuous-conduction totem-pole: the body diode is hard-commutated, so silicon MOSFETs are not usable |
| package |  |  |

- Check on the datasheet: gate drive: 18 V on / 0 V off from the UCC21520 is within the part's recommended range
- Check on the datasheet: body-diode reverse recovery charge (hard-commutated)
- Must fit the board's footprint `Package_TO_SOT_THT:TO-247-3_Vertical`.

Searched for: `SiC MOSFET N-CH 650V TO247-3`; `SiC MOSFET 650V TO-247-3`; `SiC MOSFET 750V TO-247-3`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [fastSiC FF07075E-3A](https://www.digikey.in/en/products/detail/fastsic/FF07075E-3A/25676608) Tube | meets | 4 | 1703.91 INR | 300 |  |
| 2 | [APSEMI AC3M0120065D](https://www.digikey.in/en/products/detail/apsemi/AC3M0120065D/25819595) Tube | meets | 4 | 1736.84 INR | 2000 |  |
| 3 | [SMC Diode Solutions S1M0060065D](https://www.digikey.in/en/products/detail/smc-diode-solutions/S1M0060065D/27641657) Tube | meets | 4 | 2052.09 INR | 280 |  |
| 4 | [APSEMI AC3M0060065D](https://www.digikey.in/en/products/detail/apsemi/AC3M0060065D/25819616) Tube | meets | 4 | 2084.13 INR | 1000 |  |
| 5 | [onsemi NTHL032N065M3S](https://www.digikey.in/en/products/detail/onsemi/NTHL032N065M3S/25586108) Tube | meets | 4 | 2606.94 INR | 820 |  |

117 parts checked: 98 meet every catalogued requirement.

## Q5, Q6: PFC line-frequency leg switch, Si superjunction, TO-247-3

| Requirement | Limit | Basis |
|---|---|---|
| vds_V | ≥ 525 | as the fast leg |
| id_A | ≥ 21.21 | input 12 A rms, each switch conducts half the line cycle; peak 16.97 A |
| rds_ohm | ≤ 20.32m | conduction loss of the leg (one switch always on, Iin² × Rds) at most 0.25% of the 2106 W, with Rds at 25 °C rising 1.8 times when hot |
| package |  |  |
| technology | one of Si |  |

- Must fit the board's footprint `Package_TO_SOT_THT:TO-247-3_Vertical`.

Searched for: `MOSFET N-CH 600V TO247-3 CoolMOS`; `MOSFET N-CH 650V TO-247-3 superjunction`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Infineon Technologies IPW60R016CM8XKSA1](https://www.digikey.in/en/products/detail/infineon-technologies/IPW60R016CM8XKSA1/23018590) Tube | meets | 2 | 3364.40 INR | 607 |  |
| 2 | [Infineon Technologies IPW65R018CFD7XKSA1](https://www.digikey.in/en/products/detail/infineon-technologies/IPW65R018CFD7XKSA1/15283592) Tube | meets | 2 | 3690.00 INR | 459 |  |
| 3 | [Infineon Technologies IPW60R018CFD7XKSA1](https://www.digikey.in/en/products/detail/infineon-technologies/IPW60R018CFD7XKSA1/8627190) Tube | meets | 2 | 3862.14 INR | 1125 |  |
| 4 | [Infineon Technologies IPW60R017C7XKSA1](https://www.digikey.in/en/products/detail/infineon-technologies/IPW60R017C7XKSA1/6599474) Tube | meets | 2 | 4365.50 INR | 5309 |  |
| 5 | [Infineon Technologies IPW60R145CFD7XKSA1](https://www.digikey.in/en/products/detail/infineon-technologies/IPW60R145CFD7XKSA1/8627193)  | fails | 2 | 0.00 INR | 106473 | id_A 16 below the 21.21 needed; rds_ohm 145m above the 20.32m allowed; lifecycle: Obsolete |

65 parts checked: 4 meet every catalogued requirement.

## Q20, Q21: Inverter switch, Si superjunction, TO-247-3

| Requirement | Limit | Basis |
|---|---|---|
| vds_V | ≥ 577.5 | bus 420 V plus 10% overshoot = 462 V / 80% |
| id_A | ≥ 33.8 | switch 13.74 A rms, coil 27.04 A peak (worst operating corner) |
| rds_ohm | ≤ 20m | on-resistance the loss figure assumes (0.02 Ω at 25 °C); a higher value raises the inverter loss |
| package |  |  |
| technology | one of Si |  |

- Output charge at most 100 nC (zero-voltage switching check assumes it): read from the datasheet.
- IGBTs are common in induction heaters at this frequency; the loss model is for MOSFETs, so an IGBT needs its own loss figures.
- Check on the datasheet: output charge Qoss ≤ 100 nC (the study's zero-voltage switching check assumes it)
- Must fit the board's footprint `Package_TO_SOT_THT:TO-247-3_Vertical`.

Searched for: `MOSFET N-CH 600V TO247-3 CoolMOS`; `MOSFET N-CH 650V TO-247-3 superjunction`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Infineon Technologies IPW60R016CM8XKSA1](https://www.digikey.in/en/products/detail/infineon-technologies/IPW60R016CM8XKSA1/23018590) Tube | meets | 2 | 3364.40 INR | 607 |  |
| 2 | [Infineon Technologies IPW65R018CFD7XKSA1](https://www.digikey.in/en/products/detail/infineon-technologies/IPW65R018CFD7XKSA1/15283592) Tube | meets | 2 | 3690.00 INR | 459 |  |
| 3 | [Infineon Technologies IPW60R018CFD7XKSA1](https://www.digikey.in/en/products/detail/infineon-technologies/IPW60R018CFD7XKSA1/8627190) Tube | meets | 2 | 3862.14 INR | 1125 |  |
| 4 | [Infineon Technologies IPW60R017C7XKSA1](https://www.digikey.in/en/products/detail/infineon-technologies/IPW60R017C7XKSA1/6599474) Tube | meets | 2 | 4365.50 INR | 5309 |  |
| 5 | [Infineon Technologies IPW60R145CFD7XKSA1](https://www.digikey.in/en/products/detail/infineon-technologies/IPW60R145CFD7XKSA1/8627193)  | fails | 2 | 0.00 INR | 106473 | id_A 16 below the 33.8 needed; rds_ohm 145m above the 20m allowed; lifecycle: Obsolete |

65 parts checked: 4 meet every catalogued requirement.

## C10, C11, C12, C13: Bulk capacitor 470 µF 450 V, snap-in Ø30, 10 mm

| Requirement | Limit | Basis |
|---|---|---|
| voltage_V | ≥ 450 | bus 400 V plus half the ripple, × 1.1 |
| dia_mm | ≤ 30 |  |
| pitch_mm | ≥ 9.7, ≤ 10.3 |  |
| package |  |  |
| cap_F | ≥ 465.3µ, ≤ 474.7µ |  |
| ripple_low_A | ≥ 930.8m | 3.72 A at 100 Hz shared by 4 |

- Check on the datasheet: life at 105 °C ≥ 3000 h
- Check on the datasheet: height ≤ 49 mm (enclosure)
- Must fit the board's footprint `Capacitor_THT:CP_Radial_D30.0mm_P10.00mm_SnapIn`.

Searched for: `CAP ALUM 470UF 20% 450V SNAP`; `470uF 450V snap-in 30x`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Chemi-Con ESMR451VSN471MR40S](https://www.digikey.in/en/products/detail/chemi-con/ESMR451VSN471MR40S/5824724) Bulk | meets | 4 | 2224.85 INR | 100 |  |
| 2 | [ZEASSET HPE471M30050FVA](https://www.digikey.in/en/products/detail/zeasset/HPE471M30050FVA/29199415) Bulk | meets | 4 | 2368.93 INR | 324 |  |
| 3 | [Chemi-Con EKMR451VSN471MR45S](https://www.digikey.in/en/products/detail/chemi-con/EKMR451VSN471MR45S/4001154) Bulk | meets | 4 | 2856.94 INR | 2927 |  |
| 4 | [Rubycon 450USC470MEFCSN30X50](https://www.digikey.in/en/products/detail/rubycon/450USC470MEFCSN30X50/3565709) Bulk | meets | 4 | 3441.87 INR | 99 |  |
| 5 | [Rubycon 450MXG470MEFCSN30X50](https://www.digikey.in/en/products/detail/rubycon/450MXG470MEFCSN30X50/3565705) Bulk | meets | 4 | 3644.33 INR | 637 |  |

114 parts checked: 41 meet every catalogued requirement.

## C14, C15: Film capacitor 470 nF 630 V PP, 22.5 mm pitch

| Requirement | Limit | Basis |
|---|---|---|
| pitch_mm | ≥ 22.27, ≤ 22.73 |  |
| length_mm | ≤ 27 |  |
| width_mm | ≤ 9 |  |
| cap_F | ≥ 465.3n, ≤ 474.7n |  |
| voltage_V | ≥ 630 |  |
| dielectric |  |  |

- Must fit the board's footprint `Capacitor_THT:C_Rect_L26.5mm_W8.5mm_P22.50mm_MKS4`.

Searched for: `CAP FILM 0.47UF 630VDC RADIAL`; `0.47uF 630V polypropylene 22.5mm`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [TDK B32923C3474M000](https://www.digikey.in/en/products/detail/tdk/B32923C3474M000/2269416) Bulk | meets | 2 | 114.89 INR | 10056 |  |
| 2 | [TDK B32923C3474K000](https://www.digikey.in/en/products/detail/tdk/B32923C3474K000/2269415) Bulk | meets | 2 | 114.89 INR | 4514 |  |
| 3 | [TDK B32923C3474K189](https://www.digikey.in/en/products/detail/tdk/B32923C3474K189/3720187) Cut Tape (CT) | meets | 2 | 114.89 INR | 1994 |  |
| 4 | [TDK B32923C3474M289](https://www.digikey.in/en/products/detail/tdk/B32923C3474M289/3492499) Cut Tape (CT) | meets | 2 | 114.89 INR | 1812 |  |
| 5 | [TDK B32923C3474K289](https://www.digikey.in/en/products/detail/tdk/B32923C3474K289/3492497) Cut Tape (CT) | meets | 2 | 114.89 INR | 479 |  |

100 parts checked: 28 meet every catalogued requirement.

## C30, C31: DC-link film capacitor 6.8 µF, 27.5 mm pitch

| Requirement | Limit | Basis |
|---|---|---|
| voltage_V | ≥ 525 | bus / 0.8 |
| pitch_mm | ≥ 37.12, ≤ 37.88 |  |
| length_mm | ≤ 42 |  |
| width_mm | ≤ 20.5 |  |
| cap_F | ≥ 6.732µ, ≤ 6.868µ |  |
| ripple_A | ≥ 6.35 | 12.7 A switching current shared by two |

- Placed tight across the half-bridge to keep the switching loop small.
- Check on the datasheet: ripple current rating at 27 kHz, if the catalogue does not give it
- Must fit the board's footprint `Capacitor_THT:C_Rect_L41.5mm_W20.0mm_P37.50mm_MKS4`.

Searched for: `CAP FILM 6.8UF 630VDC RADIAL`; `6.8uF 600V film capacitor 27.5mm`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [TDK B32926C3685M000](https://www.digikey.in/en/products/detail/tdk/B32926C3685M000/723858) Bulk | unverified | 2 | 717.23 INR | 1008 | check: ripple_A |
| 2 | [KEMET C4AF9BW4680T3FK](https://www.digikey.in/en/products/detail/kemet/C4AF9BW4680T3FK/13177665) Bulk | unverified | 2 | 728.27 INR | 107 | check: ripple_A |
| 3 | [TDK B32926C3685K000](https://www.digikey.in/en/products/detail/tdk/B32926C3685K000/3492542) Bulk | unverified | 2 | 747.73 INR | 1488 | check: ripple_A |
| 4 | [TDK B32926H3685M](https://www.digikey.in/en/products/detail/tdk/B32926H3685M/5402606) Bulk | unverified | 2 | 1090.53 INR | 5422 | check: ripple_A |
| 5 | [TDK B32676G6685K000](https://www.digikey.in/en/products/detail/tdk/B32676G6685K000/1277776) Bulk | unverified | 2 | 1214.78 INR | 624 | check: ripple_A |

62 parts checked: 0 meet every catalogued requirement.

## C20, C21: Resonant capacitor 0.22 µF ≥ 725 V PP, 37.5 mm pitch

| Requirement | Limit | Basis |
|---|---|---|
| voltage_V | ≥ 725.4 | peak 580.3 V (DC half-bus plus resonant swing) / 0.8 |
| tolerance_pct | ≤ 5 | tolerance the frequency limits assume; vessel detection also relies on it |
| dielectric | one of Polypropylene | low loss at tens of amps and tens of kilohertz |
| pitch_mm | ≥ 37.12, ≤ 37.88 |  |
| length_mm | ≤ 42 |  |
| width_mm | ≤ 15.5 |  |
| cap_F | ≥ 217.8n, ≤ 222.2n |  |
| ripple_A | ≥ 9.713 | 9.7 A rms in each capacitor of the split pair |

- Check the AC voltage rating at the operating frequency (film capacitors derate it with frequency) against 261.9 V rms.
- Capacitors sold for induction heating ("MKP resonant") are rated for this duty.
- TDK B32656A7224J000 (high-pulse series for resonant circuits, 1250 V DC / 500 V AC, 42 × 14 mm, 2197 in stock) is the alternative if the proposal's datasheet does not give 9.7 A rms at 27 kHz.
- Check on the datasheet: AC voltage rating at 27 kHz: 384 V peak resonant (272 V rms) on each
- Check on the datasheet: rms current rating at 27 kHz
- Must fit the board's footprint `Capacitor_THT:C_Rect_L41.5mm_W15.0mm_P37.50mm_MKS4`.

Searched for: `CAP FILM 0.22UF 5% 1.25KVDC RADIAL`; `CAP FILM 0.22UF 5% 1.6KVDC RADIAL`; `B32656A7224J000`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [KEMET R75RW32205030J](https://www.digikey.in/en/products/detail/kemet/R75RW32205030J/13544821) Bulk | unverified | 2 | 455.07 INR | 103 | check: ripple_A |
| 2 | [TDK B32656A7224J000](https://www.digikey.in/en/products/detail/tdk/B32656A7224J000/1648004) Bulk | unverified | 2 | 771.87 INR | 2197 | check: ripple_A |
| 3 | [KEMET PHE450RR6220JR06L2](https://www.digikey.in/en/products/detail/kemet/PHE450RR6220JR06L2/9842239) Bulk | unverified | 2 | 950.94 INR | 56 | check: ripple_A |
| 4 | [KEMET R75RN32205030J](https://www.digikey.in/en/products/detail/kemet/R75RN32205030J/13544832) Bulk | fails | 2 | 360.39 INR | 142 | pitch_mm 22.5 below the 37.12 needed |
| 5 | [KEMET R75RR322050L4J](https://www.digikey.in/en/products/detail/kemet/R75RR322050L4J/13544847) Bulk | fails | 2 | 374.99 INR | 74 | pitch_mm 27.5 below the 37.12 needed; width_mm 24 above the 15.5 allowed |

37 parts checked: 0 meet every catalogued requirement.

## U1, U2, U3, U4: Isolated dual gate driver UCC21520DW, SOIC-16W

| Requirement | Limit | Basis |
|---|---|---|
| package |  |  |

- One per leg: channel A high side (bootstrap), channel B low side. The study asked for one driver for the inverter; the PFC legs need three more.
- Check on the datasheet: UVLO: the A version's output cut-out is lower than the standard part's 8 V; check it against each switch's minimum gate voltage, and that the control board holds PWM off below about 15 V on the 18 V rail
- Must fit the board's footprint `Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm`.

Searched for: `UCC21520ADWR`; `UCC21520DWR`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Texas Instruments UCC21520ADWR](https://www.digikey.in/en/products/detail/texas-instruments/UCC21520ADWR/6412314) Cut Tape (CT) | meets | 4 | 1353.25 INR | 3302 |  |
| 2 | [Texas Instruments UCC21520DWR](https://www.digikey.in/en/products/detail/texas-instruments/UCC21520DWR/6148231) Cut Tape (CT) | meets | 4 | 1353.25 INR | 6 |  |

2 parts checked: 2 meet every catalogued requirement.

## U5, U6: Current sensor ACS724LLCTR-30AB, SOIC-8

| Requirement | Limit | Basis |
|---|---|---|
| package |  |  |

- Must fit the board's footprint `Package_SO:SOIC-8_3.9x4.9mm_P1.27mm`.

Searched for: `ACS724LLCTR-30AB-T`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Allegro MicroSystems ACS724LLCTR-30AB-T](https://www.digikey.in/en/products/detail/allegro-microsystems/ACS724LLCTR-30AB-T/5175291) Cut Tape (CT) | meets | 2 | 684.67 INR | 3882 |  |

1 parts checked: 1 meet every catalogued requirement.

## U7: Current sensor ACS732KLATR-40AB, SOIC-16W

| Requirement | Limit | Basis |
|---|---|---|
| package |  |  |

- Digi-Key lists it as discontinued but holds stock: bought for the prototypes. For production, replace it with a current transformer or a sensor in active supply with at least 1 MHz bandwidth.
- Check on the datasheet: PROGRAM pin: tied to ground here; confirm on the datasheet
- Check on the datasheet: fault threshold from VOC: set R36/R37 for the trip current
- Must fit the board's footprint `Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm`.

Searched for: `ACS732KLATR-40AB-T`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Allegro MicroSystems ACS732KLATR-40AB-T](https://www.digikey.in/en/products/detail/allegro-microsystems/ACS732KLATR-40AB-T/8255922) Cut Tape (CT) | unverified | 1 | 354.22 INR | 1668 | check: lifecycle: Discontinued at DigiKey (accepted for prototypes: prototype quantity in stock; production needs a replacement) |

1 parts checked: 0 meet every catalogued requirement.

## D10, D11, D12, D13: Bootstrap diode, ultrafast 1000 V, SMA

| Requirement | Limit | Basis |
|---|---|---|
| package |  |  |
| vrrm_V | ≥ 600 |  |
| if_A | ≥ 1 |  |
| trr_s | ≤ 75n |  |

- Check on the datasheet: reverse recovery ≤ 75 ns if the catalogue does not give it
- Must fit the board's footprint `Diode_SMD:D_SMA`.

Searched for: `US1M`; `DIODE GEN PURP 1KV 1A SMA ultrafast`; `RS1M`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [SMC Diode Solutions US1M](https://www.digikey.in/en/products/detail/smc-diode-solutions/US1M/17398928) Cut Tape (CT) | meets | 4 | 42.29 INR | 5118 |  |
| 2 | [Nexperia USA Inc. US1MJ](https://www.digikey.in/en/products/detail/nexperia-usa-inc/US1MJ/26266114) Cut Tape (CT) | meets | 4 | 44.16 INR | 8394 |  |
| 3 | [Diotec Semiconductor US1M](https://www.digikey.in/en/products/detail/diotec-semiconductor/US1M/18833651) Cut Tape (CT) | meets | 4 | 70.73 INR | 12055 |  |
| 4 | [Diotec Semiconductor US1M-AQ](https://www.digikey.in/en/products/detail/diotec-semiconductor/US1M-AQ/18833655) Cut Tape (CT) | meets | 4 | 73.72 INR | 2258 |  |
| 5 | [Comchip Technology US1M-HF](https://www.digikey.in/en/products/detail/comchip-technology/US1M-HF/12713336) Cut Tape (CT) | meets | 4 | 82.71 INR | 8881 |  |

132 parts checked: 25 meet every catalogued requirement.

## D30: Signal diode 1N4148W, SOD-123

| Requirement | Limit | Basis |
|---|---|---|
| package |  |  |
| vrrm_V | ≥ 75 |  |

- Must fit the board's footprint `Diode_SMD:D_SOD-123`.

Searched for: `1N4148W`; `1N4148W SOD-123`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Diotec Semiconductor 1N4148WGW](https://www.digikey.in/en/products/detail/diotec-semiconductor/1N4148WGW/22191721) Cut Tape (CT) | meets | 1 | 9.36 INR | 383 |  |
| 2 | [MCC (Micro Commercial Components) 1N4148W-TP](https://www.digikey.in/en/products/detail/mcc-micro-commercial-components/1N4148W-TP/717196) Cut Tape (CT) | meets | 1 | 10.29 INR | 377753 |  |
| 3 | [SMC Diode Solutions 1N4148W](https://www.digikey.in/en/products/detail/smc-diode-solutions/1N4148W/6022450) Cut Tape (CT) | meets | 1 | 13.10 INR | 511244 |  |
| 4 | [Panjit International Inc. 1N4148W_R1_00001](https://www.digikey.in/en/products/detail/panjit-international-inc/1N4148W-R1-00001/14660400) Cut Tape (CT) | meets | 1 | 14.97 INR | 69931 |  |
| 5 | [Comchip Technology 1N4148W-HF](https://www.digikey.in/en/products/detail/comchip-technology/1N4148W-HF/12326093) Cut Tape (CT) | meets | 1 | 14.97 INR | 22343 |  |

116 parts checked: 35 meet every catalogued requirement.

## Q30: N-MOSFET 2N7002, SOT-23

| Requirement | Limit | Basis |
|---|---|---|
| package |  |  |
| vds_V | ≥ 60 |  |

- Must fit the board's footprint `Package_TO_SOT_SMD:SOT-23`.

Searched for: `2N7002`; `2N7002 SOT-23`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Diotec Semiconductor 2N7002](https://www.digikey.in/en/products/detail/diotec-semiconductor/2N7002/13163336) Cut Tape (CT) | meets | 1 | 14.97 INR | 182064 |  |
| 2 | [MCC (Micro Commercial Components) 2N7002-TP](https://www.digikey.in/en/products/detail/mcc-micro-commercial-components/2N7002-TP/1959296) Cut Tape (CT) | meets | 1 | 16.84 INR | 149605 |  |
| 3 | [Diodes Incorporated 2N7002-7-F](https://www.digikey.in/en/products/detail/diodes-incorporated/2N7002-7-F/717681) Cut Tape (CT) | meets | 1 | 20.58 INR | 1033926 |  |
| 4 | [onsemi 2N7002LT1G](https://www.digikey.in/en/products/detail/onsemi/2N7002LT1G/918297) Cut Tape (CT) | meets | 1 | 24.33 INR | 1712780 |  |
| 5 | [onsemi 2N7002K](https://www.digikey.in/en/products/detail/onsemi/2N7002K/2060348) Cut Tape (CT) | meets | 1 | 32.75 INR | 107073 |  |

148 parts checked: 14 meet every catalogued requirement.

## J3: Bus output terminal block to the aux board, Würth 691404910002B

| Requirement | Limit | Basis |
|---|---|---|
| positions | ≥ 1.998, ≤ 2.002 |  |
| voltage_V | ≥ 450 |  |

- Check on the datasheet: footprint against a sample (the aux board's open item)
- Must fit the board's footprint `aux-flyback:Wuerth_691404910002B_WR-TBL_4049B_1x02_P7.50mm_Horizontal`.

Searched for: `691404910002B`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Würth Elektronik 691404910002B](https://www.digikey.in/en/products/detail/würth-elektronik/691404910002B/9673397) Bulk | meets | 1 | 519.26 INR | 328 |  |

1 parts checked: 1 meet every catalogued requirement.

## J4: 18 V input terminal block, 2 way, 5.08 mm (Phoenix MKDS 1,5/2-5,08)

| Requirement | Limit | Basis |
|---|---|---|
| positions | ≥ 1.998, ≤ 2.002 |  |

- Must fit the board's footprint `TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal`.

Searched for: `1715721`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Phoenix Contact 1715721](https://www.digikey.in/en/products/detail/phoenix-contact/1715721/260631) Bulk | meets | 1 | 108.53 INR | 20729 |  |

1 parts checked: 1 meet every catalogued requirement.

## J5: Box header 2 × 13, 2.54 mm, vertical

| Requirement | Limit | Basis |
|---|---|---|
| positions | ≥ 25.97, ≤ 26.03 |  |

- Check on the datasheet: fits the KiCad IDC 2 × 13 box-header footprint
- Must fit the board's footprint `Connector_IDC:IDC-Header_2x13_P2.54mm_Vertical`.

Searched for: `302-S261`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [On Shore Technology Inc. 302-S261](https://www.digikey.in/en/products/detail/on-shore-technology-inc/302-S261/2794237) Tray | meets | 1 | 34.62 INR | 5370 |  |

1 parts checked: 1 meet every catalogued requirement.

## J6: JST XH 2 way header, vertical

| Requirement | Limit | Basis |
|---|---|---|
| positions | ≥ 1.998, ≤ 2.002 |  |

- Must fit the board's footprint `Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical`.

Searched for: `B2B-XH-A(LF)(SN)`; `B2B-XH-A`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [JST Sales America Inc. B2B-XH-A](https://www.digikey.in/en/products/detail/jst-sales-america-inc/B2B-XH-A/1651045) Bulk | meets | 1 | 9.36 INR | 156225 |  |
| 2 | [JST Sales America Inc. B2B-XH-A-M](https://www.digikey.in/en/products/detail/jst-sales-america-inc/B2B-XH-A-M/3926507) Bulk | meets | 1 | 10.29 INR | 18254 |  |
| 3 | [JST Sales America Inc. B2B-XH-AM](https://www.digikey.in/en/products/detail/jst-sales-america-inc/B2B-XH-AM/1016630) Bulk | meets | 1 | 10.29 INR | 11267 |  |
| 4 | [JST Sales America Inc. B2B-XH-A-GU](https://www.digikey.in/en/products/detail/jst-sales-america-inc/B2B-XH-A-GU/2043065) Bulk | meets | 1 | 77.65 INR | 17427 |  |
| 5 | [JST Sales America Inc. B2B-XH-A-Y](https://www.digikey.in/en/products/detail/jst-sales-america-inc/B2B-XH-A-Y/27507042) Bulk | meets | 1 | 6.04 INR | 0 | sold in 1000 minimum |

9 parts checked: 5 meet every catalogued requirement.

## R3: Resistor 180Ω, 2512

| Requirement | Limit | Basis |
|---|---|---|
| package |  |  |
| resistance_ohm | ≥ 179.8, ≤ 180.2 |  |
| power_W | ≥ 1 |  |
| tolerance_pct | ≤ 5 |  |

- Must fit the board's footprint `Resistor_SMD:R_2512_6332Metric`.

Searched for: `RES 180 OHM 5% 1W 2512`; `RES 180 OHM 2512`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Stackpole Electronics Inc RMCF2512JT180R](https://www.digikey.in/en/products/detail/stackpole-electronics-inc/RMCF2512JT180R/1757001) Cut Tape (CT) | meets | 1 | 20.58 INR | 17165 |  |
| 2 | [Bourns Inc. CR2512-JW-181ELF](https://www.digikey.in/en/products/detail/bourns-inc/CR2512-JW-181ELF/4698155) Cut Tape (CT) | meets | 1 | 22.45 INR | 3058 |  |
| 3 | [Stackpole Electronics Inc RMCF2512FT180R](https://www.digikey.in/en/products/detail/stackpole-electronics-inc/RMCF2512FT180R/6265235) Cut Tape (CT) | meets | 1 | 23.39 INR | 3569 |  |
| 4 | [Vishay Dale CRCW2512180RJNEG](https://www.digikey.in/en/products/detail/vishay-dale/CRCW2512180RJNEG/1173423) Cut Tape (CT) | meets | 1 | 25.26 INR | 17819 |  |
| 5 | [Vishay Dale CRCW2512180RFKEG](https://www.digikey.in/en/products/detail/vishay-dale/CRCW2512180RFKEG/1199143) Cut Tape (CT) | meets | 1 | 26.20 INR | 3058 |  |

183 parts checked: 36 meet every catalogued requirement.

## R4: Resistor 100Ω, 0805

| Requirement | Limit | Basis |
|---|---|---|
| package |  |  |
| resistance_ohm | ≥ 99.9, ≤ 100.1 |  |
| power_W | ≥ 125m |  |
| tolerance_pct | ≤ 5 |  |

- Must fit the board's footprint `Resistor_SMD:R_0805_2012Metric`.

Searched for: `RES 100 OHM 5% 1/8W 0805`; `RES 100 OHM 0805`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [TE Connectivity Passive Product CRG0805F100R](https://www.digikey.in/en/products/detail/te-connectivity-passive-product/CRG0805F100R/2380830) Cut Tape (CT) | meets | 1 | 9.36 INR | 868623 |  |
| 2 | [Vishay Dale CRCW0805100RFKEA](https://www.digikey.in/en/products/detail/vishay-dale/CRCW0805100RFKEA/1175523) Cut Tape (CT) | meets | 1 | 9.36 INR | 860130 |  |
| 3 | [YAGEO RC0805JR-07100RL](https://www.digikey.in/en/products/detail/yageo/RC0805JR-07100RL/728238) Cut Tape (CT) | meets | 1 | 9.36 INR | 348272 |  |
| 4 | [Stackpole Electronics Inc RMCF0805JT100R](https://www.digikey.in/en/products/detail/stackpole-electronics-inc/RMCF0805JT100R/1757756) Cut Tape (CT) | meets | 1 | 9.36 INR | 190252 |  |
| 5 | [Panasonic Industry ERJ-6GEYJ101V](https://www.digikey.in/en/products/detail/panasonic-industry/ERJ-6GEYJ101V/89678) Cut Tape (CT) | meets | 1 | 9.36 INR | 174884 |  |

196 parts checked: 17 meet every catalogued requirement.

## R5, R12, R14, R18, R20, R24, R26, R30, R32, R34, R35: Resistor 10kΩ, 0805

| Requirement | Limit | Basis |
|---|---|---|
| package |  |  |
| resistance_ohm | ≥ 9.99k, ≤ 10.01k |  |
| power_W | ≥ 125m |  |
| tolerance_pct | ≤ 5 |  |

- Must fit the board's footprint `Resistor_SMD:R_0805_2012Metric`.

Searched for: `RES 10K OHM 5% 1/8W 0805`; `RES 10K OHM 0805`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Walsin Technology Corporation WR08X103 JTL](https://www.digikey.in/en/products/detail/walsin-technology-corporation/WR08X103-JTL/13240734) Cut Tape (CT) | meets | 11 | 12.35 INR | 59753 |  |
| 2 | [Stackpole Electronics Inc RMCF0805JT10K0](https://www.digikey.in/en/products/detail/stackpole-electronics-inc/RMCF0805JT10K0/1757762) Cut Tape (CT) | meets | 11 | 13.59 INR | 1319334 |  |
| 3 | [Stackpole Electronics Inc RMCF0805JG10K0](https://www.digikey.in/en/products/detail/stackpole-electronics-inc/RMCF0805JG10K0/1757769) Cut Tape (CT) | meets | 11 | 13.59 INR | 106620 |  |
| 4 | [Bourns Inc. CR0805-JW-103ELF](https://www.digikey.in/en/products/detail/bourns-inc/CR0805-JW-103ELF/3593155) Cut Tape (CT) | meets | 11 | 15.03 INR | 283186 |  |
| 5 | [Stackpole Electronics Inc RNCP0805FTD10K0](https://www.digikey.in/en/products/detail/stackpole-electronics-inc/RNCP0805FTD10K0/2240262) Cut Tape (CT) | meets | 11 | 15.64 INR | 111948 |  |

186 parts checked: 78 meet every catalogued requirement.

## C50, C52, C73, C74, C75: Ceramic capacitor 1nF, 50 V X7R, 0805

| Requirement | Limit | Basis |
|---|---|---|
| package |  |  |
| cap_F | ≥ 999p, ≤ 1.001n |  |
| voltage_V | ≥ 50 |  |
| dielectric |  |  |

- Must fit the board's footprint `Capacitor_SMD:C_0805_2012Metric`.

Searched for: `CAP CER 1000PF 50V X7R 0805`; `CAP CER 1000PF 50V 0805`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Walsin Technology Corporation 0805B102K500CT](https://www.digikey.in/en/products/detail/walsin-technology-corporation/0805B102K500CT/9355055) Cut Tape (CT) | meets | 5 | 14.50 INR | 29207 |  |
| 2 | [Samsung Electro-Mechanics CL21B102KBANNNC](https://www.digikey.in/en/products/detail/samsung-electro-mechanics/CL21B102KBANNNC/3886678) Cut Tape (CT) | meets | 5 | 19.65 INR | 1142524 |  |
| 3 | [Samsung Electro-Mechanics CL21B102KBANFNC](https://www.digikey.in/en/products/detail/samsung-electro-mechanics/CL21B102KBANFNC/3888082) Cut Tape (CT) | meets | 5 | 19.65 INR | 135840 |  |
| 4 | [Samsung Electro-Mechanics CL21B102KBCNNNC](https://www.digikey.in/en/products/detail/samsung-electro-mechanics/CL21B102KBCNNNC/3888083) Cut Tape (CT) | meets | 5 | 20.59 INR | 221485 |  |
| 5 | [Würth Elektronik 885012207086](https://www.digikey.in/en/products/detail/würth-elektronik/885012207086/5453923) Cut Tape (CT) | meets | 5 | 25.73 INR | 18543 |  |

151 parts checked: 102 meet every catalogued requirement.

## C51, C53, C72: Ceramic capacitor 100nF, 50 V X7R, 0805

| Requirement | Limit | Basis |
|---|---|---|
| package |  |  |
| cap_F | ≥ 99.9n, ≤ 100.1n |  |
| voltage_V | ≥ 50 |  |
| dielectric |  |  |

- Must fit the board's footprint `Capacitor_SMD:C_0805_2012Metric`.

Searched for: `CAP CER 0.1UF 50V X7R 0805`; `CAP CER 0.1UF 50V 0805`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Walsin Technology Corporation MT21B104K500CT](https://www.digikey.in/en/products/detail/walsin-technology-corporation/MT21B104K500CT/15791240) Cut Tape (CT) | meets | 3 | 11.79 INR | 26382 |  |
| 2 | [Würth Elektronik 885012207098R](https://www.digikey.in/en/products/detail/würth-elektronik/885012207098R/21719484) Cut Tape (CT) | meets | 3 | 12.35 INR | 4706 |  |
| 3 | [Samsung Electro-Mechanics CL21B104KBCNNNC](https://www.digikey.in/en/products/detail/samsung-electro-mechanics/CL21B104KBCNNNC/3886661) Cut Tape (CT) | meets | 3 | 12.63 INR | 3502699 |  |
| 4 | [Samsung Electro-Mechanics CL21B104KBCNNND](https://www.digikey.in/en/products/detail/samsung-electro-mechanics/CL21B104KBCNNND/3894459) Cut Tape (CT) | meets | 3 | 12.63 INR | 50288 |  |
| 5 | [Samsung Electro-Mechanics CL21B104KBCNFNC](https://www.digikey.in/en/products/detail/samsung-electro-mechanics/CL21B104KBCNFNC/3888102) Cut Tape (CT) | meets | 3 | 13.19 INR | 608368 |  |

124 parts checked: 103 meet every catalogued requirement.

## R10, R16, R36, R37: Resistor 10kΩ, 0805

| Requirement | Limit | Basis |
|---|---|---|
| package |  |  |
| resistance_ohm | ≥ 9.99k, ≤ 10.01k |  |
| power_W | ≥ 125m |  |
| tolerance_pct | ≤ 1 |  |

- Must fit the board's footprint `Resistor_SMD:R_0805_2012Metric`.

Searched for: `RES 10K OHM 1% 1/8W 0805`; `RES 10K OHM 0805`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Stackpole Electronics Inc RNCP0805FTD10K0](https://www.digikey.in/en/products/detail/stackpole-electronics-inc/RNCP0805FTD10K0/2240262) Cut Tape (CT) | meets | 4 | 6.36 INR | 111948 |  |
| 2 | [Bourns Inc. CRT0805-FZ-1002ELF](https://www.digikey.in/en/products/detail/bourns-inc/CRT0805-FZ-1002ELF/2564206) Cut Tape (CT) | meets | 4 | 7.48 INR | 7370 |  |
| 3 | [YAGEO RT0805FRE1010KL](https://www.digikey.in/en/products/detail/yageo/RT0805FRE1010KL/17025151) Cut Tape (CT) | meets | 4 | 8.61 INR | 8125 |  |
| 4 | [YAGEO RT0805FRE0710KL](https://www.digikey.in/en/products/detail/yageo/RT0805FRE0710KL/1078908) Cut Tape (CT) | meets | 4 | 9.36 INR | 93174 |  |
| 5 | [Stackpole Electronics Inc RMCF0805FT10K0](https://www.digikey.in/en/products/detail/stackpole-electronics-inc/RMCF0805FT10K0/1760676) Cut Tape (CT) | meets | 4 | 10.10 INR | 1790194 |  |

165 parts checked: 69 meet every catalogued requirement.

## R11, R13, R17, R19: Resistor 4.7Ω, 1206

| Requirement | Limit | Basis |
|---|---|---|
| package |  |  |
| resistance_ohm | ≥ 4.695, ≤ 4.705 |  |
| power_W | ≥ 250m |  |
| tolerance_pct | ≤ 5 |  |

- Must fit the board's footprint `Resistor_SMD:R_1206_3216Metric`.

Searched for: `RES 4.7 OHM 5% 1/4W 1206`; `RES 4.7 OHM 1206`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Stackpole Electronics Inc RNCP1206FTD4R70](https://www.digikey.in/en/products/detail/stackpole-electronics-inc/RNCP1206FTD4R70/2240303) Cut Tape (CT) | meets | 4 | 7.86 INR | 64512 |  |
| 2 | [Stackpole Electronics Inc RMCF1206JT4R70](https://www.digikey.in/en/products/detail/stackpole-electronics-inc/RMCF1206JT4R70/1753901) Cut Tape (CT) | meets | 4 | 11.23 INR | 80196 |  |
| 3 | [Stackpole Electronics Inc RMCF1206FT4R70](https://www.digikey.in/en/products/detail/stackpole-electronics-inc/RMCF1206FT4R70/1759916) Cut Tape (CT) | meets | 4 | 13.85 INR | 140620 |  |
| 4 | [KOA Speer Electronics, Inc. RK73B2BTTD4R7J](https://www.digikey.in/en/products/detail/koa-speer-electronics-inc/RK73B2BTTD4R7J/10248287) Cut Tape (CT) | meets | 4 | 15.34 INR | 14413 |  |
| 5 | [KOA Speer Electronics, Inc. RK73B2BTTDD4R7J](https://www.digikey.in/en/products/detail/koa-speer-electronics-inc/RK73B2BTTDD4R7J/21680706) Cut Tape (CT) | meets | 4 | 15.34 INR | 9831 |  |

182 parts checked: 46 meet every catalogued requirement.

## R15, R21, R27, R33: Resistor 2.2Ω, 1206

| Requirement | Limit | Basis |
|---|---|---|
| package |  |  |
| resistance_ohm | ≥ 2.198, ≤ 2.202 |  |
| power_W | ≥ 250m |  |
| tolerance_pct | ≤ 5 |  |

- Must fit the board's footprint `Resistor_SMD:R_1206_3216Metric`.

Searched for: `RES 2.2 OHM 5% 1/4W 1206`; `RES 2.2 OHM 1206`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Stackpole Electronics Inc RMCF1206JT2R20](https://www.digikey.in/en/products/detail/stackpole-electronics-inc/RMCF1206JT2R20/1757627) Cut Tape (CT) | meets | 4 | 11.23 INR | 82305 |  |
| 2 | [Stackpole Electronics Inc RMCF1206JG2R20](https://www.digikey.in/en/products/detail/stackpole-electronics-inc/RMCF1206JG2R20/1757624) Cut Tape (CT) | meets | 4 | 11.23 INR | 16307 |  |
| 3 | [Bourns Inc. CR1206-J/-2R2ELF](https://www.digikey.in/en/products/detail/bourns-inc/CR1206-J-2R2ELF/3785493) Cut Tape (CT) | meets | 4 | 12.72 INR | 6546 |  |
| 4 | [Stackpole Electronics Inc RMCF1206FT2R20](https://www.digikey.in/en/products/detail/stackpole-electronics-inc/RMCF1206FT2R20/1759711) Cut Tape (CT) | meets | 4 | 13.85 INR | 22491 |  |
| 5 | [KOA Speer Electronics, Inc. RK73B2BTTD2R2J](https://www.digikey.in/en/products/detail/koa-speer-electronics-inc/RK73B2BTTD2R2J/10248247) Cut Tape (CT) | meets | 4 | 15.34 INR | 5602 |  |

186 parts checked: 45 meet every catalogued requirement.

## C60, C61, C63, C64, C67, C69, C70: Ceramic capacitor 2.2µF, 35 V X7R, 1206

| Requirement | Limit | Basis |
|---|---|---|
| package |  |  |
| cap_F | ≥ 2.198µ, ≤ 2.202µ |  |
| voltage_V | ≥ 35 |  |
| dielectric |  |  |

- Must fit the board's footprint `Capacitor_SMD:C_1206_3216Metric`.

Searched for: `CAP CER 2.2UF 35V X7R 1206`; `CAP CER 2.2UF 35V 1206`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Taiyo Yuden GMK316B7225KLHT](https://www.digikey.in/en/products/detail/taiyo-yuden/GMK316B7225KLHT/4157593) Cut Tape (CT) | meets | 7 | 132.95 INR | 2389 |  |
| 2 | [Taiyo Yuden MCASG31LSB7225KTNA01](https://www.digikey.in/en/products/detail/taiyo-yuden/MCASG31LSB7225KTNA01/16664339) Cut Tape (CT) | meets | 7 | 132.95 INR | 2061 |  |
| 3 | [TDK CGA5L3X7R1V225M160AB](https://www.digikey.in/en/products/detail/tdk/CGA5L3X7R1V225M160AB/3950159) Cut Tape (CT) | meets | 7 | 146.70 INR | 13380 |  |
| 4 | [TDK CGA5L3X7R1V225K160AB](https://www.digikey.in/en/products/detail/tdk/CGA5L3X7R1V225K160AB/3950158) Cut Tape (CT) | meets | 7 | 146.70 INR | 1721 |  |
| 5 | [Taiyo Yuden GMK316B7225MLHT](https://www.digikey.in/en/products/detail/taiyo-yuden/GMK316B7225MLHT/6563139) Cut Tape (CT) | meets | 7 | 148.01 INR | 3714 |  |

77 parts checked: 40 meet every catalogued requirement.

## C62, C65, C68, C71: Ceramic capacitor 1µF, 16 V X7R, 0805

| Requirement | Limit | Basis |
|---|---|---|
| package |  |  |
| cap_F | ≥ 999n, ≤ 1.001µ |  |
| voltage_V | ≥ 16 |  |
| dielectric |  |  |

- Must fit the board's footprint `Capacitor_SMD:C_0805_2012Metric`.

Searched for: `CAP CER 1UF 16V X7R 0805`; `CAP CER 1UF 16V 0805`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Samsung Electro-Mechanics CL21B105KOFNFNE](https://www.digikey.in/en/products/detail/samsung-electro-mechanics/CL21B105KOFNFNE/3888588) Cut Tape (CT) | meets | 4 | 22.08 INR | 1217 |  |
| 2 | [Samsung Electro-Mechanics CL21B105KOFNNWE](https://www.digikey.in/en/products/detail/samsung-electro-mechanics/CL21B105KOFNNWE/3888589) Cut Tape (CT) | meets | 4 | 22.83 INR | 3894 |  |
| 3 | [Murata Electronics GRM21BR71C105MA01K](https://www.digikey.in/en/products/detail/murata-electronics/GRM21BR71C105MA01K/2546961) Cut Tape (CT) | meets | 4 | 26.94 INR | 9950 |  |
| 4 | [Murata Electronics GRM21BR71C105MA01L](https://www.digikey.in/en/products/detail/murata-electronics/GRM21BR71C105MA01L/586691) Cut Tape (CT) | meets | 4 | 26.94 INR | 8775 |  |
| 5 | [Murata Electronics GRM21BR71C105KA01K](https://www.digikey.in/en/products/detail/murata-electronics/GRM21BR71C105KA01K/2546959) Cut Tape (CT) | meets | 4 | 31.06 INR | 13503 |  |

130 parts checked: 63 meet every catalogued requirement.

## R22: Resistor 100kΩ, 0805

| Requirement | Limit | Basis |
|---|---|---|
| package |  |  |
| resistance_ohm | ≥ 99.9k, ≤ 100.1k |  |
| power_W | ≥ 125m |  |
| tolerance_pct | ≤ 1 |  |

- Must fit the board's footprint `Resistor_SMD:R_0805_2012Metric`.

Searched for: `RES 100K OHM 1% 1/8W 0805`; `RES 100K OHM 0805`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Panasonic Industry ERA-6AEB104V](https://www.digikey.in/en/products/detail/panasonic-industry/ERA-6AEB104V/1465797) Cut Tape (CT) | meets | 1 | 9.36 INR | 448469 |  |
| 2 | [Stackpole Electronics Inc RMCF0805FT100K](https://www.digikey.in/en/products/detail/stackpole-electronics-inc/RMCF0805FT100K/1760712) Cut Tape (CT) | meets | 1 | 9.36 INR | 398544 |  |
| 3 | [KOA Speer Electronics, Inc. RK73H2ATTD1003F](https://www.digikey.in/en/products/detail/koa-speer-electronics-inc/RK73H2ATTD1003F/10234279) Cut Tape (CT) | meets | 1 | 9.36 INR | 370545 |  |
| 4 | [Stackpole Electronics Inc RMCF0805FG100K](https://www.digikey.in/en/products/detail/stackpole-electronics-inc/RMCF0805FG100K/1712614) Cut Tape (CT) | meets | 1 | 9.36 INR | 300313 |  |
| 5 | [YAGEO RC0805FR-10100KL](https://www.digikey.in/en/products/detail/yageo/RC0805FR-10100KL/13694085) Cut Tape (CT) | meets | 1 | 9.36 INR | 290591 |  |

156 parts checked: 117 meet every catalogued requirement.

## R23, R25, R29, R31: Resistor 10Ω, 1206

| Requirement | Limit | Basis |
|---|---|---|
| package |  |  |
| resistance_ohm | ≥ 9.99, ≤ 10.01 |  |
| power_W | ≥ 250m |  |
| tolerance_pct | ≤ 5 |  |

- Must fit the board's footprint `Resistor_SMD:R_1206_3216Metric`.

Searched for: `RES 10 OHM 5% 1/4W 1206`; `RES 10 OHM 1206`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Stackpole Electronics Inc RMCF1206JG10R0](https://www.digikey.in/en/products/detail/stackpole-electronics-inc/RMCF1206JG10R0/1757338) Cut Tape (CT) | meets | 4 | 10.10 INR | 34747 |  |
| 2 | [Walsin Technology Corporation WR12X100 JTL](https://www.digikey.in/en/products/detail/walsin-technology-corporation/WR12X100-JTL/13240676) Cut Tape (CT) | meets | 4 | 10.48 INR | 22054 |  |
| 3 | [Stackpole Electronics Inc RMCF1206FT10R0](https://www.digikey.in/en/products/detail/stackpole-electronics-inc/RMCF1206FT10R0/1759594) Cut Tape (CT) | meets | 4 | 11.60 INR | 578902 |  |
| 4 | [Bourns Inc. CR1206-JW-100ELF](https://www.digikey.in/en/products/detail/bourns-inc/CR1206-JW-100ELF/3741049) Cut Tape (CT) | meets | 4 | 12.72 INR | 6960 |  |
| 5 | [KOA Speer Electronics, Inc. RK73B2BTTD100J](https://www.digikey.in/en/products/detail/koa-speer-electronics-inc/RK73B2BTTD100J/10248229) Cut Tape (CT) | meets | 4 | 14.97 INR | 150940 |  |

200 parts checked: 16 meet every catalogued requirement.

## C66: Ceramic capacitor 10µF, 35 V X7R, 1206

| Requirement | Limit | Basis |
|---|---|---|
| package |  |  |
| cap_F | ≥ 9.99µ, ≤ 10.01µ |  |
| voltage_V | ≥ 35 |  |
| dielectric |  |  |

- Must fit the board's footprint `Capacitor_SMD:C_1206_3216Metric`.

Searched for: `CAP CER 10UF 35V X7R 1206`; `CAP CER 10UF 35V 1206`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Samsung Electro-Mechanics CL31B106KLHNNNE](https://www.digikey.in/en/products/detail/samsung-electro-mechanics/CL31B106KLHNNNE/3888761) Cut Tape (CT) | meets | 1 | 75.78 INR | 516410 |  |
| 2 | [Taiyo Yuden GMK316AB7106ML-TR](https://www.digikey.in/en/products/detail/taiyo-yuden/GMK316AB7106ML-TR/6563490) Cut Tape (CT) | meets | 1 | 75.78 INR | 512 |  |
| 3 | [TDK C3216X7R1V106K160AE](https://www.digikey.in/en/products/detail/tdk/C3216X7R1V106K160AE/4989868) Cut Tape (CT) | meets | 1 | 108.53 INR | 1040 |  |
| 4 | [TDK CGA5L1X7R1V106M160AE](https://www.digikey.in/en/products/detail/tdk/CGA5L1X7R1V106M160AE/4989859) Cut Tape (CT) | meets | 1 | 109.46 INR | 1907 |  |
| 5 | [Taiyo Yuden MCJCG31LBB7106MTPA01](https://www.digikey.in/en/products/detail/taiyo-yuden/MCJCG31LBB7106MTPA01/16658992) Cut Tape (CT) | meets | 1 | 127.24 INR | 832 |  |

96 parts checked: 32 meet every catalogued requirement.

## R28: Resistor 20kΩ, 0805

| Requirement | Limit | Basis |
|---|---|---|
| package |  |  |
| resistance_ohm | ≥ 19.98k, ≤ 20.02k |  |
| power_W | ≥ 125m |  |
| tolerance_pct | ≤ 1 |  |

- Must fit the board's footprint `Resistor_SMD:R_0805_2012Metric`.

Searched for: `RES 20K OHM 1% 1/8W 0805`; `RES 20K OHM 0805`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [KOA Speer Electronics, Inc. RK73H2ATTD2002F](https://www.digikey.in/en/products/detail/koa-speer-electronics-inc/RK73H2ATTD2002F/10234290) Cut Tape (CT) | meets | 1 | 9.36 INR | 264346 |  |
| 2 | [Vishay Dale CRCW080520K0FKEA](https://www.digikey.in/en/products/detail/vishay-dale/CRCW080520K0FKEA/1175783) Cut Tape (CT) | meets | 1 | 9.36 INR | 192165 |  |
| 3 | [TE Connectivity Passive Product CRG0805F20K](https://www.digikey.in/en/products/detail/te-connectivity-passive-product/CRG0805F20K/2380867) Cut Tape (CT) | meets | 1 | 9.36 INR | 148515 |  |
| 4 | [Stackpole Electronics Inc RMCF0805FT20K0](https://www.digikey.in/en/products/detail/stackpole-electronics-inc/RMCF0805FT20K0/1760314) Cut Tape (CT) | meets | 1 | 9.36 INR | 137452 |  |
| 5 | [YAGEO RC0805FR-0720KL](https://www.digikey.in/en/products/detail/yageo/RC0805FR-0720KL/727720) Cut Tape (CT) | meets | 1 | 9.36 INR | 137103 |  |

161 parts checked: 45 meet every catalogued requirement.

## R38, R39, R40, R41, R43, R44, R45, R46, R48, R49, R50, R51: Resistor 1MΩ, 1206

| Requirement | Limit | Basis |
|---|---|---|
| package |  |  |
| resistance_ohm | ≥ 999k, ≤ 1.001M |  |
| power_W | ≥ 250m |  |
| tolerance_pct | ≤ 1 |  |

- Check on the datasheet: working voltage ≥ 200 V (not in the catalogue: datasheet)
- Must fit the board's footprint `Resistor_SMD:R_1206_3216Metric`.

Searched for: `RES 1M OHM 1% 1/4W 1206`; `RES 1M OHM 1206`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Walsin Technology Corporation WR12X1004FTL](https://www.digikey.in/en/products/detail/walsin-technology-corporation/WR12X1004FTL/13241021) Cut Tape (CT) | meets | 12 | 19.98 INR | 33251 |  |
| 2 | [Stackpole Electronics Inc RMCF1206FG1M00](https://www.digikey.in/en/products/detail/stackpole-electronics-inc/RMCF1206FG1M00/1758780) Cut Tape (CT) | meets | 12 | 20.88 INR | 131188 |  |
| 3 | [Stackpole Electronics Inc RMCF1206FT1M00](https://www.digikey.in/en/products/detail/stackpole-electronics-inc/RMCF1206FT1M00/1759703) Cut Tape (CT) | meets | 12 | 22.23 INR | 7477 |  |
| 4 | [Bourns Inc. CR1206-FX-1004ELF](https://www.digikey.in/en/products/detail/bourns-inc/CR1206-FX-1004ELF/2562680) Cut Tape (CT) | meets | 12 | 24.03 INR | 31845 |  |
| 5 | [KOA Speer Electronics, Inc. RK73H2BTTD1004F](https://www.digikey.in/en/products/detail/koa-speer-electronics-inc/RK73H2BTTD1004F/10236254) Cut Tape (CT) | meets | 12 | 26.94 INR | 194344 |  |

164 parts checked: 117 meet every catalogued requirement.

## R42, R47, R52: Resistor 16kΩ, 0805

| Requirement | Limit | Basis |
|---|---|---|
| package |  |  |
| resistance_ohm | ≥ 15.98k, ≤ 16.02k |  |
| power_W | ≥ 125m |  |
| tolerance_pct | ≤ 1 |  |

- Must fit the board's footprint `Resistor_SMD:R_0805_2012Metric`.

Searched for: `RES 16K OHM 1% 1/8W 0805`; `RES 16K OHM 0805`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [YAGEO RT0805FRE0716KL](https://www.digikey.in/en/products/detail/yageo/RT0805FRE0716KL/1078992) Cut Tape (CT) | meets | 3 | 6.46 INR | 22834 |  |
| 2 | [Stackpole Electronics Inc RMCF0805FT16K0](https://www.digikey.in/en/products/detail/stackpole-electronics-inc/RMCF0805FT16K0/1760558) Cut Tape (CT) | meets | 3 | 7.58 INR | 33211 |  |
| 3 | [YAGEO RT0805DRE0716KL](https://www.digikey.in/en/products/detail/yageo/RT0805DRE0716KL/1078458) Cut Tape (CT) | meets | 3 | 9.26 INR | 5283 |  |
| 4 | [KOA Speer Electronics, Inc. RK73H2ATTD1602F](https://www.digikey.in/en/products/detail/koa-speer-electronics-inc/RK73H2ATTD1602F/10234727) Cut Tape (CT) | meets | 3 | 9.54 INR | 14944 |  |
| 5 | [Bourns Inc. CR0805-FX-1602ELF](https://www.digikey.in/en/products/detail/bourns-inc/CR0805-FX-1602ELF/3784673) Cut Tape (CT) | meets | 3 | 10.39 INR | 31194 |  |

165 parts checked: 38 meet every catalogued requirement.

## R53, R54: Resistor 75kΩ, 2512

| Requirement | Limit | Basis |
|---|---|---|
| package |  |  |
| resistance_ohm | ≥ 74.92k, ≤ 75.07k |  |
| power_W | ≥ 1 |  |
| tolerance_pct | ≤ 5 |  |

- Check on the datasheet: working voltage ≥ 250 V (not in the catalogue: datasheet)
- Must fit the board's footprint `Resistor_SMD:R_2512_6332Metric`.

Searched for: `RES 75K OHM 5% 1W 2512`; `RES 75K OHM 2512`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Stackpole Electronics Inc RMCF2512FT75K0](https://www.digikey.in/en/products/detail/stackpole-electronics-inc/RMCF2512FT75K0/1716689) Cut Tape (CT) | meets | 2 | 26.38 INR | 5344 |  |
| 2 | [Vishay Dale CRCW251275K0JNEG](https://www.digikey.in/en/products/detail/vishay-dale/CRCW251275K0JNEG/1173486) Cut Tape (CT) | meets | 2 | 26.76 INR | 8809 |  |
| 3 | [Vishay Dale CRCW251275K0FKEG](https://www.digikey.in/en/products/detail/vishay-dale/CRCW251275K0FKEG/1173706) Cut Tape (CT) | meets | 2 | 27.69 INR | 23969 |  |
| 4 | [KOA Speer Electronics, Inc. RK73B3ATTE753J](https://www.digikey.in/en/products/detail/koa-speer-electronics-inc/RK73B3ATTE753J/10429932) Cut Tape (CT) | meets | 2 | 28.07 INR | 2950 |  |
| 5 | [YAGEO RC2512JK-0775KL](https://www.digikey.in/en/products/detail/yageo/RC2512JK-0775KL/5922623) Cut Tape (CT) | meets | 2 | 30.31 INR | 6622 |  |

109 parts checked: 36 meet every catalogued requirement.

## F1: Fuse clip 6.3 mm (Littelfuse 102071 footprint)

- two clips hold F1
- Check on the datasheet: current rating ≥ 16 A

Searched for: `01020071Z`; `fuse clip 6.3mm PCB`

| # | Part | Status | Qty | Cost per board | Stock | Why not / to check |
|---|---|---|---|---|---|---|
| 1 | [Littelfuse Inc. 01020071Z](https://www.digikey.in/en/products/detail/littelfuse-inc/01020071Z/2498889) Bulk | meets | 2 | 48.46 INR | 66212 |  |

1 parts checked: 1 meet every catalogued requirement.
