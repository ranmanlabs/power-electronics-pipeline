# Power copper widths (draft board)

Width of each power net's copper across its route, both layers added, against the width its rms current needs (2 oz outer copper, 20 °C rise, IPC-2221). Points inside the courtyard of a part the net connects to are skipped, and so are narrow taps to small pins of sensing and filter parts (they carry signal current; the router marks them). The copper joining a leg's two transistors carries one transistor's current; in the inverter and the line-frequency leg that is the node's rms / sqrt(2) (AC_N 1.88 mm, HB_SW 3.65 mm). Where a row lists a join, the tightest point is in one. "Tightest" is the point furthest below what it needs.

| Net | Current, A rms | Needed, mm | Tightest, mm | Where (x, y mm) | Points checked | Points below |
|---|---|---|---|---|---|---|
| AC_L | 12.0 | 3.03 | 7.4 | 68, 122 | 11 | 0 |
| AC_N | 12.0 | 3.03 | 2.9 **short** | 56, 11 | 50 | 2 |
| BUS+ | 13.7 | 3.65 | - | - | 0 | - |
| BUS- | 13.7 | 3.65 | - | - | 0 | - |
| COIL_B | 19.4 | 5.89 | 8.0 | 223, 172 | 25 | 0 |
| HB_SW | 19.4 | 5.89 | 4.0 **short** | 233, 92 | 117 | 5 |
| LA_IN | 6.0 | 1.17 | - | - | 0 | - |
| LB_IN | 6.0 | 1.17 | - | - | 0 | - |
| L_C | 12.0 | 3.03 | 2.8 **short** | 58, 111 | 112 | 2 |
| L_D | 12.0 | 3.03 | 3.7 | 40, 90 | 56 | 0 |
| L_F | 12.0 | 3.03 | 8.2 | 38, 167 | 12 | 0 |
| L_IN | 12.0 | 3.03 | 7.2 | 16, 164 | 17 | 0 |
| N_D | 12.0 | 3.03 | 4.1 | 55, 73 | 8 | 0 |
| N_IN | 12.0 | 3.03 | 4.0 | 19, 134 | 92 | 0 |
| PE | 12.0 | 3.03 | 2.5 **short** | 86, 150 | 394 | 10 |
| RES_MID | 19.4 | 5.89 | 5.1 **short** | 218, 173 | 12 | 6 |
| SW_A | 6.0 | 1.17 | 1.9 | 141, 85 | 69 | 0 |
| SW_B | 6.0 | 1.17 | 2.0 | 137, 137 | 131 | 0 |
