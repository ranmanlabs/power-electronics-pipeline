# Power copper widths (draft board)

Width of each power net's copper across its route, both layers added, against the width its rms current needs (2 oz outer copper, 20 °C rise, IPC-2221). Points inside the courtyard of a part the net connects to are skipped, and so are narrow taps to small pins of sensing and filter parts (they carry signal current; the router marks them).

| Net | Current, A rms | Needed, mm | Narrowest, mm | Where (x, y mm) | Points checked | Points below |
|---|---|---|---|---|---|---|
| AC_L | 12.0 | 3.03 | 3.7 | 69, 123 | 6 | 0 |
| AC_N | 12.0 | 3.03 | 1.9 **short** | 87, 58 | 168 | 30 |
| BUS+ | 13.7 | 3.65 | - | - | 0 | - |
| BUS- | 13.7 | 3.65 | - | - | 0 | - |
| COIL_B | 19.4 | 5.89 | 3.7 **short** | 227, 167 | 24 | 1 |
| HB_SW | 19.4 | 5.89 | 0.9 **short** | 212, 70 | 130 | 68 |
| LA_IN | 6.0 | 1.17 | - | - | 0 | - |
| LB_IN | 6.0 | 1.17 | - | - | 0 | - |
| L_C | 12.0 | 3.03 | 2.1 **short** | 48, 61 | 116 | 23 |
| L_D | 12.0 | 3.03 | 2.4 **short** | 40, 89 | 56 | 19 |
| L_F | 12.0 | 3.03 | 8.2 | 38, 167 | 12 | 0 |
| L_IN | 12.0 | 3.03 | 6.6 | 15, 160 | 17 | 0 |
| N_D | 12.0 | 3.03 | 4.0 | 44, 62 | 8 | 0 |
| N_IN | 12.0 | 3.03 | 3.3 | 20, 133 | 90 | 0 |
| PE | 12.0 | 3.03 | 1.9 **short** | 48, 111 | 368 | 50 |
| RES_MID | 19.4 | 5.89 | 3.7 **short** | 224, 174 | 19 | 10 |
| SW_A | 6.0 | 1.17 | 1.2 | 140, 57 | 76 | 0 |
| SW_B | 6.0 | 1.17 | 1.6 | 164, 52 | 131 | 0 |
