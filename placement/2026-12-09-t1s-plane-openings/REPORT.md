# Plane openings under the T1S line (2026-12-09)

**Landed on `node60.kicad_pcb` on 2026-12-09 (user: "Yes, land them")**, after a trial on a copy with the same result. Why: the board's own copper put about
7.9 pF across the T1S line where DEC-012 counted on 4.5 pF
(`reviews/2026-12-09-pre-order/t1s-line-capacitance/README.md`). User, 2026-12-09: "we could ground clear under
the capacitors", then "Yes, open the planes". The board before it is commit `b8698f0`'s.

## What `open_planes.py` draws

Sixteen rule areas named `T1S_OPEN_*` that keep zone fill out and forbid nothing else. No track, via or part
moves.

| Where | Layers | Shape |
|---|---|---|
| J903 and J912, pins 1 and 2 | In1 to In4 | circle 0.8 mm from the pad edge (r 1.9 mm). 1.0 mm would have taken the plane off a GND via beside J912 pin 2 |
| C511, C512 (top side) | In1 | each capacitor's two pads and the body between, plus 0.3 mm (2.4 × 4.7 mm) |
| K501 pads 2 to 7 and pad 2 of R516 to R519 (bottom side) | In4 | each pad plus 0.3 mm |

## Result on the board (zones refilled, the board's own rules; 3,959 vias as before)

- DRC: 0 errors, 0 unconnected, the 16 known silk warnings, parity 19 as before (`drc.json`).
- Planes: In1 −44 mm², In2 −24, In3 −24, In4 −61; every pour keeps its piece count
  (`checks/plane_pieces.txt`). No other net's via stands inside an opening, and no inner-layer track.
- Capacitance across the line, same estimate as before (`checks/line_c_end.txt`, `line_c_drop.txt`):

| | Before | After |
|---|---|---|
| Connector pins and vias | 3.9 pF | 1.2 pF |
| Tracks | 2.2 pF | 1.7 pF |
| SMD pads | 1.5 pF | 0.5 pF |
| **Board copper** (with 0.2 pF for the coupled runs) | **7.9 pF** | **3.6 pF** (3.7 in the drop state) |
| Node at data sheet maxima (parts 20.5 pF) | 28.4 pF | 24.1 pF, limit 25 pF |

The estimate's limits are as in the review (pins and vias ±50 %). GATE-NET-02 measures the real figure.

- Not re-run: the T1S length and RMII timing scripts and `prove_rules.py`; no track or rule changed.
- Not done here: the void under the choke FL501, a change of capacitor size (C511/C512 stay 1206). DEC-012 is at rev. D with the copper counted.

Picture: `pictures/planes_before_after.png` (In1 and In4 round the line, before and after).

## To repeat

`python3 open_planes.py BOARD OUT` with KiCad's Python, then
`placement/2026-11-13-kicad-happy-fixes/drc.sh OUT` to refill and judge.
