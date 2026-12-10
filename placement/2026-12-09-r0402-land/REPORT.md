# The 0402 resistor footprint's new land on the board (2026-12-09)

The user's decision of 2026-12-09 ("Update the board"), after library pull request 56 (merge commit `c44546e`)
changed `DropOut_Resistor_SMD:R_0402_1005Metric`. That pull request added three 12.4 kΩ thin-film parts whose
bodies are outside the envelope the footprint was generated from (`reviews/2026-12-09-pre-order/r501/README.md`).

| | Before | After |
|---|---|---|
| Pad size | 0.59 × 0.60 mm | 0.59 × 0.64 mm |
| Pad centres | ±0.455 mm | ±0.465 mm |
| Courtyard | 1.80 × 0.90 mm | 1.82 × 0.94 mm |
| Fab outline | 1.00 × 0.50 mm | 1.00 × 0.525 mm |

## What was done

`build.sh`, on the board with R501 already changed and the library submodule at `c44546e`:

1. `update_r0402.py`: the 98 footprints of that name get the new pads, courtyard, fab outline and description, by
   a text edit of their blocks in the board file. Positions, rotations, nets, fields, the not-fitted flags and
   the reference text (the user's silkscreen) are untouched. Each track still ends where its pad's centre was,
   0.01 mm inside the new pad.
2. `moves.json`: six free GND vias (no track ends on any of them) move clear of the wider pads:

   | Via | To | Moved | Beside |
   |---|---|---|---|
   | (210.652, 56.864) | (210.652, 56.879) | 0.015 mm | R409 |
   | (150.811, 43.627) | (150.796, 43.627) | 0.015 mm | R523 |
   | (206.457, 61.580) | (206.457, 61.590) | 0.010 mm | R413 |
   | (149.361, 33.467) | (149.346, 33.467) | 0.015 mm | R527 |
   | (207.457, 61.580) | (207.457, 61.590) | 0.010 mm | R410 |
   | (204.307, 61.580) | (204.307, 61.590) | 0.010 mm | R415 |

   Spots from `placement/2026-12-08-gnd-via-fix/find_spots.py` (`ONLY=x,y STEP=0.005 RMAX=0.4`), which keeps the
   board's clearance, hole and T1S rules with a 0.005 mm margin.
3. Zones refilled, DRC with schematic parity.

## Result

- Before the via moves, with the footprints updated: 6 clearance errors (those six vias, under the 0.15 mm rule).
- After (`drc.json`): 0 errors, 0 unconnected, the 16 known silkscreen warnings, parity the 19 known field
  warnings, and no "footprint doesn't match library" warning, so the board's 98 footprints equal the library's.
- No courtyard overlaps. 3,928 vias, as before. Every zone keeps its piece count; the B.Cu GND pour loses
  11 mm² to the wider pads' clearances, and no battery or output pour changes by more than 0.04 mm².
- No track changed, so the T1S lengths and the RMII timing are as they were; those scripts and `prove_rules.py`
  were not re-run.
