# Power copper widths (draft board)

Width of each power net's copper across its route, both layers added, against the width its rms current needs (2 oz outer copper, 20 °C rise, IPC-2221). Points inside the courtyard of a part the net connects to are skipped, and so are narrow taps to small pins of sensing and filter parts (they carry signal current; the router marks them).

| Net | Current, A rms | Needed, mm | Narrowest, mm | Where (x, y mm) | Points checked | Points below |
|---|---|---|---|---|---|---|
| AC_L | 12.0 | 3.03 | 8.2 | 69, 123 | 6 | 0 |
| AC_N | 12.0 | 3.03 | 3.4 | 87, 58 | 168 | 0 |
| BUS+ | 13.7 | 3.65 | - | - | 0 | - |
| BUS- | 13.7 | 3.65 | - | - | 0 | - |
| COIL_B | 19.4 | 5.89 | 13.1 | 227, 165 | 24 | 0 |
| HB_SW | 19.4 | 5.89 | 5.0 **short** | 199, 58 | 130 | 4 |
| LA_IN | 6.0 | 1.17 | - | - | 0 | - |
| LB_IN | 6.0 | 1.17 | - | - | 0 | - |
| L_C | 12.0 | 3.03 | 1.9 **short** | 44, 67 | 116 | 6 |
| L_D | 12.0 | 3.03 | 4.1 | 54, 63 | 56 | 0 |
| L_F | 12.0 | 3.03 | 8.2 | 38, 167 | 12 | 0 |
| L_IN | 12.0 | 3.03 | 8.2 | 12, 155 | 17 | 0 |
| N_D | 12.0 | 3.03 | 6.9 | 55, 73 | 8 | 0 |
| N_IN | 12.0 | 3.03 | 4.1 | 40, 152 | 90 | 0 |
| PE | 12.0 | 3.03 | 1.9 **short** | 13, 129 | 368 | 22 |
| RES_MID | 19.4 | 5.89 | 3.7 **short** | 224, 174 | 19 | 10 |
| SW_A | 6.0 | 1.17 | 2.1 | 126, 52 | 76 | 0 |
| SW_B | 6.0 | 1.17 | 2.1 | 164, 52 | 131 | 0 |
