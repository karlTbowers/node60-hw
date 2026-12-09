# After the fixes of 2026-12-08: DRC, ERC, rule proofs and kicad-happy on KiCad 10.0.8

Asked by the user: close what `reviews/2026-12-08-kicad-happy/` left open, after updating KiCad to 10.0.8. The
board is commit `4aee666`'s (the eight GND vias fixed, U501's pad with nine vias again); the schematic has the
label fix below.

| Check | Result |
|---|---|
| KiCad DRC 10.0.8, zones refilled, every track error reported | 0 errors, 0 unconnected, the 16 silk warnings (edge connectors' outlines), parity: the 19 known `ki_fp_filters` lines |
| KiCad ERC 10.0.8, every severity | 0 errors, 0 warnings; one excluded item (U501 pin 11, TXER on GND as the data sheet asks) |
| `prove_rules.py` | 41 of 41 on 10.0.7 and again on 10.0.8 |
| `analyze_schematic.py` | 130: 4 warning, 126 info (unchanged) |
| `analyze_pcb.py --full --proximity --schematic` | 769: 9 error, 590 warning, 170 info; **TV-001 for U501 now "adequate (9/9 min)"** |
| `cross_analysis.py` | 1 warning (JP401 has no footprint, expected) |
| `analyze_emc.py`, CISPR 25, automotive | 65: 1 error, 23 warning, 41 info; score 56.5 (unchanged; the lines are explained in the report before the fixes) |
| `analyze_thermal.py`, 85 °C | skipped by the tool (no structured datasheet extractions) |
| `simulate_subcircuits.py` (ngspice) | 49 benches: 43 pass, 3 info, 3 skipped, 0 fail |

## The five ERC warnings

All five were the same thing on the power-entry sheet: a wire carrying a net label and running on past the label
to a free end ("unconnected wire endpoint", a warning since the sheet was last drawn; KiCad 10.0.7 and 10.0.8
both report it). Four labels moved to their wire's free end with the text turned so it sits over the same wire
(`RS_SENSE_P` and `RS_SENSE_N` at R201's sense pins, `DGATE`, `HGATE`). The fifth, `RS_SENSE_P` at R209, kept its
place and lost its 10 mm stub wire and the junction that only the stub needed, since the label is longer than
the stub and would have run into the junction. The netlist is identical before and after (336 nets, 1,076
nodes); the sheet was rendered and looked at. The out-of-date ERC exclusion for U501 pin 32 (WAKE_IN, no longer
on GND since DEC-031) is removed from `node60.kicad_pro`, and the remaining one names TXER only.

## Not run

The deep per-IC datasheet pass, structured datasheet extraction, the lifecycle audit and Gerber analysis, as
before.
