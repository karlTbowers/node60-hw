# DRC, ERC and kicad-happy, 2026-12-08

Asked by the user after their hand edit of the board (silkscreen to their liking, GND vias added): run DRC and
ERC again, update kicad-happy and run its checks. KiCad had the board open, so everything ran on a copy of the
saved file; the board in the repo was not written. Baseline for the comparison:
`reviews/2026-11-13-kicad-happy-after/`.

The edit against commit `91a0547`: 45 vias added and 11 removed (3,891 -> 3,925), a few In2 tracks re-laid
(`RESET_L`, `FORCE_ON`, `INH_HDR`), 34 more reference designators hidden and 63 moved. No part moved.

## KiCad DRC (`kicad_drc_refilled.json`, zones refilled; the board's own project and rules)

**32 errors, all at eight of the new GND vias.** 0 unconnected items. 16 warnings, the known edge-connector
outlines. Schematic parity: the 19 known `ki_fp_filters` lines. With every error of a track reported
(`kicad_drc_refilled_all_track_errors.json`) the eight vias have 22 distinct conflicts:

| Via (x, y), pad/hole | Conflict | Have | Need |
|---|---|---|---|
| (154.5, 44.85), 0.45/0.25 | `T1S_CMC_N` via at (154.475, 46.0) | 0.700 mm | 0.75 mm (T1S rule) |
| (155.6, 44.85), 0.45/0.25 | `T1S_CMC_P` via at (155.525, 46.0) | 0.702 mm | 0.75 mm |
| (153.1, 50.3), 0.45/0.25 | `T1S_P` track on F.Cu (y 49.9) | 0.093 mm | 0.75 mm |
| | `T1S_N` track on B.Cu | 0.435 mm | 0.75 mm |
| | `T1S_N` via at (153.125, 49.225) | 0.625 mm | 0.75 mm |
| (156.8, 50.1), 0.45/0.25 | `T1S_P` track on B.Cu | 0.347 mm | 0.75 mm |
| | `T1S_P` via at (156.8625, 49.2375) | 0.415 mm | 0.75 mm |
| | `T1S_P` tracks on F.Cu | 0.557 mm | 0.75 mm |
| (161.1, 58.35), 0.45/0.25 | `T1S_TERM_COIL_R` track on B.Cu | 0.061 mm | 0.15 mm |
| (166.0, 37.15), 0.45/0.25 | `RMII0_T1S_RX_ER` track on In2 | 0.138 mm | 0.15 mm (2 oz inner) |
| (194.9, 56.55), 0.35/0.20 | hole to U401 ball C1 (`NTC_RSENSE`) | 0.183 mm | 0.20 mm |
| (202.35, 54.5), 0.35/0.20 | `NTC_SW2` and `SWD_SWO` tracks on In2 | 0.100 mm | 0.15 mm (2 oz inner) |

The four at x 153 to 157 stand inside the T1S zone, two of them in the trunk corridor's F.Cu band, where the
stitching runs of November and December placed none on purpose.

The saved file's zone fills are stale: as saved (`kicad_drc_as_saved.json`) DRC counts 42 errors, 10 of them
gone after a refill.

**Fixed the same day** (user: "KiCad closed, fix them"; "if there is not a good spot for the vias i added just
delete them"), run `placement/2026-12-08-gnd-via-fix/` (`moves.json`, `build.sh`): seven vias moved to the
nearest spot that keeps every rule, five of them by 0.1 mm or less, and one deleted.

| Via | Now | Moved |
|---|---|---|
| (154.5, 44.85) | (154.5, 44.80) | 0.05 mm |
| (155.6, 44.85) | (155.6, 44.80) | 0.05 mm |
| (153.1, 50.3) | (153.1, 50.975) | 0.675 mm |
| (156.8, 50.1) | (156.575, 50.45) | 0.416 mm |
| (161.1, 58.35) | (161.075, 58.45) | 0.103 mm |
| (166.0, 37.15) | (166.0, 37.175) | 0.025 mm |
| (194.9, 56.55) | (194.925, 56.545) | 0.025 mm, at the limit of the hole rule to ball C1 and of the In2 clearance |
| (202.35, 54.5) | deleted | between two In2 tracks 0.55 mm apart; nearest clear spot 1.3 mm away |

DRC after it, zones refilled, every track error reported: **0 errors, 0 unconnected**, the 16 silk warnings,
parity as before (`placement/2026-12-08-gnd-via-fix/drc.json`). The kicad-happy numbers below are from before
the fix.

## KiCad ERC (`kicad_erc.json`)

0 errors. 5 warnings, "unconnected wire endpoint", all on the power-entry sheet: at R201's two sense pins
((220.98, 57.15) and (226.06, 57.15)), at R202 ((322.58, 101.6)), at (137.16, 101.6) and at (500.38, 229.87).
They were not in the ERC of 2026-11-12. The netlist is right (parity is clean and no pin is reported
unconnected); why ERC flags these ends was not looked into. The two `pin_to_pin` lines are the excluded ones
(U501 pins 11 and 32); pin 32's exclusion is out of date, since WAKE_IN is no longer on GND (DEC-031).

## kicad-happy 3.0.2 (already the latest; marketplace refreshed 2026-12-08)

Run on the refilled copy with the options of November.

| Analyzer | 2026-11-13 | 2026-12-08 |
|---|---|---|
| `analyze_schematic.py` | 114: 2 warning, 112 info | 130: 4 warning, 126 info |
| `analyze_pcb.py --full --proximity --schematic` | 374: 11 error, 210 warning, 153 info | 769: 9 error, 591 warning, 169 info |
| `cross_analysis.py` | 2 warning | 1 warning |
| `analyze_emc.py`, CISPR 25, automotive | 56: 13 warning, 43 info; score 82 | 65: 1 error, 23 warning, 41 info; score 56.5 |
| `analyze_thermal.py`, 85 °C | skipped | skipped (no structured datasheet extractions) |
| `simulate_subcircuits.py` (ngspice) | not run | 49 benches: 43 pass, 3 info, 3 skipped, 0 fail |

What is new or changed, and what it is:

- **TV-001, U501: 6 vias in the exposed pad, 9 asked** (Microchip C04-2500 Rev B, the fix N1 of 2026-11-13).
  Real, and not from this edit: commit `91a0547` has six too. The hand route of December 2026 moved U501 and
  kept the rows at y 37.10 and 39.55; the middle row is gone.
- TV-001, U201 none: as in November.
- PCB errors: eight edge connectors' courtyards over the board edge (by design) and the 0.075 mm via ring
  (known, the question to JLCPCB). The two RT-001 errors of November are gone.
- VP-001, 566 vias in SMD pads (185 in November): by design since DEC-027 rev. C, every via filled and capped.
- EMC RP-001, error on `SWD_CLK` and 4 warnings: signal vias with no GND via within 1 mm. Same class as the
  47 return vias that found no site on 2026-12-08; `SWD_CLK` is a debug clock.
- EMC GP-004, In2 GND fill 38 %: expected, In2 is a mixed layer and the flood only takes what is left.
- EMC GP-001, `T1S_P`/`T1S_N` 91/89 % over the reference plane: measured here against In1's fill, 8.1 % and
  7.0 % of the F.Cu trunk has no In1 GND under it, all at the connector pins (x 133 to 139 and 172 to 177)
  and at the tap vias (x 153 and 157), which are holes through the plane. No slot under the coupled runs.
- EMC DC-001, U201's nearest capacitor 5.3 mm away (C208/C209 on VBAT_D): heuristic; not checked against
  TI's layout guidance.
- EMC CK-003, ten clock lines near J401/J402/J903: J401 and J402 are the debug and bring-up headers; the
  two at J903 are the 50 MHz oscillator lines that D27 placed between J903 and U401.
- Cross XV-001, JP401 in the schematic and not on the board: expected, the shunt has no footprint.
- Schematic RS-001 (`3V3_MAIN_REG`, `VBAT_Q2D` without a declared source) and PU-001 (U201 TMR): heuristics;
  both rails are fed through parts the detector does not follow. DS-002: no `datasheets/` folder in the repo
  (the documents are in the private vendor-docs repo), so nothing here is datasheet-verified by the tool.

## Not run

The deep per-IC datasheet pass, structured datasheet extraction, the lifecycle audit (run on 2026-11-13) and
Gerber analysis (no fabrication output yet). `t1s_stubs.py`, `rmii_timing.py`, `measure_paths.sh` and `plane_pieces.py` ran after the via fix, against
commit `91a0547`: T1S lengths as before, RMII slack within 0.002 ns, VBAT_PROT drops within 0.02 mV, the inner
planes' piece counts unchanged (`placement/2026-12-08-gnd-via-fix/checks/`). `prove_rules.py` was not run again.
