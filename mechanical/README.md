# Node60 enclosure: mechanical CAD

The enclosure is modelled in **Autodesk Fusion** (user, 2026-12-11: "Replace FreeCAD"; FreeCAD from 2026-12-09
to 2026-12-11), as the design `node60-enclosure` in the Fusion project "Default Project", folder `Node60`, with a
copy in this repo as `node60-enclosure.f3d`. Every dimension that depends on the board comes from the placement
scripts, never typed in.

Status (2026-12-12): **tub, north panel and lid are modelled, with the joint the user chose** (walls
8 mm thicker outward, the front and north walls flush with their connectors' ends, floor 8 mm, a
locating lip, M4 screws, sloped shoulders where the lid's seat changes level; outside
253.7 × 138.7 × 49.7 mm, 688 cm³ of aluminium, about 1.9 kg), **and the lid's gasket groove** (see
"The gasket").
Nothing here is ready to print or machine: see "What is not designed yet".

**Moved from FreeCAD to Fusion on 2026-12-11.** `fusion/model.py` is a port of the FreeCAD script, feature for
feature under the same names; the Fusion bodies match the reference solids with no unshared volume (as the
FreeCAD bodies did), and the drawings and the site's 3D page were drawn again from Fusion's exports with the same
measurements. The FreeCAD file and script are in git history (last at `c84894f`: `mechanical/node60-enclosure.FCStd`,
`mechanical/freecad/model.py`). FreeCAD stays installed as a headless geometry kernel: the reference check, the
drawings (TechDraw), the web meshes and the fit checks read Fusion's STEP files with it. The drawings stay
with `drawing.py`, which measures and dimensions the exported bodies by script; they were not redrawn in
Fusion's own drawing workspace.

## How it fits together

```
scripts/place_connectors.py, scripts/enclosure_geometry.py     the source of every position (unchanged)
        |
mechanical/params.py            -> build/params.json           95 named lengths, enclosure frame, mm; the
        |                                                      joint's own numbers are its JOINT table
mechanical/build.py             -> the Fusion design           writes its user parameters, nothing else, through
        |   (fusion/model.py, sent by fusion/bridge.py         Fusion's local MCP server; saves a new version
        |    to Fusion's MCP server)                           only when a value changed
        |                       -> build/{tub,northpanel,lid}.step
        |                       -> build/holes.json            the tapped holes' threads, depths and centres, from
        |                                                      the hole features (a STEP file has no threads)
        |                       -> node60-enclosure.f3d (+ .f3d.json: the design's version it holds; committed)
mechanical/build.py --board     -> node60-board (Fusion)       the production board (board_step.py's STEP, every
        |   (fusion/board.py)                                  part's model, no J402) as its own direct design,
        |                                                      moved into the enclosure frame; linked into
        |                                                      node60-enclosure at its latest version, grounded;
        |                                                      then every board body against the case
mechanical/checks/against_reference.py (freecadcmd)            each body against the same piece built from boxes,
        |                                                      cylinders and prisms (joint-study/joint.py and
        |                                                      seal.py); no unshared volume is allowed
mechanical/board_step.py        -> build/joint/board.step      the board with its part models, as a production
        |                                                      board: without scripts/bench_only_parts.txt (J402)
mechanical/checks/gasket.py (freecadcmd)                       the groove as the cord sees it: gland depth round the
        |                                                      whole loop, the lid on the wall tops, the loop's length
mechanical/joint-study/check_fit.py                            the pieces against the board and every part's
                                                               3D model, in place and on the way in
mechanical/drawing.py           -> docs/src/drawings/case/     dimensioned views and sections of the case, drawn and
                                                               measured on the exported bodies; committed (the docs
                                                               build has neither Fusion nor FreeCAD)
mechanical/export_web.py        -> docs/public/models/         meshes and facts for the site's 3D pages of the
                                                               current case and the five two-piece ones (docs/src/
                                                               mockups/node60-case.html); committed, for the same reason
```

```bash
python3 mechanical/build.py --board          # after a board change: the board design, the link, the fit check
python3 mechanical/build.py                  # after a placement change: parameters, model, STEP, check
python3 mechanical/tests/test_hand_edit.py   # do hand-made features survive a parameter change?
python3 mechanical/build.py --scratch rim=10 --step-dir mechanical/build/x   # a what-if in a new, unsaved design
python3 mechanical/build.py --rebuild REV "why"   # only on the user's word, for a change beyond parameters
python3 mechanical/build.py --save-as NAME     # a design of its own beside node60-enclosure, to try things in by hand
freecadcmd mechanical/checks/gasket.py       # after a build: the groove round the whole loop
```

## Two pieces instead of three: five designs (2026-12-16)

Built on the user's word, three with an O-ring and two with silicone, none chosen: `two-piece/README.md`. The three-piece case below is unchanged.

## The locating lip (2026-12-15)

The user asked for the lip's inside corners to be filleted, whether it should be taller so it aligns the lid
with the O-ring already in the tub, and then for it to be "slightly thicker to help with machining". Their
answer to the options: "Fillet + gap + lead-in + 4 mm". The figures are Claude's.

- **Gap, 0.2 mm each side (`lip_gap`):** the lip's outside faces were exactly on the cavity's walls (line to
  line), so a machined lid could bind and a printed one would not go in. 0.2 mm is less than an M4 screw's
  0.25 mm of play in its 4.5 mm clearance hole, so the lip locates the lid, not the screws. Its outside corners
  are R4.3 (`cavity_r - lip_gap`), about the cavity's corner centres.
- **Height, 4 mm (`lip_h`, 2.5 before):** the cord stands 0.46 mm proud of the wall top (0.59 at the worst
  tolerances: 1.86 mm cord in a 1.27 mm groove), which lifts the lid 0.65 to 0.83 mm on the 45° side slopes
  and 0.92 to 1.18 mm on the 60° hood slopes before it is squeezed. At 2.5 mm the lip was 1.3 to 2.0 mm into the
  cavity when the lid first touched the cord; at 4 mm, 2.8 to 3.4 mm. Its bottom (z 16.2, level with the
  receptacle pads' bottoms) is 4.9 mm above the board; under its footprint, within 2.7 mm of the board's west,
  east and north edges outside the hood, the top side has only the fiducials.
- **Thickness, 3 mm (`lip_t`, 2 before):** 4 mm tall on 3 mm.
- **Inside corners R3 (`inside_r`, `LipInsideRadius`):** the 6 mm cutter that mills the lid's underside inside
  the lip. Keeping the lip 3 mm thick round the corners would have left R1.3 there, so it is 3.7 mm across them.
- **Lead-in, 0.5 × 45° (`lip_chamfer`, `LipLeadIn`)** on the lip's bottom outside edge, round both corners.
- **Checked:** Fusion against `joint-study/seal.py`'s reference (its `lip_corners()`), 0 mm³ beyond the rounds
  and chamfers; measured on the STEP, the lip is 0.20 mm from the tub and the panel above the lead-in.

## Two side blocks in place of the four posts (2026-12-14)

The user asked for "2 larger solid structures" along the side walls in place of the four posts: less to machine out
of the tub and the north panel, more face where the two meet, and less air inside the case against moisture. Each
block is solid from the floor to the board's underside along its side wall (`SideBlocks` in the tub,
`SideBlocksNorth` in the panel, which holds the last `panel_inset` of each, so the joint face at y 108 gains both
blocks' sections):

- **The user's outline (2026-12-14):** `block_w` 23.0 mm from the side wall's inside face and, until the S-curve below,
  a south face at y 27.5, measured off the user's sketch (until then 29.8 mm and y 39.6, Claude's figures, with MH902 and MH904 each in a
  tongue south of its block). All four mounting holes are now inside the blocks. Inside corners R1.5 (`block_r`).
- **What it took:** nothing on a net sits under the outline with the board in place; everything in the way came
  from the 15.1 mm slide (`slide`). C606 (OUT1) and C805 (OUT6) swept over it, so the user moved them on the
  board. The #4-20 thread-forming screws that Amphenol recommends from the solder side into each output header's
  three bosses would have swept through both blocks (and sat a head on one heat pad per header): **left out**
  (user, 2026-12-14: "Leave them out"), so the footprints' 3.43 mm holes stay empty. Screws from the top through
  the headers into the tub were looked at and not taken (the middle boss is under the housing, the outer ears
  take M2.5 at most and would put plastic in the clamp, and the tub would press on output copper 0.2 mm from the
  holes). Each header is held by its soldered pins and, once designed, its flange screws (#6-19 through the front
  wall into its flange).
- **The south end, one S-curve (2026-12-15):** the user drew it on a picture of the model ("simplify this shape a
  little bit and smooth out the corners"; both sides). Each block now ends in a curve with no corner, drawn by
  `Sk.scurve`: down the block's inner face (x 26, mirrored on the east) to `block_top` y 49.0, a convex arc
  (R24.5, which follows from the rest), then a concave arc of `block_fillet` R5 tangent to it, ending vertical
  on the ledge's inside face (x 5.85) at `block_foot` y 21.0. The sketch holds the arcs by their tangency, so
  changing any of the three parameters keeps the S (tried in a scratch design). The numbers are Claude's, near
  the user's sketch (about y 45.6 to 23.4), chosen so that the M3 thread at MH902 and MH904 keeps 3.2 mm of
  metal to the curve (4.69 mm from the hole's centre) and the pin tails of J904 pin 1 and J909 pin 2 (Ø1.58)
  pass south of it on the slide: 1.13 mm at the closest, swept in 0.25 mm steps. **The pin-tail slots of
  2026-12-14 are gone** (`TailSlots`, `tail_slot_w`, `tail_slot_d`, `block_y0`). The concave R5 takes a cutter up
  to 10 mm.
- **C805 moved** (2026-12-15, `placement/2026-12-15-c805/`): it hit the east block 4.25 mm into the slide; now
  3.45 mm west on the OUT6 pour. Swept in 0.25 mm steps over the 15.1 mm slide against the reference tub,
  nothing touches either block. Built as `node60-board` version 5 and `node60-enclosure` version 23; the
  S-curves are version 24, and 25 drops the slots' parameters. The user then moved C805 by hand (commit
  `a41ef10`) to page (243.9, 118.09), turned 90°: 2.44 mm from the tub in place and over the whole slide.
  Imported as `node60-board` version 6, linked into `node60-enclosure` version 27; Fusion's fit check finds the
  eight connector seals only.
- **The heat pads** keep 1.0 mm from the output connectors' through-hole pads (user: their pins go through the
  board, "we should not be pressing on them"): `hpw_y1` 16.5 -> 15.85, `hpe_x1` 17.05 -> 15.95.
- **Contact:** where the board sits, the blocks press no copper on a net; they cover the two bottom fiducials
  FID904 and FID905 (no net, needed only for assembly). On the way in, TP404 and TP802 pass over them, which the
  user does not mind (the board is not powered then); TP605, TP705 and TP805 lie under the
  heat pads' thermal pads, which do not conduct (user: fine).

## Test points and exposed copper under the board (2026-12-14)

The user asked for the test points to be modelled, to be sure the posts do not sit on a test point's exposed copper.
kicad-cli's STEP has no pads and the 1 mm test pads have no 3D model, so they did not show at all.

- **`exposed_copper.py`** (KiCad's own Python, for pcbnew) writes `build/joint/exposed_bottom.json`: every plated
  pad open in B.Mask, as its mask opening in the enclosure frame (980 on the board of `540c589`, 73 of them test
  points), and the top's five test points.
- **`testpoints_step.py`** (freecadcmd) makes each test point a 0.05 mm copper body named by its reference;
  `build.py --board` imports them into `node60-board` as the component `TestPoints` (version 4: 473 bodies).
- **`checks/board_contact.py`** (freecadcmd, after `build.py` and `build.py --board`) compares every opening with
  the tub's faces that meet the board: the posts and the ledge at its underside, the heat pads through their
  thermal pads 0.5 mm below it; in place, and over the 15.1 mm slide in for the posts and the ledge, which the
  board rests on as it slides.

Result on `540c589`'s board with the four posts: **no post or ledge sat on a test point.** Found, and settled by
the user the same day (see "Two side blocks"):
- **TP605, TP705, TP805** (OUT2, OUT4, OUT6) lie inside the heat pads beside the output switches, under the
  thermal pad.
- **J904 pin 1 (OUT1) and J909 pin 2 (GND)**: their through-hole pads pass over the posts at MH902 and MH904 as
  the board slides in (the pins themselves clear by about 0.5 mm).
- The output connectors' pads touch the heat pads' outlines (J905 pin 1, J907 pin 1, J909 pin 1 at 0.000 mm).

## Board posts at the four mounting holes (2026-12-14)

The board's holes moved to a 200 × 70 mm rectangle and became four (see "The board in the assembly"); the tub's
posts follow, one under each (`MOUNTS` in `fusion/model.py` and `joint-study/seal.py`; `SUPPORTED` in
`params.py` reads their places from the board). They were Ø7 (the holes keep copper out of a 7.4 mm circle):
at the new places the posts at MH902 and MH904 touched pin tails of J904 and J909, which hang about 1 mm under the
board, as the board slides 15.1 mm south onto its place (0.00 mm; 0.26 mm at Ø6). They are **Ø5.5** now
(`standoff_d`, Claude's figure), about 0.5 mm clear, with 1.5 mm of wall round the M3 drill (Ø2.5); the posts at
MH901 and MH903 have 17 mm of room. `check_fit.py`: the board's slide clear at every step. The drawing's lid-off
sheet gives the posts their own callout and centres (`drawing.py`'s `POSTS`); until then their M3 threads were
counted with the lid screws'.

## The north panel's joint: one flat face (2026-12-14)

The user saw that the north panel's corner fills (`CornerFill`, R4.5, from 2026-12-12) were not something a shop
could make well: each fill sat on the tub's floor and against the tub's side wall and thinned to a feather edge
where its arc met the wall, so the panel and the tub met on a curve. The user asked for the curve to move into
the panel so the two meet on flat faces only, and chose to move the whole joint plane south ("Whole plane south")
over moving only the side walls' ends (an L-shaped joint with the floor left on the tub).

- **The joint:** the tub's floor and both side walls end in one flat face at y 108 (enclosure frame),
  `panel_inset` = 6 mm south of the cavity's north face (y 114, which stays where it was). The panel starts there:
  its plate, from the bottom to the low seat, now reaches 18.9 mm deep at the floor and the side walls, with the
  cavity's north end pocketed out of it (`PanelCavity`), so it is a shallow tray: a 6 mm strip of floor and two
  wall stubs ahead of the 12.9 mm plate. The corner fills stay, now joined to the panel's own wall stubs and floor:
  each arc's tangent point (y 109.5) is 1.5 mm inside the panel, and the two corners are machined in one piece
  with an end mill of 9 mm or less. 6 mm is Claude's figure: the arc and the groove's corner need more than
  4.5 mm, and the tub's posts at MH901/MH903 (y 103.5, Ø5.5) end at y 106.25.
- **The gasket groove** crosses the joint on each side wall's straight run, at right angles, 1.5 mm before its
  corner arc. The panel cuts that 1.5 mm and the two corner arcs (`GrooveSidesNorth`, `GrooveCorners`); the tub
  no longer cuts any of the corners. The groove itself is unchanged: `checks/gasket.py` finds 1.3200 mm gland depth
  at all 1,382 points, the loop 728.6 mm as before.
- **Screws:** the nine panel screws thread into the tub's new end face (`PanelThreads` at y 108, 6 mm deep as
  before) through 18.9 mm of panel instead of 12.9 (clearance holes from the joint face), so each screw is 6 mm
  longer: at most 23.9 mm under a flat head to stay inside the 5 mm of thread (the screws are not chosen yet). The lid screws are where they were; the north-corner ones are in the panel as before.
- **Under the board:** the tub's ledge (the side rails under the board's edges) ends at the joint; the panel's
  ledge (`LedgeNorth`, `LedgeNorthInside`) now stands on the panel's own floor and carries the rails' last 6 mm
  round the board's north corners (R3, ledge_w under the board's R5 edge). `ledge_gap` and `ledge_lift`
  (the rails' gap to the old fills and the old ledge's lift over the tub's floor) are gone.
- **Checked:** the Fusion bodies match the reference (`joint-study/seal.py`, whose `joint.tub()` and `panel()`
  take the joint's y) with 0 mm³ unshared beyond the 0.5 mm outer chamfers; the tub and the panel touch only in
  the plane y 108; the panel goes on clear of the board at every step (`check_fit.py`); the connectors'
  clearances are as before. The seal between the panel and the tub is still not designed; the flat joint face is
  where it will go.

## The lid's outside (2026-12-12)

The user asked for the lid's top to have "smooth curves just like you just made the wall slopes", then pointed
at the places where the new rounds met the 2 mm chamfers and the hips ("make these areas look better and
smoother", "also that area"). The lid's outside is now rounded by one Fusion fillet, `TopRounds`, the last
feature of the lid:

- **R7** (`lid_knee_r`, the wall's radius) on each slope's upper edge and its foot, on the lid's top;
- **R4** (`top_round_r`) on the band's and the hood's top edges (the 2 mm chamfers are gone), the hood's two
  outer corners, the edges where each block's cone meets the band's riser or the hood's side, and the feet of
  the band and the hood on the low lid. 4 mm is the largest Fusion made there with the hipped blocks: at 5 mm
  it failed where the rounds met.

**Cone corners (user, 2026-12-12: "Option 2 is plan of record").** Each lid block over a slope ended in a
60° hip until then (version 9 of the design). The user drew "a simpler smooth blended corner" and three
versions were built side by side; the user kept two as designs of their own to try things in by hand
(`node60-lid-option-1`, the hips, and `node60-lid-option-2`, the cones, in the same Fusion folder, each with
the board linked; scripts never write them) and chose the cones. Each block now ends in a quarter cone
(`block_cones()`): apex at the slope's top corner, base on the low lid a quarter ellipse reaching the slope's
run along the slope (so the cone meets the slope's end tangent, with no edge) and `hip_run` (the 60° hip's
reach) away from it; beside the hood, where both are 60°, a quarter circle. The cone's footprint is the old
hip's, so every clearance is as before. Each slope's foot runs on round its cone in the R7 chain. The base
sketches hold their ellipse by its axes, centre and two radii, all expressions on the parameters (an ellipse
needs its major radius the larger: if `hip_run` ever passes `slope_side_run` the side sketches must swap
them). The third version, the hood's slopes run the hood's whole length, was not kept: it cut 115 mm³ into a
north-pointing battery plug.

One fillet, so Fusion blends the corners where the rounds meet. Each slope's foot was first a round in the
lid block's section (version 7, 8), where the hip's edge ran out to a point along it; as part of the fillet
its corner with the hip blended like any other. The lid stays as thick across each slope as before (2.83 mm at
45°, 2.0 mm at 60°); the rounds change no clearance (the nearest cable stays 3.09 mm off, the connectors as
before) and nothing under the lid. FreeCAD cannot follow Fusion's corner blends, so the reference leaves these
edges sharp and `checks/against_reference.py` allows the lid's difference within each rounded edge's radius
(+0.3 mm), or twice that round a corner where three or more meet; on 2026-12-12, 0.0002 mm³ lay elsewhere
with the hips, none with the cones. FreeCAD's booleans fail between two copies of the same cone (they took
the whole lid with them), so the check compares the lid outside a box over each cone's footprint as before,
and inside each box on its own (to 0.01 mm there); a leftover piece the rounds' tubes fail to cut is measured
point by point against the rounded edges; and inside the boxes every point sampled on either lid's surface
away from a rounded edge must lie on the other's surface, since the corners' allowance covers nearly all of
the small hood cones (checked by running it on the hipped lid of option 1: it fails, 293 points off, the
worst 4.7 mm at the hood).
`model.py` finds the edges by a point on each (`lid_rounds()`), from the values at build time. The hand-edit
test's stand-in fillet moved to the lid's two front corners, since the hood's outer corners are the script's
now.

## Machining: outer chamfers and notes (2026-12-12)

The case is machined from aluminium (JLCCNC). On the user's word ("the notes plus 0.5 mm chamfers in the model",
after asking whether more chamfers or rounds would make it easier to machine; Claude's answer: no more 3D rounds,
they are what costs most, but notes and a plain edge break help):

- **`OuterChamfer`**, the last feature of each body: 0.5 × 45° (`outer_chamfer`) on every sharp, convex edge
  between two faces that look out of the closed case: the box's bottom and upright corners, the band's and the
  hood's top edges where no round is, the slopes' outer edges and the rounds' ends there (5 edges on the tub, 5
  on the panel, 24 on the lid on 2026-12-12). A face looks out when a ray along its normal from every point of a
  7 × 7 grid on it meets none of the three bodies (`outside_face()`: one point was not enough, a wall top under
  the lid sees the sky through a screw's clearance hole). So joints between the pieces, holes and cutouts, the
  cavity and the groove are not chamfered. 0.5 mm is the most the north panel takes: its side screws' heads come
  within 0.5 mm of the side faces (and the outer lid screws' heads within 0.5 mm of the lid's sides).
- **Notes** (`drawing.py`'s `NOTES`, on the sheet `case-notes.svg` and on the site's case page): break all other
  sharp edges 0.2 to 0.5 mm; the groove's edges deburred only, 0.1 mm at most; the groove's bottom corners R0.1 to
  R0.4; the sealing surfaces (groove bottom, the lid's faces over it) Ra 0.8 µm (Parker: 32 µin for static seals);
  ball-end finishing allowed on the slopes, cones and rounds; M4 threads countersunk 90° to 4.3 mm. The groove
  radius is from Parker's face-groove table as others reproduce it (Parker's own PDF refused the fetch), not read
  on Parker's page.
- **Checked:** `checks/against_reference.py` finds the chamfered edges on the reference by the same rule
  independently and allows each body's difference within 0.8 mm of them; every lid screw head sits on a flat
  seat (the outer ones lose 2 % of a 7.6 mm disc to the chamfer, outside a 7 mm head); the hand-edit test's
  stand-in fillet moved to the lid's four receptacle holes, since the lid's front corners are chamfered now.

## Receptacle screw pads (2026-12-13)

The four SurLok Plus receptacles each fix to the lid with four M4 screws on an 18 mm square. Until 2026-12-13 the
lid had four Ø8 × 4 mm columns under each, and no holes. On the user's word ("one solid shape for all 4 screw
bosses"; the screws must not "go through the bosses into the case cavity" (the user said Radlok and meant SurLok
Plus); then "Tapped in the aluminium" when asked):

- **`ReceptaclePads`:** one pad under the low plate per receptacle, a 26 × 26 mm square (the screw square plus a
  boss diameter) with R4 corners, as deep as the columns were (`boss_h`, 4 mm); the receptacle's Ø14.3 hole goes
  through its middle. Nearest board part: the busbar, 1.84 mm below; at J902 a small part 2.7 mm away.
- **`ReceptacleThreads`:** 16 blind M4 × 0.7 holes from the lid's top, drilled Ø3.3 to `rec_hole` (6 mm), 5 mm of
  full thread. Pad and plate are 8 mm, so 2 mm of metal under the flat bottom, about 1 mm under a drill's point:
  no way through into the cavity. 5 mm is about 1.25 × the screw's diameter, plenty for a receptacle's screw
  torque, less than full screw strength; the pad cannot grow down without closing on the busbar.
- Not taken: steel wire thread inserts (harder threads for frequent removal; an extra part, and whether JLCCNC fits
  them is unchecked). The drawing's notes ask for the holes blind.

## Tapped holes as Fusion hole features (2026-12-13)

On the user's word ("turn those holes into the Fusion tapped hole features so the thread appears in Fusion and in
the drawings"), every M4 hole a screw threads into is a Fusion hole feature (`tapped()` in `fusion/model.py`), not an
extruded cut: 47 holes in six features, `ReceptacleThreads` (16, the lid's top), `LidThreadsHigh` and
`LidThreadsLow` in the tub and the north panel (22, for the lid's screws) and `PanelThreads` (9, the tub's north end).

- **Thread:** ISO metric M4 × 0.7, class 6H, right hand, cosmetic (not modelled), `thread_len` (5 mm) from the face.
  The length is Claude's: 1 mm short of the drilled depth, as the receptacle holes had it; the lid-screw and
  panel-screw holes were called 6 mm of thread before, on a 6 mm hole.
- **Drill:** Ø3.3 (`tap_d`) to the shoulder at `thread` (6 mm) or `rec_hole` (6 mm), with the drill's 118° point
  below, about 1 mm more. Fusion draws a tapped hole at the class's mean minor diameter, **3.332 mm**, whatever
  diameter it is given, so the bodies' holes are 0.032 mm wider than before; the reference (`joint.py`'s `tap()`)
  has the same diameter and point, and the bodies match it with no unshared volume.
- **Metal under the points:** 1.0 mm under each receptacle hole's point (2 mm under its shoulder).
- **Drawings:** a STEP file carries no cosmetic thread, so `build.py` writes the hole features to
  `build/holes.json` and `drawing.py` draws, from it, a thin three-quarter circle at the nominal size (Ø4) round each
  hole seen end-on (ISO 6410) and the callouts: on the top view, on two new sheets (`case-top-open.svg`, the lid off;
  `case-tub-north.svg`, the tub from the north) with each hole's position, and in the machining notes.
- For a 3D print, the same 3.33 mm holes can be tapped M4 in PETG or PLA. Heat-set inserts would need about Ø4.6
  with 3 mm of wall (JLC3DP): a print version of its own, not made.
- A drill point's tip is an edge with no curve in Fusion's API, so the scripts that walk a body's edges skip it.

## Unused outputs: dummy plugs, not plates (2026-12-12)

The user asked whether a user could close an unused output with an O-ring sealed block-off plate on the front
wall; after a rough check the user chose dummy plugs ("we will use dummy plugs"): an AT06-2S housing with its
wedgelock and a sealing plug in each cavity (see the site's harness page). The check, for the record (scripts in
the session's scratchpad, not kept; Claude's layouts, the AT06 plug models were not at hand so a neighbour's plug
was taken as its cutout):

- **One port (OUT3):** a 49.1 × 29.5 × 4 mm plate, the O-ring groove in the plate (the lid gasket's 1.78 mm cord
  and 2.65 × 1.32 mm groove, ring AS568-027, 29.74 mm inside) round the cutout and the header's two flange holes
  (the ring cannot pass between them: 1.65 mm), four M3 screws into new tapped holes 6 mm deep, each with more
  than 2 mm of metal to anything else; 3.65 mm from the neighbours' cutouts. Fits only if the headers' flange
  screws have no heads on the outside face: those would sit across the ring and under the plate's edges.
- **Two neighbouring ports, one plate:** 86.4 × 33.9 mm, one ring round both (about 53.4 mm inside, AS568-035
  by memory), five M3 screws (none possible above the ring: the lid joint); 6 mm thick, since by a beam estimate
  4 mm could bow 0.17 mm over the 80 mm top span and leave 16 % squeeze.
- **Separate plates on neighbouring ports:** do not fit. At 37.3 mm pitch each plate can be 36.8 mm wide; the ring
  round the flange holes needs 38.6 mm with the 1.78 mm cord (a 1.0 mm cord would fit, 36 mm), and there is no
  room for screws beside or above the ring, only below it or through the header's own flange holes.

## The gasket (2026-12-12)

The user asked whether the case has an IP67 gasket groove like the one in AY Solar Box's article "How to
design an IP67 gasket groove for outdoor aluminum enclosures"; it had a placeholder in the lid that failed
the article's squeeze and fill ranges on the slopes. The user had it designed ("Yes"), then had the design
rebuilt with it ("Yes", version 6 of `node60-enclosure`). Every figure is Claude's, from Parker's O-Ring
Handbook ORD 5700, Design Chart 4-2 (face seal glands, AS568 -0xx), and its rule that a groove's inside
corner radius be at least three times the cord.

- **Cord:** 1.78 ± 0.08 mm, silicone 70 Shore A suggested (−55 °C and lower to +200 °C; EPDM also covers
  −40 to +125 °C but swells in oil). No standard ring fits: AS568 -0xx ends at 133 mm inside diameter. The
  ring is cord joined into a loop (vulcanised or bonded) about 729 mm on its centre line, or a moulded
  ring of about 228 mm inside diameter, from an O-ring supplier; not chosen or priced yet.
- **Groove:** in the tops of the tub and the north panel, not the lid: the cord lies in it under gravity
  while the lid goes on, and under the slopes there is wall to cut it into (the lid's strip over a 60°
  slope is 2.0 mm thick across it). 2.65 mm wide (`groove_w`, Parker 2.57 to 2.72), 1.32 mm deep across
  the surface (`groove_d`, Parker 1.27 to 1.37), also on the slopes; 1 mm of metal between it and the
  cavity (`groove_land`) and 1.35 mm between it and the lid screws' threads. Squeeze 26 % nominal,
  19 to 32 % at the cord's and the groove's tolerances (±0.05 mm assumed); fill 71 % nominal, 82 % at the
  tightest, 86 % at +125 °C with silicone (the article asks 60 to 85 %).
- **The lid lands metal on metal** beside the groove, so the groove's depth sets the squeeze. Between
  screws (up to 42 mm apart along the gasket since the 22-screw layout, 67 mm before) the cord's force bends
  the 4 mm lid by well under 0.01 mm by beam arithmetic: the article's warning about screw spacing does not
  bite here.
- **Lid screws, 22 since 2026-12-12** (user: "Yes, apply it", after Claude's review of the 19 for the seal;
  positions Claude's): the two front corners and five between the output connectors as before; on each side
  wall y 20 (under the band, before the slope), 54 (past it) and 84; one at each north corner, new; on the
  north panel x 27 and 58 from each side (58 just before the hood's slope); under the hood one in the middle
  and one 32.35 mm either side. Force does not set the count (the cord pushes back with roughly 500 to
  1,200 N round the loop, against 2 kN or more from one tightened M4): even spacing does, 18 to 42 mm along
  the gasket (33 mean) where it was 10 to 67, so a slightly warped lid is pulled flat all round. Two faults
  of the 19 are gone with it: the hood's two screws at x 94.85 and 142.85 stood over the T1S connectors'
  keys, their threads ending 0.015 mm above the cutouts; and the north corners had none. The panel's upper
  side screws dropped from z 14 to 10 (`panel_screw_z2`) to pass under the corner screws' threads.
- **Slopes:** the wall top's two knees on each slope are rounded to R7 (`knee_r`), and the lid's seat
  with them, so the groove's bottom bends at 5.68 mm over a crest and 8.32 mm in a hollow, about the same
  centres: the gland depth stays 1.32 mm through them. Where a knee's round runs in under the band's or the
  hood's hollow, the lid is filled down to it (`KneeFill`). The lid screws at `lid_screw_y2` moved from
  y 52 to 54 for it (the round ends at y 51.45).
- **Corners in plan:** R5.5 inside, R8.15 outside, about the cavity's corner centres. The tub's front
  cavity corners were R4.5 already; the two north ones, where the tub's walls meet the north panel, were
  square, so the panel now carries a fill in each (`CornerFill`, R4.5, floor to the low seat) and the lid's
  lip follows (`LipCorners`). The panel goes on after the board is in, so the fills never meet it on the way.
  Since 2026-12-14 both corners are wholly in the panel (see "The north panel's joint: one flat face").
- **Where it is cut:** the front run and its corners level under the band (`GrooveRing`), each side wall's
  run in its own plane over its slope (`GrooveSideWest`, `GrooveSideEast`), the north run along the panel
  over both hood slopes (`GrooveNorth`), and the two north corners from both the tub and the panel
  (`GrooveCorners`): the groove crosses the tub-panel joint at each side wall. Since 2026-12-14 the corners
  and the side runs' last 1.5 mm are the panel's alone (`GrooveSidesNorth`), the joint being on the straight.
- **Checked:** the Fusion bodies match `joint-study/seal.py`'s reference (built from the sharp profiles
  rounded by its own arithmetic) with 0 mm³ unshared; `checks/gasket.py` walks the centre line in 1,382
  steps and finds the groove bottom 1.3200 mm from the lid at every one, slopes and knees included, the
  lid on the wall tops beside it with no gap, and no two bodies overlapping; the board and the panel go in
  as before (`check_fit.py`), the connectors' clearances are unchanged, the hand-edit test passes.
- **From JLC (subagent, 2026-12-12, sites read only):** no JLC company dispenses a gasket (cure-in-place
  or formed-in-place) or fits O-rings. JLCMC sells moulded O-rings, at about 230 mm inside diameter only
  5.3 and 7 mm sections in NBR (−20 °C), FKM (−10 °C) or EPDM (+120 °C), and silicone (−40 to +200 °C)
  only in small sizes; no cord. JLC3DP prints TPU (95A) and PEBA (85A) with ±0.3 mm and no temperature or
  compression-set data: for fit prototypes (a loop that follows the slopes), not for the seal. JLCCNC
  has no masking option: the groove and the faces the cord and the lid meet must be marked bare on the
  2D drawing and confirmed before ordering, or left anodized (its pages say threads below M5 are left
  bare, so the M4 threads will be).

Fusion must be running, signed in, with its MCP server on: **Preferences > General > API > Fusion MCP Server**
(port 27182). `fusion/bridge.py` speaks that server's protocol directly (`python3 mechanical/fusion/bridge.py
script.py` runs any Fusion script), so the build needs no Claude connector. A build takes about 5 s when the
design exists and about 45 s for a new one (`--create`, `--scratch`, the hand-edit test).

`build/` is generated and not in git. The frame is version 15's: origin at the front-left-bottom
outer corner of the 3 mm walls, x east, y north, z up. The joint's added material lies outside it,
at negative x and y and below z 0 (the flat bottom is at z -5). In Fusion the design keeps those coordinates;
Fusion's view may show y up (its default), which does not change the geometry.

## The board in the assembly (2026-12-11)

The enclosure design holds the board as an external reference, `node60-board:1`, grounded at the origin (user,
2026-12-11: "bring into the Fusion assembly the PCB with all of the connectors on it"; "make sure the new mounting
holes are in it"). `node60-board` is its own design in the same folder: a direct design (no timeline; the board
has no parameters of its own) holding one component, PCBA, which is kicad-cli's STEP of the production board
(354 references, every part's model, the busbars BB901/BB902, J402 left out as bench-only) moved by a plain
translation into the enclosure frame: the PCB body's lowest corner to the board corner from
`enclosure_geometry.spec()`, as `joint-study/check_fit.py` and `export_web.py` place it (-36.150, 143.500,
9.175 mm on 2026-12-11). The SurLok receptacles, plugs and cables are not board parts and are not in it.

- **After any board change** (placement, a part, its model): `python3 mechanical/build.py --board`, then
  `python3 mechanical/build.py` so `node60-enclosure.f3d` follows. `--board` writes the STEP again, deletes and
  re-imports PCBA in `node60-board` (a new version), moves the enclosure's reference to it, and runs the fit check.
  Don't edit `node60-board` by hand: the next `--board` replaces its content. Features in the enclosure design may
  reference the board's geometry, but a re-import gives Fusion new bodies, so such references may need picking
  again.
- **The mounting holes are in it:** since 2026-12-14 the PCB body has the four 3.2 mm holes of the 200 × 70 mm
  rectangle: MH901 (218.85, 103.5), MH902 (18.85, 33.5), MH903 (18.85, 103.5) and MH904 (218.85, 33.5) in the
  enclosure frame ((255, 40), (55, 110), (55, 40), (255, 110) on the board), printed by every `--board` run.
  Under each stands a post in the tub's floor with an M3 thread (`Standoffs`, `StandoffThreads`; see below).
  Until 2026-12-14 it had two, MH901 at (220.35, 105.5) and MH902 at (14.85, 36.5). Re-imported on 2026-12-14:
  `node60-board` version 3, linked into `node60-enclosure` version 18; Fusion's fit check: the eight seals only.
- **Fit check (`fusion/board.py`, mode fit; read-only):** each of the 395 board bodies against the tub, north panel
  and lid with Fusion's own booleans. On 2026-12-11 the only overlaps were the eight wall connectors' seals, as
  `check_fit.py` found before: each AT13 154.9 mm³, 0.99 mm into the front wall's inside face (y 2.01 to 3.00), each
  ATM13 179.3 mm³, 1.15 mm into the north panel's (y 114.00 to 115.15): Amphenol's models show the seal
  uncompressed. Anything else it prints is a collision.
- `node60-enclosure.f3d` holds the case's bodies; the board appears to stay a link to `node60-board` in it, not a
  copy. In git the board's source is the KiCad board itself: `--board` rebuilds the design from it.

## Rules for the Fusion design

- **The design is yours to edit in Fusion.** Scripts only write its user parameters (`Modify > Change
  Parameters`, comment "mechanical/params.py") and let it recompute. `build.py --create` builds it once and
  refuses when a design of that name is in the folder.
- **Every build starts from a clean state** (user, 2026-12-15): `build.py` first runs `fusion/clean.py`, which
  closes `node60-enclosure` and `node60-board` without saving if they have unsaved changes and opens them again
  at their latest version, without asking, so a build's new version holds only the parameter change. Save a
  hand edit before running a build, or it is lost. The scripts' own refusal on unsaved changes stays as a guard.
  An update that changes no value neither recomputes nor saves.
- **Take dimensions from the user parameters** (`lid_t`, `J901_x`, ...), so they follow the board. A number
  typed into a sketch stays where it is when a connector moves. The scripted sketches' dimensions are named
  `<sketch>_<point>` (for example `BlockSketch_block_x0`) and their expressions use only user parameters.
- A new parameter is added in `params.py`; the next build adds it to the design.
- **A change beyond parameters** (new features, as the gasket groove of 2026-12-12) is made in
  `fusion/model.py` and reaches the design only on the user's word, through `build.py --rebuild REV "why"`. It
  refuses if the design holds anything that model.py at git revision `REV` does not make (a hand-made feature):
  it builds that version in a scratch design and compares the names. Then it deletes Tub, NorthPanel and Lid,
  builds them again, keeps the board's link and saves a new version; the version before stays in Fusion's history.
- After saving a hand edit in Fusion, run `build.py` so `node60-enclosure.f3d` follows (it is written again only
  when the design's version has moved on: Fusion writes a different archive on every export, even of an
  unchanged design) and commit it.
- How the port places sketches, which a hand edit can ignore: Fusion's sketch on its XZ plane runs z downward and
  its YZ sketch has model y across and z down, so every point and dimension goes through the sketch's transform;
  a sketch dimension is a distance, so a coordinate below zero has the expression `-(e)` (a change that moves it
  across zero makes the dimension negative and Fusion fails loudly); Fusion 2707 refuses a dimension to a point
  that lines up, as drawn, with another dimensioned point, so the script draws each point a few micrometres off
  and the dimension's expression puts it back; a through-all cut takes its direction from its extent.

## What is modelled, and what is not designed yet

Three components (Tub, NorthPanel, Lid), one body each, every dimension an expression on the user parameters:

- **Tub:** 8 mm floor, side walls 11 mm (version 15's 3 mm plus 8 outward), tall under the band;
  the front wall 14.8 mm, flush with the output connectors' ends; each output connector's panel
  cutout and flange-screw holes, through the full wall; M4 tap
  holes for the lid on the wall tops and for the north panel in the wall ends and the floor's edge.
- **NorthPanel:** a 12.9 mm plate over the tub's north end, flush with the T1S connectors' latch
  tabs, tall under the hood, and since 2026-12-14 a 6 mm strip of floor and wall stubs ahead of it, holding the
  cavity's two north corners, so it meets the tub on one flat face at y 108; the same cutouts
  for the two T1S connectors; nine clearance holes; tap holes for the lid on its top.
- **Lid:** 4 mm low plate, raised front band and T1S hood, receptacle holes and sixteen bosses as
  before; now reaching over the thick walls to their outer faces (the screws stay on the line 4 mm
  outside version 15's walls, Claude's choice), with 19 clearance holes, a locating lip (2 × 2.5 mm; 3 × 4 mm since 2026-12-15, see "The locating lip")
  inside the side walls and the north panel, and a 2 × 1.5 mm gasket groove.
- **Sloped shoulders (user, 2026-12-09: "Sloped shoulders"):** where the lid's seat steps from the
  low level up to the band's (on each side wall, north of the band) and up to the hood's (on the
  north panel, either side of the hood), the wall slopes and the lid lies on it as a 4 mm strip, with
  a fin joining the strip to the low plate; the gasket groove runs up each slope, so it is one loop.
  45° on the side walls (20.5 mm long), 60° beside the hood (11.8 mm; 50° and 17.2 mm until the user's
  word of 2026-12-11, to bring the slopes 5.35 mm closer to the T1S connectors), in `params.py`. 60° on all
  four was modelled for the machining review and dropped by the user the same day ("let's not use
  the 60 degree slopes"); that model is `build/node60-enclosure.slopes-60.FCStd`. At 60° beside the hood
  the lid's block there moved in with the slope: a battery cable going north now clears it by 3.09 mm
  (2.25 at 50°), the nearest any plug or cable comes to the case. The side-wall lid screws at y 40 moved to y 52, off the slope.
- **Machining review (user, 2026-12-09, on a marked-up picture):** each slope now starts at the outer
  edge of the band or the hood, so its top runs on from theirs with no ledge; the lid's block over a
  slope is hipped (it slopes away on its other side too: toward the middle at the band's ends,
  toward the south beside the hood; a quarter cone since 2026-12-12, see "The lid's outside"), so no square
  end or upright inside corner is left. The hips
  are 60° (`HIP_DEG`, Claude's): at 45° the blocks at the band's ends cut 20 mm³ into a battery
  plug pointing outward; at 60° that plug is 3.9 mm clear. With the slope starting at the hood's
  outer face, a battery cable going north passes 2.25 mm from the block beside the hood (3.09 mm
  before; the rule for cables is 2 mm, the cable an assumed 11 mm); the band's
  north edge and the hood's south and side edges had a 2 mm chamfer (rounded since 2026-12-12, see "The lid's
  outside"). Not possible as asked: a full
  slope along the band (the battery receptacles' flanges sit 2.3 mm behind it), full-length slopes on
  the hood's sides (a battery plug pointing north is in the way), and shortening the band or the
  tall sections (the connectors fill them). Inside corner radii are still to come.

Not designed, so not modelled:

- the threads themselves (tapped, or inserts in a printed part) and screw head recesses;
- the seal between the north panel and the tub, and where it meets the lid's gasket at the two north
  corners (along the floor's edge there is only 2 mm between the panel's screws and the cavity floor,
  too little for a groove inside them); the ring itself (supplier, material, joint); masking the groove
  and its faces from the anodize;
- how the board is held (it has no mounting holes); a vent; mounting to the vehicle;
- every radius. JLCCNC asks an inside radius of at least depth / 10 + 0.5 mm.

The T1S (ATM13) cutout was wrong in the placement scripts until 2026-12-09 (a 14.0 mm slot for a
16.6 mm shroud: the drawing's 14.00 and 17.60 widths were the wrong way round). Corrected in
`scripts/enclosure_geometry.py` on the user's word, from a section of Amphenol's STEP at the wall;
with it the north panel slides onto the T1S connectors without contact in `check_fit.py`.

## Variants (the machined one is what is modelled; the others are planned)

One model, with the process-dependent values kept apart from the shared geometry:

| Variant | Made by | Notes |
|---|---|---|
| Machined aluminium | JLCCNC, 6061 | STEP plus a 2D PDF for threads and tolerances; black anodize |
| Printed, lid separate | JLC3DP (MJF or SLS nylon) | ±0.3 mm to 100 mm, ±0.4 % beyond: the 0.85 mm side gap to the board is too small; M4 inserts need Ø4.6 holes with 3 mm of wall, so bigger bosses |
| ~~Printed, lid and walls in one piece~~ | JLC3DP | Asked for by the user on 2026-12-09 and dropped the same day: not possible on this layout (below). The printed case is tub and lid |
| Fit prototype | Bambu Lab H2D | Whole case fits in one piece (325 x 320 x 325 mm single nozzle) |

**One-piece printed case: not built. Decided (user, 2026-12-09: "Keep tub and lid"): option B.** The
printed case has the machined case's pieces (tub, lid, north panel) with printed values. The
record of what was looked at:

**First look.** Version 15 was laid out round a lid that
comes off, and the board's way in depends on it:

- Today the board comes down from above with the lid off, 15.1 mm north of its place, and slides
  south so the six output shrouds pass through the front wall; the north panel goes on after.
- With the top fixed, the board would have to come in from below or from the north end. Either way
  the output headers (27.84 mm tall, top at z 39.0) end up under the low lid (inside at z 20.2):
  15.1 mm north of home their back edge is at y 40.2, and the raised front band ends at y 25.1.
  The band cannot grow that far north, since the battery receptacles' flanges start at y 30.4.

So a top joined to all four walls does not work on this layout. What could be one piece:

| Option | One piece | Still separate | Cost |
|---|---|---|---|
| A | top and the two side walls | front panel, north panel, floor plate | three sealed joints where the machined case has two |
| B | floor and three walls (the tub, as now) | lid, north panel | nothing changes; the printed case is the machined one with printed values |
| C | a new enclosure version with the whole top at the band's height | north panel | 44.7 mm tall everywhere; the receptacles need seats 20 mm down inside, fitted after the board; new placement version and checks |
| D | lid and north wall as one cover | the tub (floor and three walls) | two pieces; not shown to work yet, see below |

**Two pieces, only the north wall separate (user's question, 2026-12-09).** Checked against the
board's top-side parts by `checks/two_piece.py` (KiCad's Python, read-only):

- *Shell plus north wall, on version 15's shape: no.* The board would slide 125 mm south through
  the north opening, which is 17.2 mm tall under the low lid (9.0 mm above the board, 5.0 mm
  under the bosses). The six output headers lead and stand 27.84 mm: 18.8 mm too tall. The split
  only works with the tall flat top of option C, and then the four receptacle seats hang in the
  headers' path, so they are separate parts fitted after the board: more than two pieces, six
  joints to seal. Not checked for C: the underside (a board sliding 125 mm passes over whatever
  holds it, and nearly every part is on the bottom) and the plug cables, which leave a seat
  20 mm below the top sideways.
- *Option D, tub plus one cover (lid and north wall in one piece): the parts pass only after two
  changes, and the seal is not designed.* The cover comes down 13.4 mm north of its place and
  slides south onto the T1S shrouds. (1) With the hood as drawn the low lid lands on the T1S
  headers; the hood has to start 14.4 mm further south (y 69.25). `check_surlok_clearance.py`
  has not been run with that hood. (2) J902's north-west boss passes over J401 with 0.53 mm
  too little room; the boss must be shorter there, and a printed boss for an insert is larger
  than the Ø8 one checked. Open: the closed T1S cutouts hold the cover at its final height for
  the whole slide, so it drags along the gasket on the three wall tops instead of closing onto
  it. The lid and north panel of today each close straight onto their own gasket.

**Found in passing: the hood's side walls touch the T1S headers.** The hood's outline is the
headers' width plus 2.5 mm a side, and the mockup (and this lid) put a 3 mm riser inside that
outline: inside width 75.82 mm, and the two header flanges at 39 mm pitch span 36.82 + 39 =
75.82 mm. The height review of 2026-12-09 measured to the outline (2.97 mm), not to the riser.
The hood's width comes from `scripts/enclosure_geometry.py`; its outside is 3.1 mm from a
battery plug pointing north, so a wider hood and a thinner riser both have a cost. Not decided.

## SolidCraft trial (2026-12-09)

`trial-solidcraft/` holds the same lid built in SolidCraft 0.59.0 through its command line, as a
trial the user asked for. See its README. FreeCAD stayed the tool then; since 2026-12-11 the model is in Fusion.

## Joint study: how the lid and north panel screw to the tub (2026-12-09)

A study to compare, **nothing chosen yet**. `joint-study/joint.py` (run with `freecadcmd`)
builds three versions as plain solids, not parametric and not part of `node60-enclosure.FCStd`:
`build/joint/<version>.FCStd` (Tub, Lid, NorthPanel), a STEP file per piece, pictures in
`build/joint/pictures/`. `joint-study/check_fit.py` intersects each piece with the board and
every part's 3D model (`kicad-cli pcb export step`), in place and on the way in.

Why the case has to grow: the walls are 3 mm, the board leaves 0.85 mm at the sides and 0.5 mm
front and back, and the front wall has 2.1 mm between the output connectors' seals, so an M4
screw has nowhere to go inside version 15's outline. All three versions keep version 15's
inside and add material outside it (negative x, y, z in the enclosure frame).

| version | what it is | outside (mm) | aluminium (cm³, three pieces) |
|---|---|---|---|
| `rim` | an 8 mm rim outside the walls, 6 mm deep, at the top edge and round the north opening | 253.7 × 133.0 × 52.7 | 345 |
| `thick` | the rim carried down to the floor: walls 11 mm, relieved to 3 mm in a pocket round each connector | the same | 434 |
| `step` | `rim`, plus a 2 × 2.5 mm lip under the lid that drops inside the side walls and the north panel | the same | 347 |

Common to all three, each **Claude's choice for the study**: 19 M4 lid screws (22 since 2026-12-12) and 9 M4 panel
screws on the rim's centre line; a 2 × 1.5 mm gasket groove in the lid over the middle of the
wall; the north panel a plate over the ends of the side walls and floor, screwed horizontally
into a column at each wall end and into an 8 mm rib under the floor's north edge (so the case
no longer sits flat; it stands 8 mm lower at the north edge).

What the models show:

- The three are the same size outside: 16 mm more each way than version 15 (237.7 × 117), and
  8 mm lower at the north rib.
- `thick` buys nothing at the front wall or under the hood: the pockets round the connectors
  leave 0.1 mm webs between the output connectors. Its gain is stiffer side walls, for 89 cm³
  (about 240 g) more aluminium.
- `step`: the lip cannot run under the band or the hood (the headers stand 1.0 to 1.6 mm under
  them, against the wall), so it runs along the side walls north of the band and along the
  north panel. East-west the lid is held by the two side lips; north by the panel lip; south by
  the band's riser against the end of the tall side walls.
- Fit check, the same for all three: the board goes in and the panel goes on with the lip in
  place; the lid clears every part except J402's posts (the bench-only header, known). The
  connector seals overlap their walls by about 1 mm, which is the uncompressed seal in Amphenol's
  model.
- **Found by the check, in `scripts/enclosure_geometry.py`; fixed later the same day (user: "Yes, fix it"):** the ATM13 (T1S) panel
  cutout is drawn with a 14.0 mm slot, and the connector's shroud is 16.6 mm wide there
  (Amphenol's STEP; the drawing gives 16.6 too). The cutout's 14.00 and 17.60 widths look
  swapped. The site's enclosure drawing has the same cutout.

Not designed in any of them: the four vertical steps in the seal line (the groove stops at
each), the seal where the panel's gasket meets the lid's at the north corners, screw head
recesses, radii, the hard stop that sets the lid's height against the receptacles, whether a
plug's latch clears the rim above the output connectors (no plug model), and the printed
case's wider rim (M4 inserts need about 11 mm).

**Thick walls with the lip (user, 2026-12-09: "i like thick walls plus the locating lip").**
Built as a fourth version, `thick-lip`: `thick`'s tub and north panel under `step`'s lid; 436 cm³
of aluminium; the fit check gives the same result as the other three. A preference so far, not
recorded as a decision.

**Top and north wall as one piece (user's question, 2026-12-09): no, and wall thickness does not
change it.** `check_fit.py` fuses each version's lid and north panel and brings the cover in the
only way it can go, 13.4 mm north of its place and slid south (the T1S shrouds pass through closed
cutouts): the hood's south wall hits both T1S connectors, and the screw boss of J902 grazes J401
(the 0.53 mm of `checks/two_piece.py`). The north wall is separate because of how the T1S
connectors go through it, not for want of screw material. What would make one cover fit is what
that check found: a hood 14.4 mm longer to the south, a shorter boss over J401 (or J401 moved),
and a seal that tolerates the cover sliding 13.4 mm along it. With the lip, only the side lips
could stay (they would guide the slide); the lip along the north wall goes.

**Chosen direction (user, 2026-12-09): thick walls, the locating lip, the north wall a separate
piece ("keep it separate"), and a flat bottom ("make it so the bottom is flat").** Built as the
fifth version, `flat`: `thick-lip` without the rib under the floor.

**The floor is 8 mm thick, grown downward (user, 2026-12-09: "instead of a sill just make the
bottom thicker").** The panel's five lower M4 screws go into the floor's north edge, on its centre
line, as they went into the rib. Outside 253.7 × 133.0 × 49.7 mm (5 mm taller than version 15,
all of it below the old floor; the inside and the board's height above the inside floor are
unchanged), 570 cm³ of aluminium (about 1.5 kg; the 3 mm floor version was 436 cm³). The 8 mm was
Claude's figure, for the same M4 as everywhere else; **kept by the user (2026-12-09: "Keep 8 mm,
M4")** over 6 mm with M3 screws (about 60 cm³ less). Fit check: as the other versions, the board checked at six positions of its slide.

Tried first and dropped by the user: a 2.5 mm sill inside the floor's north edge with six M3
screws (0.79 mm under the bottom-side parts on the way in, a gap where K501 passes).

## Seal study: the vertical steps in the lid's seal line (2026-12-09)

**Chosen: `slope`, now in the main model** (the user first thought the thicker walls made it
unnecessary; they make the unsqueezed faces deeper, 11 to 13 mm, but nothing presses a gasket on
them). The comparison as it was put: The user, looking at the model: "it does not look like there would be a good
seal around the T1S section of the north wall and the top lid. especially at the vertical sides of
the north wall next to the T1S connectors." Right: the lid meets the north panel's tall section on
two vertical faces, and the tall side walls under the band on two more; the lid screws pull down
and squeeze nothing there. `joint-study/seal.py` builds two ways out on the chosen joint, as plain
solids in `build/joint/` (`slope.FCStd`, `hood-panel.FCStd`); `check_fit.py` checks them too.

| | `slope` | `hood-panel` |
|---|---|---|
| What changes | each of the four steps becomes a slope, on the wall and under the lid; the gasket groove runs up it | the hood becomes part of the north panel; the lid has an opening round it and seals on a ledge at the low lid's level |
| Steps left vertical | none | two, at the band on the side walls |
| Slopes | side walls 45° (20.5 mm long); beside the hood 50° (17.2 mm) | none |
| Hood | as before | 14.4 mm longer to the south (start y 69.25), to slide over the T1S connectors |
| Lid screws | 19 (the two at y 40 moved to y 52, off the slope) | 26 (9 round the hood, into the ledge; the 2 on the hood go) |
| Aluminium | 578 cm³ | 581 cm³ |
| Outside | 253.7 × 133.0 × 49.7 mm | the same |

Both: board in, panel on (six positions of its slide) and lid on without contact, J402 apart; the
nearest cable plug stays 3.09 mm from the case, as before (a battery plug pointing north, beside
the hood; plug and 11 mm cable as the site's mockup draws them).

Claude's choices and what is still open in each:

- `slope`: the two angles. A gasket on a 45° face gets about 0.7 of the screw's squeeze, on 50°
  about 0.64. Where a slope meets the inside, a triangular fin on the lid joins the sloped strip to
  the low plate (inside the side walls at the band, inside the north panel at the hood). The lid is
  no longer a plate with square pockets: the slopes are angled cuts for JLCCNC.
- `hood-panel`: the ledge is 9 mm wide and only 4.7 mm thick, because it passes 0.55 mm over the GND
  busbar; an M4 has 4.7 mm of thread in it. The lid's opening is drawn with no gap to the hood. The
  panel is a deeper part to machine (a 48 mm long hood on an 11 mm wall). The band's two steps
  would still need a slope or another answer.
- Neither does anything about the two north corners, where the panel's own seal meets the lid's.

## Do the thick walls need pockets round the connectors? (user's question, 2026-12-09)

**By the models, no; the user had them removed (2026-12-09: "remove the pockets").** The main model and the
reference (`joint.py`'s "flat") have full 11 mm walls with only the cutouts and flange-screw holes;
the three pieces are now 620 cm³ of aluminium (about 1.7 kg). `joint-study/walls.py` builds the front wall and the north panel at the full 11 mm
with only the panel cutouts and flange-screw holes, and puts the connectors from the board's STEP
in them (`build/joint/walls-*.step`). Measured from Amphenol's models and drawings:

| | Output connector (AT13, front wall) | T1S connector (ATM13, north wall) |
|---|---|---|
| Shroud outside, in the wall | 17.15 × 17.10 mm; cutout 18.16 × 18.03 | 16.60 × 16.15 mm; cutout 17.60 × 17.15 |
| Shroud length from the inside face | 14.79 mm: 3.79 mm stands out of an 11 mm wall | 10.5 mm: it ends 0.5 mm inside the wall; only the latch tab (12.75 wide) reaches 12.90, 1.90 mm out |
| Opening inside the shroud | 15.15 × 15.05 mm | 12.35 × 13.15 mm |
| Mating plug, overall (Amphenol drawing) | AT06-2S: 28.4 long, 15.0 wide, 15.8 high | ATM06-2S: 27.7 long, 12 wide, 16.2 high with its latch |

**With Amphenol's plug models (user, 2026-12-09: "Get the plug models"; `joint-study/mate.py`): neither
plug touches an 11 mm wall without a pocket.** Each plug was turned latch up, centred in its shroud
and pushed in until the connector's pins meet its front face, then 3 mm further (the models' plugs
are closed at the front; a real one takes the pins and may seat deeper):

| | AT06-2S in an output connector | ATM06-2S in a T1S connector |
|---|---|---|
| Pins meet the plug's front | 14.75 mm inside the shroud's mouth | 13.00 mm inside |
| Plug stands out of the 11 mm wall | 17.6 mm (14.6 if 3 mm deeper) | 14.3 mm (11.3) |
| Latch above the cutout's top only from | 11.4 mm outside the wall (8.4) | 9.2 mm outside (6.2) |
| Latch's highest point, to press | 15.1 mm outside the wall (12.1) | 12.1 mm outside (9.1) |
| Nearest the plug comes to the wall, no pocket | 0.80 mm | 1.34 mm (1.31) |

- The plug goes inside the shroud and the latch only rises above the cutout well outside the wall,
  so **the pockets are not needed for the plugs to mate or to be unlatched**, by the models.
- Not covered by the models: a thick fingertip beside six plugs in a row (the pockets would not
  help there either), boots or backshells on the cables, and the uncompressed seals.
- TE's application specification 114-151046 for the Deutsch equivalents (DT13/DT15 headers) says
  "Recommended panel thickness is 6.25 [.250] max." That is TE's figure for TE's part; Amphenol's
  drawings give no panel thickness. 11 mm is outside it; why TE sets it is not stated.
- The flange screws (#6-19 thread-forming, from outside into the connector's flange) need to be
  8 mm longer through an 11 mm wall, or sit in a counterbore.

Sources: Amphenol drawings AT06-2S-XXX rev. A5 and ATM06-2S-XXX rev. A3 (amphenol-industrial.de),
read by a research agent from the drawing images; TE 114-151046 rev. A section 3.11; Amphenol's
customer STEP files c3d-at06-2s-01-000.stp and c3d-atm06-2s-01-000.stp from the same product pages,
in `build/joint/plugs/` (not in git, and not yet in the vendor documents repo). The earlier reading
from the drawings alone, that the ATM06's latch might foul the wall, was wrong: the latch is low
where it passes the wall. A printed wall piece with a real connector and plug would confirm it.

**Walls flush with the connectors' ends (user's question, 2026-12-09): it works by the models, and
the user adopted it ("Yes, make them flush"): see "What is modelled".** `mate.py` also tries a wall whose outer face is at the connector's furthest point:

| | Front wall, output connectors | North wall, T1S connectors |
|---|---|---|
| Wall thickness for flush | 14.79 mm (3.79 more than now) | 12.90 mm (1.90 more; flush with the latch tab, the shroud's mouth 2.4 mm inside) |
| Nearest the plug comes to the wall | 0.80 mm | 1.32 mm (1.29 if seated 3 mm deeper) |
| Latch above the cutout's top only from | 7.6 mm outside the wall (4.6) | 7.3 mm (4.3) |
| Latch's highest point | 11.4 mm outside (8.4) | 10.2 mm (7.2) |
| Plug stands out | 13.9 mm (10.9) | 12.4 mm (9.4) |

What it would change: the case 138.7 mm deep instead of 133.0 (253.7 wide as now); about 57 cm³ more
aluminium (arithmetic, not modelled); the front wall, north wall and side walls three different
thicknesses, so the lid's edge and screw line need a decision there; the connector flange screws
through 14.8 and 12.9 mm of wall; TE's 6.25 mm note further off.

**Bench-only parts (user, 2026-12-09):** the bring-up header J402 is never fitted on a board that
goes into the enclosure, so it is left out of the board's STEP export, the pictures and the fit
check (`scripts/bench_only_parts.txt`). Earlier results above that say "J402 apart" were made with
it in; without it the lid clears every part.

**On the site (user, 2026-12-09):** `docs/src/mockups/node60-case.html` shows the current case in 3D
beside the enclosure options mockup, with the same controls (lid, walls, plugs, lift lid, labels,
assembly, views, each cable plug's direction and the clearance check). The case and board come from
`export_web.py`'s meshes (`docs/public/models/node60-case.bin` and `.json`, about 2 MB, committed);
the lid receptacles, plugs and cables are drawn as the mockup draws them. After the model or the board
changes: `python3 mechanical/build.py && python3 mechanical/board_step.py`, then
`freecadcmd mechanical/export_web.py`, then commit what it wrote.

**Each two-piece case has the same page since 2026-12-16 (user):** `node60-two-piece-1.html` to `-5.html`, linked from one
another and from the Enclosure options page. `node60-case.html` is the template; `docs/src/mockups/case-pages.mjs` holds
what differs (words and how the pieces move), and `docs/scripts/wrap-mockups.mjs` writes the six pages. `export_web.py`
meshes the two-piece bodies from `two-piece/step/` and the O-ring or silicone from `two-piece/seals.py`; the board's
meshes are in one file that all six share (`node60-board.bin`).

**Since 2026-12-10 the band's and the hood's upright walls are 2.5 mm, not 3 (`riser_t`, Claude's
figure; the outside is unchanged):** 0.50 mm beside the T1S connectors, 0.87 mm behind them, 0.70 mm
behind the output connectors; above them 1.62 and 0.99 mm as before. Before that:

**How close the case is to the connectors (user's question, 2026-12-09; `checks/connector_clearance.py`):**
it cannot get closer. Above the output connectors 1.62 mm, behind them 0.20 mm; above the T1S pair
0.99 mm, behind 0.37 mm, **beside them 0.00 mm** (the hood's inside is exactly the two flanges wide:
that needs loosening, not tightening). The only slack is 5.0 mm between the outer output connectors
and the side walls, which the board's width sets.

**Inside corner radii (user, 2026-12-09: "Yes, add radii"): done where no design decision is needed.**

- **Connector cutouts** (through 14.8 and 12.9 mm of wall): the slot's corners as Amphenol's
  drawings have them (AT13 four R4.32; ATM13 two R4.00 by the board), every other inside corner
  R1.5 (`cutout_small_r`, Claude's) where the drawings give R0.76 and R0.80 for a thin panel. The
  slot's rounded corners run into the key, as on the drawing. The connectors and the board still
  pass (`check_fit.py`).
- **The hood's two inside corners:** R3 (`inside_r`, a 6 mm cutter). The T1S flanges' own corners
  are R7.6, so they clear.
- **The tub's two front cavity corners: R4.5 (`cavity_r`), since the board's corners were rounded to
  R5 for it on 2026-12-10** (user: "round or chamfer the board corners";
  `placement/2026-12-10-board-corners/`). The board still comes no nearer the tub than the 0.50 mm
  front gap. Before that: The board's square corner sits
  0.85 and 0.50 mm from the walls there, so the largest radius that clears it is R2.27, and the
  corner is 37.7 mm deep: JLCCNC's rule (depth / 10 + 0.5) asks R4.3. Ways out: round or chamfer
  the board's four corners by about 4 mm (a board change, before it is ordered); accept R2 and a
  long thin cutter; or more room round the board (a placement change). A relief drilled into the
  corner does not work: it would cut the gasket's seat on the wall top or the output connector's
  seal face.
- **Not modelled:** the gasket groove's corners (the cutter's path). (The valleys where a hipped block met
  the band or the hood are rounded since 2026-12-12, and the blocks end in cones.)

