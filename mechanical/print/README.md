# Fit model on the H2D (2026-12-15)

The two-piece cases 1 and 5 have print files of their own since 2026-12-16: [TWO-PIECE.md](TWO-PIECE.md).

A full-size fit model of the case and the board, printed at home on the user's Bambu Lab H2D. The case is in black
PLA and the board with its connectors in green PLA, using the 0.4 mm nozzle. The user decided: the board model
carries its top side only, screws self-tap into the PLA, the parts go straight to full size with no test coupons,
and no printer MCP is used for now.

```
freecadcmd mechanical/print/make_print.py    # after build.py and board_step.py: STLs in mechanical/print/stl/
freecadcmd mechanical/print/print_fit.py     # the printed board against the case: in place, slide, panel
```

| File | Colour | On the plate | Size, mm | Supports |
|---|---|---|---|---|
| `tub.stl` | black | floor down | 253.7 × 119.8 × 45.7 | in the six front-wall cutouts only |
| `northpanel.stl` | black | on its outer (north) face | 253.7 × 45.7 × 18.9 | none expected |
| `lid.stl` | black | right side up | 253.7 × 138.7 × 28.5 | under the low plate (the receptacle pads and the lip both hang 4 mm below it), inside the band and the hood |
| `board.stl` | green | bottom down | 230.0 × 138.7 × 30.5 | under the connector shrouds past the board's front and north edges |

**The board has a ready Bambu Studio project too** (2026-12-16), `stl/board.3mf`, made and test-sliced by
`python3 mechanical/print/projects.py board`: H2D, 0.4 mm nozzle, green Bambu PLA Basic, the preset below, textured
PEI plate; 6 h 7 min and 164 g, 10 g of it support. Its support stands under the shrouds and between the connectors
and the board, none in the four mounting holes or on the busbars. Trim the brim flush: the board has 0.85 mm
each side in the tub. Run it again when `board.stl` changes.
**Remade on 2026-12-16 after Bambu Studio showed two warnings on the first one:** 108 non-manifold edges (slivers at the
output connectors' flange-screw lips, where the seals were trimmed) and six overhangs without support (each output
connector's base, 0.2 mm past the board's front edge). Seven small parts also floated 0.09 to 0.24 mm above the board,
which nothing had reported. `make_print.py` now refuses to write a mesh that is not closed or a board in more than one
piece, and `projects.py` prints the slicer's own warnings.

Each piece is one print on its own plate. The H2D takes 325 × 320 mm with one nozzle, so every piece fits.

## Suggested settings (Bambu Studio, 0.4 mm nozzle, PLA)

**The preset:** `Node60 fit model 0.20mm @BBL H2D.json` in this folder holds the settings below. It is a
process preset built on Bambu's "0.20mm Standard @BBL H2D" (0.4 mm nozzle), so everything else comes from
Bambu's own profile. In Bambu Studio choose **File > Import > Import Configs...**, pick the file, then select
"Node60 fit model 0.20mm @BBL H2D" under Process with the H2D 0.4 mm nozzle printer and your PLA filament. Its
supports are on for every part: turn them off for the north panel, and block any the slicer puts in the gasket
groove or the screw holes.

- **Layers:** 0.20 mm.
- **Walls:** 4. Around a 3.3 mm hole that is about 1.8 mm of solid PLA for a screw to cut into.
- **Top and bottom shells:** 5 layers. **Infill:** 15 %, gyroid.
- **Supports:** tree (auto), applied where the table says. Paint the supports by hand if the slicer adds them to the gasket groove or the screw holes.
- **Brim:** about 5 mm on the tub and the lid. Their long, flat floors can lift at the corners.
- **Elephant-foot compensation:** on. The tub's floor and the board's bottom sit on mating faces.

A 0.2 mm nozzle is not needed. The smallest features that matter are 2.5 to 3.3 mm holes, the 2.65 mm gasket
groove and 2.5 mm risers, all well within a 0.4 mm nozzle. A 0.2 mm nozzle would take several times longer and
would not make the fit any more accurate.

## What the model changes from the design

- **Case:** the Fusion bodies exactly as exported. The tapped holes are at drill size: M4 3.3 mm and the board's
  M3 2.5 mm, for screws driven straight in.
- **Board:**
  - A 230 × 110 × 1.93 mm slab with R5 corners and the four Ø3.2 holes, carrying every top-side part from KiCad's
    STEP that stands 1 mm or more above the board.
  - Each connector's seal, with its lips round the flange screws, is cut 0.3 mm short of its wall. In the model the seals reach about 1 mm into the wall,
    and a printed seal does not compress.
  - The gap under each part is filled (0.08 mm under a busbar, 0.24 mm under C207), and the output connectors stand
    solid on the board.
  - J401 and J402 are left out: shipping boards don't carry them (`scripts/bench_only_parts.txt`).
  - Nothing under the board: the underside's clearances are checked in CAD (`check_fit.py`, `board_contact.py`).
- **Not modelled:** the SurLok receptacles in the lid, cables and plugs.

## What to check on the bench

1. **Board into the tub:** lower it about 15 mm north of its place and slide it south until the shrouds come
   through the front-wall cutouts. It then rests on the ledge and the side blocks. The holes should line up with
   the M3 holes in the blocks.
2. **North panel:** slide it on over the T1S shrouds. It should meet the tub's end face flat at the joint.
3. **Lid:** drop it on. It should clear the connectors (1.6 mm above the outputs, 1.0 mm above the T1S), the
   busbars.
4. **Measure with calipers:**
   - cavity inside width 231.7 mm against the board's 230.0;
   - board depth 110.0;
   - output connector pitch 37.3;
   - hole pattern 210 × 70.

   PLA shrinks by up to a few tenths of a percent, about 0.5 to 1 mm over 250 mm, which is the same size as the
   0.85 mm side gap. If the board binds, compare the measurements before changing the design.

Screws: M4 countersunk 90° for the lid and the panel, and M3 for the board. For a fit model, a few at the corners
are enough. Panel screws pass through 18.9 mm of panel before their 5 mm of thread.
