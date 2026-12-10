# Trial: a bead position on the PHY's VDDA (2026-12-09)

Board-only trial on a copy (`trial.py`); `node60.kicad_pcb` and the schematic are not changed. Why: Microchip
recommends the option of ferrite beads on a prototype (DS60001573K section 6.4;
`reviews/2026-12-09-pre-order/minor-items/README.md`). User: "Yes, try it".

## Where it can go

- Not on the top side: J903's and J912's courtyards cover it north of y 43.9, and south of that is the T1S
  trunk's corridor.
- Not beside pin 29 on the bottom: no free spot for a part or for a new plane via within 5 mm.
- One free 0402 spot on the bottom, 6 mm east of the pin at (163.9, 43.3), with room for two vias beside it.

## What the trial builds

- Island net (called `VDDA_PHY` here): U501 pin 29, C506 (10 nF), C507 (100 nF), the pin's B.Cu tracks and the
  two vias in the capacitors' pads, which stop being plane vias; a 1 mm B.Cu link joins the two pads.
- The island runs 6.3 mm on F.Cu (0.3 mm, along y 42.25, under J903's body) to a via at (163.0, 43.3), then to
  the 0402 on the bottom; its other pad goes to a new 3V3_MAIN via at (164.95, 43.3).
- C508 (10 µF) stays on the plane, the supply side of the position: its pad cannot be joined to the island on
  the bottom (C506's and C507's ground pads are in the way) and its via stands in the trunk's corridor on top.

## Result on the copy (zones refilled, the board's own rules)

- DRC: 0 errors, 0 unconnected; two new silk warnings from the new part's reference text (it would be hidden);
  parity reports the trial's net and part, as expected without a schematic change (`drc.json`).
- Every pour keeps its piece count; In3 loses 1.3 mm².

## What it costs

- Today pin 29 is fed through a via 1.7 mm from the pin, with 10 nF, 100 nF and 10 µF around it. In the trial
  its supply comes through 6.3 mm of track, two vias and the 0402: a few nanohenries in series even with
  0 Ω fitted, and only 110 nF on the pin's side of it.
- Microchip asks for the 10 µF on the device side of a bead (a bead with only small capacitors behind it can
  resonate). The trial cannot give that, so fitting a real bead here would need a larger capacitor in C507's
  place (same 0402 pads; 1 µF or 2.2 µF, not chosen) and a check on the bench.
- Not covered: VDDP (pins 8 and 18), which stays on the plane.

**Outcome (user, 2026-12-09: "Yes, leave it"): not landed.** The supply stays as it is.

To land it later: one more 0402 on the T1S sheet (0 Ω AC0402JR-070RL fitted), the new net, and this layout.
