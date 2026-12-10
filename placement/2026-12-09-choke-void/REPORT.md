# Void under the common-mode choke FL501 (2026-12-09)

**Landed on `node60.kicad_pcb` on 2026-12-09 (user: "Yes, land it")**, on the board of commit `345de6f`, after a trial on a copy with the same result. Why: Microchip AN1718
section 2.0 item 6 asks for "an all-layer void underneath the CMC", DEC-012 and DEC-017 repeat it as a layout
rule, and the board had unbroken fill there on every layer
(`reviews/2026-12-09-pre-order/t1s-line-capacitance/README.md`).

## What `void_choke.py` does

- One rule area `T1S_VOID_FL501` on all six copper layers that keeps zone fill out and forbids nothing else:
  the choke's body plus 0.2 mm, x 153.5 to 156.5, y 42.625 to 46.325.
- Deletes the two GND vias inside it, at (154.5, 44.8) and (155.6, 44.8) (the user's of 2026-12-08, moved
  0.05 mm by Claude that day; the user agreed to their deletion): with the fills gone they would join nothing.

## What stays under the choke

- `T1S_WAKE_IN_MCU` on In2 along y 44.15, crossing the void from west to east (a static line; it was laid by
  hand on 2026-12-07). Moving it out means re-laying about 15 mm of it.
- The choke's own pads, the PHY pair's two B.Cu tracks into pads 1 and 2, and the two T1S vias in pads 3 and 4.

## Result on the board (zones refilled, the board's own rules)

- DRC: 0 errors, 0 unconnected, the 16 known silk warnings, parity 19 (`drc.json`).
- Fill removed: 7 to 10 mm² a layer. Every pour keeps its piece count except In2's ground flood, 38 to 39
  pieces: the `T1S_WAKE_IN_MCU` track now parts it at the void (`checks/plane_pieces.txt`).
- Board copper across the T1S line: 3.5 pF by the same estimate, 3.6 pF in the drop state (3.6 and 3.7 before; the choke's pads).
- Not re-run: T1S lengths, RMII timing, `prove_rules.py` (no track or rule changed).

What the void buys is not computed: Microchip gives the rule without a number, and it is about coupling round
the choke, not about capacitance.

Picture: `pictures/choke_before_after.png` (B.Cu, In1 and In2).
