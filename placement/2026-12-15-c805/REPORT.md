# C805 out of the east side block's path (2026-12-15)

The user asked for it ("You move it"). The tub's two side blocks are 23 mm wide from each side wall and start at
enclosure y 27.5 (user's outline, 2026-12-14). As the board slides 15.1 mm south into the case, the underside parts
in the south-east strip pass over the east block, which starts at page x 247.85. C805 is 100 nF from OUT6 to GND
at J909 and was at page (248.55, 120.55), editor (208.55, 19.45). It hit the block 4.25 mm into the slide. The
user had moved C606, the same part at J904, but C805 had not moved on the saved board.

## Change (`move_c805.py`)

- **C805 position:** 3.45 mm west, to page (245.1, 120.55), editor (205.1, 19.45), still on B.Cu at 0°.
  - Courtyard: page x 243.55 to 246.64, inside the limit of 246.85.
  - Body: 1.95 mm from the block.
- **Pad 1 (OUT6):** at x 244.35, on the B.Cu OUT6 pour beside J909 pin 1.
- **Pad 2 (GND):** at x 245.85. It has a GND via in the pad (0.45/0.25 mm, filled and capped like every via on the
  board) to the inner GND planes. It replaces the OUT6 field via at (245.55, 120.5), which the pad would have
  covered.
- **Zones:** refilled.
- **Left in place:** the old pad's GND via at (249.3, 120.55) stays as a stitching via in the GND pour.
- **Unchanged:** no track moved, and the silkscreen is untouched (C805's reference is hidden).

## Checks

| Check | Before | After |
|---|---|---|
| DRC (`drc.sh`, all severities) | 0 errors, 0 unconnected, 16 silk-edge warnings, parity 19 | the same |
| OUT6 U801 to J909, outer layers, 85 °C (`measure_paths.sh`) | 0.848 mΩ | 0.854 mΩ |
| Every other supply path and the VBAT_PROT drops | | unchanged |
| Slide over the side blocks (reference tub, 0.25 mm steps over 15.1 mm) | C805 hits at 4.25 mm | nothing hits; the corner pin tails pass at 0.96 mm, C805 further off |

`prove_rules.py` was not re-run: no rule and no rule area changed.

## After merging main (2026-12-15)

Main had gained the other session's re-route of the east-edge In2 bundle round MH904 (`placement/2026-12-15-east-in2/`),
on a board with C805 still in its old place. The merge takes main's board and runs `move_c805.py` on it again.
On the merged board, DRC gives 0 errors, 0 unconnected, the 16 silk-edge warnings and parity 19. Every footprint is
where it is on the board imported into Fusion as `node60-board` version 5, so that import still holds.
Supply paths on the merged board (`measure_paths.sh`): OUT6 U801 to J909 0.854 mΩ (main 0.848), every other path as on main.
