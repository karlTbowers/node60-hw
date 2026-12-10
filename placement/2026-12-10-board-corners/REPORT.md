# Board corners rounded to R5 (2026-12-10)

User: "round or chamfer the board corners". The radius is Claude's figure.

**Why.** The enclosure's tub is machined from solid, and its cavity's two front corners are 37.7 mm
deep. JLCCNC's rule for an inside corner (depth / 10 + 0.5) asks R4.3 there. The board's square
corner sat 0.85 and 0.50 mm from the two walls, so the largest cavity radius that cleared it was
R2.27. A relief drilled into the corner would have cut the gasket's seat or an output connector's
seal face.

**What changed** (`round_corners.py`, then `kicad-cli pcb drc --refill-zones --save-board`):

- The outline is still one Edge.Cuts rectangle, (40, 30) to (270, 140), now with a 5 mm corner
  radius. It plots as arcs in the Edge.Cuts Gerber.
- One via moved: the GND ring's via at the north-west corner, (41.000, 31.000) to (42.172, 32.172),
  1 mm inside the new arc. It was the only copper item the new edge reached; no pad, track or
  footprint is within 2.5 mm of any corner arc.
- Zones refilled.
- `scripts/place_connectors.py` draws the outline with the same radius (`CORNER_R`), so a later
  placement run keeps it.

**Checks.** DRC with the board's rules: 0 errors, 0 unconnected, the 16 known silkscreen warnings
(`drc.json`); schematic parity: the 19 known field warnings. `node60.kicad_pro` unchanged.

**The case.** The tub's two front cavity corners are R4.5 (`cavity_r` in `mechanical/params.py`).
With the rounded board the nearest the board comes to the tub is still the 0.50 mm front gap; the
corners are no tighter (`mechanical/joint-study/check_fit.py`, board in place and on the way in).

Not done: the docs' hero renders were not re-run.

**Zone fills saved again (2026-12-10, CI on pull request 83).** The board as first committed carried
saved fills that overlapped the VDDAU_AON feed to C312 on F.Cu (three clearance errors in CI's DRC,
which does not refill); with a refill there were none. Refilled and saved with
`kicad-cli pcb drc --refill-zones --save-board`; DRC without a refill, as CI runs it, 0 errors.

