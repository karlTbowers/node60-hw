# DEC-031 on the PCB (2026-12-07)

The schematic change of commit `3e786f2` (PHY WAKE_IN, WAKE_OUT and GPIO0 to U401; `T1S_IRQ_L` from R4 to P3) brought onto the board. The user accepted the ball change below on 2026-12-07 ("Yes, use H1"), and the board is on `node60.kicad_pcb`.

## Result

Judged by KiCad with zones refilled, under the board's own project and rules, against a schematic with `T1S_LINK_MCU` on H1 and without the parts another session added that day (see the last line of "Things to know"):

| | main (`3e786f2`) | this board |
|---|---|---|
| DRC errors | 0 | 0 |
| Unconnected | 0 (the schematic's new nets not counted: the board had none of them) | 0 |
| Parity | 19 field warnings | the same 19 |
| Silk warnings | 356 | 352 |
| Footprints | 313 | 322 |
| Vias | 3,487 | 3,498 |

No power pour changed. The GND planes on In1 and In4 lost 3.9 mm² each to the new vias' clearances and the In3 3V3_MAIN plane 4.8 mm²; each plane is still in the same number of pieces.

## The link-status ball changed from F2 to H1

**F2 cannot be reached.** `T1S_TERM_END` runs to F3 in the channel between rows G and F, over F1 and F2, and `T1S_TERM_DROP` runs to E3 in the channel between rows F and E, under them. A channel is 0.46 mm wide and holds one track. All four cell centres round F2 have one of those two tracks through them, so a via beside the ball does not fit either, and a via on a ball was ruled out in F11. The E/D channel is no way round for `T1S_TERM_DROP`: `SPI2_FLASH_CS_L` leaves E1 to the south-west and would have to be crossed.

**H1 (PTA25) does the same job**: EIRQ 5 and a wake-up input (WKPU[34]; Zephyr `gpioa_h` pin 9: EIRQ 5, wake-up source 38). It is a west-edge ball, and the line reaches it on B.Cu with no via. Machine check, 2026-12-07: the library pin table (NXP's IOMUX table), the IBIS model and the BSDL file agree on the ball (PTA25, GPIO_25), and EIRQ[5] and WKPU[34] are in its alternate list. PTA25 is an input-only pad (it is also OSC32K_EXTAL), which suits a status input. GATE-MCU-01 was signed off with F2; the user signed it off for H1 on 2026-12-07 as well ("Yes, signed off").

The schematic, pin plan, DEC-031 and the docs say H1 since the user agreed.

## What was done

**Parts** (all on the bottom side, at least 3.9 mm from the north edge, as the parts there already are):

| Group | Parts | Where |
|---|---|---|
| WAKE_IN | R524 (pull-down), R523 (2.2 kΩ), TP508 | south-west of U501, x 150 to 152.5, y 41.2 to 44 |
| WAKE_OUT | TP509, R526 (pull-down), R525 (0 Ω) | north-east of U501, x 163.6 to 165.6, y 34.4 to 35.7 |
| LINK | TP510, R528 (not fitted), R527 (0 Ω) | beside it, x 169 to 171, y 34.4 to 35.7 |

**U401's north-west corner, by hand** (`hand.json`). Five lines now end in a 3 × 3 block of balls there (R1, R2, P2, P3, N3), each needing its own channel:

- MDIO's and MDC's vias slid 0.75 and 0.95 mm south along their In2 tracks, and both lines run straight into their channels. MDIO's diagonal used to pass in front of R1.
- `T1S_IRQ_L` leaves B.Cu at its via and runs 6.6 mm on F.Cu to a 0.35/0.20 mm via at the cell centre between R2, R3, P2 and P3, then 0.57 mm on B.Cu into P3. Its old B.Cu path to R4 is gone.
- `T1S_WAKE_OUT_MCU` takes that freed channel to R2 at y 46.29; `T1S_WAKE_IN_MCU` enters R1 straight from the west.
- West of ball T1 the strip y 45.3 to 46.05 is left free, for the bring-up test point planned on T1.

**Fifteen joins by the board's local router** (`jobs.json`, laid by `placement/2026-11-12-route/mini_route.py`, kept in `routes.json`):

| Net | Length | Layers | Vias |
|---|---|---|---|
| `T1S_WAKE_IN` | 6.9 mm | B.Cu | 0 |
| `T1S_WAKE_OUT` | 10.3 mm | B.Cu, F.Cu | 2 |
| `T1S_LINK` | 20.1 mm | B.Cu, In2 | 2 (one in U501's pin 9 pad) |
| `T1S_WAKE_IN_MCU` | 42.0 mm | B.Cu, F.Cu | 2 |
| `T1S_WAKE_OUT_MCU` | 31.4 mm | B.Cu, F.Cu | 2 |
| `T1S_LINK_MCU` | 32.5 mm | B.Cu | 0 |
| GND (three pull-downs) | 9.0 mm | B.Cu | 2 |

**Reference texts**: the nine new parts and six whose text they displaced (C302, R301, R501, R509, TP308, U501) were placed again by `silk_place.py`; every other text stayed (`silk_local.py`).

## Things to know

- `T1S_WAKE_IN_MCU` runs 32 mm on F.Cu along y 44.05, parallel to the T1S trunk and 1.9 mm north of it (the 0.75 mm T1S rule is met). The line is held low in normal operation.
- `T1S_LINK_MCU` passes 0.03 mm south of the keep-out under Y401, between C424's ground pad and `RESET_L`, and then just outside the corner of the keep-out under Y501. It is a static line.
- `T1S_LINK` has a 0.45 mm via in U501's pin 9 pad (0.30 mm wide); the board's vias are filled and capped. It clears pin 10's pad by 0.175 mm.
- Three of the displaced reference texts stand far from their parts (R501 7.8 mm, C302 5.9 mm, R301 5.3 mm): the ground beside them is taken.
- Supply paths and RMII timing were not measured again. No power pour changed; MDIO and MDC are 0.75 and 0.95 mm longer.
- The four bring-up test points (TP426 to TP429) and the eight board-ID resistor positions (R422 to R429) that another session added to the schematic the same day are not on this board; the user places and routes those by hand. Against the repo's schematic the board therefore shows 12 missing footprints and 8 pad nets that differ, all of them those parts and their eight balls, as parity warnings.

## Rebuild

`build.sh NETLIST OUT.kicad_pcb` rebuilds the board from `3e786f2` (checked: identical to the board judged here). The netlist must come from a schematic with `T1S_LINK_MCU` on H1. `changes/pcb.md` lists every item that differs from main.
