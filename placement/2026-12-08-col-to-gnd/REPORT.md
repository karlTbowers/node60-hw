# U501 COL to GND through R529 (2026-12-08)

The user's decision of 2026-12-07 ("tie COL to GND through a 0Ω resistor"), on the schematic and the board.

## Why

U501 runs in RMII mode. The LAN8670 data sheet (DS60001573K, pin table) says of COL, pin 2: "In RMII mode, this pin should be connected to VSS as it is unused and floating." The pin was unconnected, which DEC-031 listed as open. Microchip's RMII reference schematic (Figure 6-14) grounds it.

Looked at the same day and left as they are:

| Pin | In RMII mode (data sheet) | Node60 |
|---|---|---|
| 3 TXD3, 4 TXD2 | unused, pulled down inside the chip | unconnected (the reference schematic grounds them) |
| 11 TXER/ACMA | connect to VSS if ACMA is not used | GND |
| 12 TXCLK/RXPI | output, driven low; leave unconnected if RXPI is not used | unconnected |

## Schematic

`edit_sch.py sheets/t1s.kicad_sch`: pin 2's no-connect flag is replaced by the label `T1S_COL`; R529 (0 Ω, AC0402JR-070RL, the part of R525 and R527) joins `T1S_COL` to GND in the strap box, second row; the sheet's design note says so. ERC: the same 7 warnings as before, no errors. `scripts/check_schematic.py` and `scripts/mcu_pinmap.py --check` pass.

## Board

Built on the board of commit `ca44a63` (the user's hand placement and routing of 2026-12-08) with the BOARD_ID1/BOARD_ID2 pad swap of the same night.

- **R529** on B.Cu at (150.72, 39.45), pad 1 (`T1S_COL`) east toward U501: south of R514, 0.1 mm west of R514's centre line so its courtyard clears R515's.
- **`T1S_COL`**: 2.5 mm of 0.15 mm track on B.Cu from pin 2 west, stepping 0.3 mm north between TXD1's via and R515's INH pad. No via.
- **GND**: R529's pad 2 joins R514's ground pad and its via with 1.8 mm of 0.2 mm track.
- **Reference text** of R529 at (148.2, 43.1), turned 90°, 1.7 mm from the part. No other text moved.
- Nothing else moved: one footprint, one pad net (U501 pad 2) and six track segments differ from the base.

![R529 seen from the bottom](pictures/R529_bottom_view.png)

Seen from the bottom, so east is on the left: U501's west pads, R514 above, R529 in the middle, R515 below.

## Judged by KiCad

Zones refilled, all severities, schematic parity, under the board's own project and rules; every finding compared with the base board judged the same way.

| | base | with R529 |
|---|---|---|
| DRC errors | 22 | the same 22 |
| Unconnected | 13 | 13 |
| Warnings | 378 | the same 378 |
| Parity | 19 field warnings, 2 net conflicts | 19 field warnings |

No finding names R529 or `T1S_COL`. The 22 errors (20 tracks under 0.15 mm outside the escape areas, 2 ground vias inside the T1S line's 0.75 mm) and the 13 open connections are in the user's hand routing in progress and were there before. The two unconnected items and two net conflicts that changed are the BOARD_ID1/BOARD_ID2 swap, not this change.

## Rebuild

`build.sh NETLIST OUT.kicad_pcb [BASE.kicad_pcb]` rebuilds the board from `ca44a63` (or BASE). `mini_netlist.py` cuts the netlist down to R529 and its two nets, so the scripts touch nothing else on the board.
