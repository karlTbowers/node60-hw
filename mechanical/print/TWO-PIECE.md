# Printing two-piece cases 1 and 5 (2026-12-16)

Full-size prints of the two cases the user narrowed the choice to, the sliding cover (1) and the wedge with an O-ring (5), to
feel how each goes together over a real cord. **A print shows handling, not sealing:** its surfaces leak whatever the O-ring
does.

```
freecadcmd mechanical/print/make_two_piece.py     # after make_print.py: STLs in print/two-piece/, checked against the board
python3 mechanical/print/projects.py              # Bambu Studio projects from them, each sliced once as a check
```

| Open in Bambu Studio | On the plate | Time | PLA |
|---|---|---|---|
| `case1-tub.3mf` (with the two strips) | on its front wall | 7 h 42 min | 273 g |
| `case1-cover.3mf` | on its north wall | 7 h 45 min | 254 g |
| `case5-tub.3mf` | on its front wall | 8 h 0 min | 280 g |
| `case5-cover.3mf` | on its north wall | 7 h 55 min | 253 g |
| `../stl/board.3mf` (green; one board fits both) | bottom down | 6 h 9 min | 165 g |

Times and weights are Bambu Studio 02.09.02.65's own, for the H2D with 0.4 mm nozzle and Bambu PLA Basic: 31 hours and 1.06 kg
for both cases without the board, a little more than one 1 kg spool. The board is the green one of the three-piece fit model (`stl/board.stl`);
it fits both, so it need not be printed again.

**The projects are ready to slice:** printer, black PLA, this folder's process preset, textured PEI plate. Check the plate
type, slice, print. They were sliced from the command line, not opened in the app's window.

## Why they stand up

Standing, the faces the O-ring lies on and presses against print as smooth upright walls. Lying down, the wedge's slopes
would be steps 0.2 mm high and both covers' seats would sit on supports; a cover lying flat also takes 3 to 6 hours more
and two to three times the support. In the sliced files no support touches a groove, and each cover carries a blocker that keeps
the supports' feet off its seats. A thin trunk may run up through a lower screw hole of a cover's north wall: push it out.

## What differs from the designs

- The connectors' flange-screw holes are Ø5.2 in the tubs and Ø6.2 in the covers (3.94 and 4.06 in the designs): the printed
  connectors' seal has a rigid lip round each that a real one has not.
- **Case 5's cover has 0.3 mm taken off the faces over the slopes** (`PLAY`). Without it a print would not close at the north:
  0.1 mm too high on the slope holds the cover 0.6 mm off (measured on the models). With it the north wall closes first and
  the top screws pull the cover down.

## What else to have

- O-ring cord 1.78 mm (1.8 will do), 75 cm for each case, its ends glued with superglue. The loops are 729 and 720 mm long.
- A little grease on the cord.
- M4 countersunk screws. North wall, both cases: 9 of M4 x 18. Top, case 1: 15 of M4 x 10. Top, case 5: M4 x 8 for the seven at
  the front and the ones at y 47 and 84, M4 x 14 at y 20, M4 x 12 at y 102. A few at the corners are enough for a trial.

## The trial

**Case 1.** Board in, cord in its groove. Lay a strip on each side wall's level top, outside the cord, its wide edge sticking
out. Lower the cover about 13 mm north of home, slide it home on the strips, start the north screws, pull the strips out
sideways, then the top screws.

**Case 5.** Board in, cord in its groove. Lower the cover about 13 mm north of home, slide it home, north screws, top screws.

Then take each cover off again and look:

1. Is the cord still in its groove? Case 1: along the floor at the north end. Case 5: along the front.
2. Is it nicked or rolled anywhere, above all at the rounds over the north edge?
3. How often did it go wrong in five tries, and did you notice when it did?
