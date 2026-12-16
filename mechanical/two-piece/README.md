# The case in two pieces: five designs (2026-12-16)

The user asked what the case would look like in two pieces instead of three, with that ahead of every other requirement,
the O-ring included, then for both proposals to be built, then for versions without an O-ring, and for those to be built
too ("Build both versions 3 and 4. Keep versions 1 and 2. Don't delete them."). Each is a Fusion design of its own beside
`node60-enclosure` (the three-piece case, untouched), with the board linked. **None is chosen.** Every figure is
Claude's. Frame: the enclosure's (x east, y north, z up, mm).

1, 2 and 5 have an O-ring, 3 and 4 a liquid gasket (silicone).

| | Option 1, sliding cover | Option 2, clamshell |
|---|---|---|
| Fusion design | `node60-two-piece-cover` | `node60-two-piece-clamshell` |
| Lower piece | Tub: floor, front and side walls (459 cm³) | Tray: floor and a rim to z 15.98 (438 cm³) |
| Upper piece | Cover: lid and north wall (263 cm³) | Shell: lid and all four walls (270 cm³) |
| Aluminium | 1.95 kg | 1.91 kg (three pieces: 1.97 kg) |
| Case screws | 15 down, 9 through the north wall | 20 down (10 of them about 35 mm long) and 2 pins |
| O-ring | one loop, over the walls and down the north end; squeezed all round | one flat loop; nothing presses on it under the eight connectors |
| Connector seals | squeezed face-on, as today | rubbed 20 mm down the walls, and they bridge the joint |

## Option 1: tub and sliding cover

**Assembly.** The board goes in as today (lowered 15.1 mm north of home, slid south). The cover is lowered 13.4 mm north of
home and slid south onto the T1S connectors, held 0.8 mm high so it clears the cord (two 0.8 mm strips on the side walls'
outer edges would do; no tool is designed). The nine screws through the north wall pull it home and squeeze the end of the
O-ring; the lid screws then pull it down the last 0.8 mm. The north wall's holes are slots for that.

- **The north wall is a flat plate** (joint at y 114). The three-piece panel's strip of floor and walls would come down on
  the T1S connectors, which stand out past it, so it stays with the tub.
- **Hood 4 mm longer to the south** (`hood_ext`): its south wall has to start behind the T1S connectors. 2.8 mm is the least.
- **T1S cutouts 0.5 mm deeper** at the bottom (`t1s_drop`), for the last 0.8 mm down.
- **O-ring:** the side runs go over a rounded end (R7, as the slopes) and down the tub's north face, round two R5.5 corners
  and across a rib on the floor's edge (2.5 mm high, 2.3 thick, `end_rib_*`). The rib lifts the groove above the floor
  screws; at 3 mm thick the relay K501 caught it on the way in, by about 0.3 mm.
- **The slopes beside the hood are gone** (they carried the gasket from the lid's level to the hood's).
- **Hood corners:** lid and north wall now meet in an inside corner right beside the T1S flanges, which have 0.5 mm of room.
  The hood's side walls are cut back 1 mm over the last 10 mm (`relief_*`), so an R2.5 corner stays off the flange seals.
- **Lips** on the two side walls only, ending 10 mm before the north wall.

**Open:** the board's north edge has no ledge between the side blocks (a ledge on the cover would come 0.8 mm low as it
slides under); the T1S flange screws and the four M3 screws hold it. The last 0.8 mm down drags the cord across the floor
run and the T1S seals by that much. Screw lengths are not chosen.

## Option 2: tray and shell

**Assembly.** The board drops straight into the tray, the shell straight over it, screws from the top.

- **The joint is at the output cutouts' bottoms**, z 15.975, flat all round. Every cutout is open down to it with straight
  sides; the T1S cutouts, 1.6 mm higher, leave a gap that high under their shrouds, covered inside by the flange seal.
- **No slopes, steps or lips**; two Ø4 pins at y 69 locate the shell.
- **North wall screws** at x 37 and 70 from each side and one in the middle of the hood (the hood's outer two would cross
  the T1S flange-screw holes). Hood corners as option 1.
- **Ten long screws** through the band and the hood: 28.7 mm of shell over a hole drilled 6 mm, so a standard M4 x 35
  bottoms out by 0.3 mm; drill those about 1 mm deeper once screws are chosen.

**What is wrong with it:**

1. **The O-ring cannot seal the joint at the connectors.** Under each of the eight cutouts (about 18 mm each) nothing
   presses on the cord, and water there can creep along the 1 mm land inside it. It needs a dab of sealant at both bottom
   corners of each cutout (16 places), or sealant instead of a cord.
2. **The flange seals are rubbed** 20 mm down the shell's walls and 2 mm down the tray's rim while squeezed 1 mm, and each
   then bridges the joint. Whether Amphenol's seals survive that is not known; it needs a trial with real connectors.

## Why 3 and 4 have no O-ring

- **The metal beside an O-ring is its stop, not a seal.** What is unsealed on the three-piece case is the joint between
  north panel and tub (listed there as not designed).
- **A metal step alone does not seal.** Flow between parallel faces under 1 m of water for 30 min, 0.7 m of joint: with a
  0.01 mm gap about 94 ml through a flat 11 mm joint, 57 through a stepped 18 mm one; it goes with the gap cubed.
- **Joint rules:** Loctite, *Liquid Gasketing Design Guide*, section 6.1, for silicone: metal to metal, gaps 0.3 mm at most,
  5 mm of flange, 3 mm round bolts, inside chamfer 2 mm wide at 30 degrees (`seal_w`, `seal_d`), bead 2.5 +/- 0.5 mm, Ra
  0.5 to 8 um. A groove is not recommended. Screw lines stand 4.25 mm outside the cavity (`screw_in`) for the 3 mm.
- **For either:** the case must be cut open; a leak test per unit; about +20 / -22 kPa inside at 85 / -40 C if closed at 25 C,
  against 5 psi (34 kPa) for the potted connectors (BM04, drawing note 6): a vent membrane is worth having.

| | 3, wedge | 4, sealed clamshell |
|---|---|---|
| Fusion design | `node60-two-piece-wedge` | `node60-two-piece-sealed-clamshell` |
| Lower piece | Tub: floor, front and side walls (461 cm³) | Tray: floor and a rim to z 15.98 (435 cm³) |
| Upper piece | Cover: lid and north wall (260 cm³) | Shell: lid and all four walls (255 cm³) |
| Aluminium | 1.95 kg | 1.86 kg |
| Case screws | 15 down, 9 through the north wall | 20 down (10 of them M4 x 35) and 2 pins |
| Sealant | one bead, about 730 mm long | the same bead, and a ring round each of the eight connectors, about 9 ml in all |
| Connector seals | squeezed face-on, as today | 0.2 mm of squeeze; the rings do the sealing |

## Version 3: wedge

The tub's top is one plane falling 14 degrees north (`wedge_t`) from z 39.3 at the front wall's inside face (`wedge_z`).
The cover comes down 13.4 mm north of home and slides south; the gap over the side walls closes from 3.2 mm to nothing
all along, and the flat north wall closes on the tub's end at the same moment. The two contacts do not fight: 0.1 mm of
error in the north wall opens the plane by 0.025 mm, which silicone takes.

What changed from the proposal, and why:

- **14 degrees, not 13.5, and the side rails 2.5 mm thick, not 3** (`rail_t`): the J911 and J902 plugs pointing outward
  clear them by 2.0 mm, not 1.0. Each rail is level for 9 mm at y 44 so a screw's head sits flat.
- **A step along the front** (`step_t`, 3 mm): the front wall stands up to the cover's top along its outer edge and the
  cover ends behind it, 0.3 mm short. The cover is 2.5 mm thick there (1.8 before) and covered, the bead that the cover
  pushes outward is stopped by the step, and the joint turns a corner before it reaches the outside.
- **The rails' inner parts are the locating lip:** they hang 0.2 mm inside the side walls over the slope (`rail_gap`).
- **The cover's inside front edge is broken** (1.3 mm), so it passes the output headers by about 0.6 mm, not 0.3.
- **R1.5 in the cover's north corner** (`end_fillet`), the tub's edge broken 2 mm to miss it.
- **The joint's broken edge goes on round the north end**, over the side blocks and along the floor's rib.

**Open:** the cover slides its last 10 mm with the faces on the wet bead, across it at the front: a trial with real
sealant. The board's north edge has no ledge between the side blocks, as version 1. The rails' inside corners at the
band are drawn sharp.

## Version 4: sealed clamshell

Version 2 with a plain flat joint. The shell comes straight down on the bead; then each connector gets a ring of silicone
in a recess from outside, across the joint.

What changed from the proposal, and why:

- **The recess is 6.6 mm deep at the T1S pair** (`moat_d_t1s`), not 3.5, and is filled only 3 mm: ATM13's shroud is a closed
  tube only from 3.55 mm behind its face (sliced from Amphenol's model), so a ring at the face would run into the plug's
  opening. The silicone has to stop 3.6 mm short of the wall's face there. AT13's shroud is closed all the way; its
  recess is 3.0 mm deep (`moat_d`) and filled flush. No ring touches a plug.
- **The bead has to turn outward at each cutout** to meet that connector's ring, on both sides, 16 places: run inside the
  screws only, water could pass from the joint into the cutout behind the ring. There is 7 mm of face for it.
- **Over the board the front and north walls stand 0.8 mm back** (`seal_back`) as one wider pocket with the cavity's own
  corner radius.
- **The front screws moved out to 5 mm, the north ones to 8 mm,** from the cavity, for 3 mm of face beside the chamfer.
- **Thread holes 8 mm deep** (7 of thread), so a standard M4 x 35 does not bottom.

**Open:** silicone's adhesion to the connector housings ("thermoplastic" on the drawing); eight rings by hand on two
faces, and the two T1S ones filled to a depth; less hold from the flange screws, whose heads must be #6 socket heads
(5.7 mm) to fit the recess; 1.15 mm of wall between the hood's middle screw and the T1S recesses.

## Version 5: wedge with an O-ring

The user, same day: "could you make another version - the wedge shape but using an o-ring". Fusion design
`node60-two-piece-wedge-oring`: tub 462 cm³, cover 258 cm³, 1.94 kg; 15 screws down, 9 through the north wall.

**The wedge suits an O-ring.** The cover slides on at its own height with the slope open, and first touches the cord (at its
thickest, 1.86 mm) 2.2 mm from home at the front, 3.4 mm along the gentler slope and 0.5 mm at the north face. So nothing
has to hold it up on the way, as version 1 needs (0.8 mm), its screw holes are plain, and no last drop drags the cord and
the T1S seals. It opens again with the screws, as 3 does not.

- **Two slopes, not one plane** (`bend_y`, `end_z`): 14 degrees to y 62, then 9.3. The cord turns over the north edge (R7,
  5.95 mm of height) and then round the corner at the floor (R5.5 inside, from z 10.0), one after the other, so the top
  must end at z 16.1; one plane to there would lift the side rails into the J911 and J902 plugs. The slopes meet in an R60.
- **Groove** 1.32 deep square to the surface, 2.65 wide (2.73 along the slope at the front), 1 mm from the cavity; the north
  end, floor rib and floor screws as version 1.
- **The front step, side rails and their inner parts** as version 3, the rail's level place at y 47 and the third side screw
  at y 84. The cover's inside front edge is broken 0.9 mm, not 1.3, so its flat reaches past the groove; it passes the
  output headers by about 0.5 mm.
- **North corner screws at z 1.5 and 7.5**, under the north edge's round: at 10, as version 1 has them, a sliver of the cover
  stood across the hole (found by `compare.py`).

**Open:** the cover drags the cord sideways across the front groove for its last 2 mm: a trial. The board's north edge has no
ledge between the side blocks, as 1 and 3. J911 and J902 plugs pointing outward clear the rails by 1.9 mm. The O-ring's
supplier is not chosen (a loop of about 730 mm).

## Narrowed to 1 and 5 (user, 2026-12-16)

"I have narrowed down my decision for the case to either the sliding cover or the wedge with O-ring." Print files for a
trial of both: `../print/TWO-PIECE.md`. **Found while comparing them: the wedge's cover is stopped twice at once.** Slope and
north wall close at the same moment, and the slope has leverage: with the tub's top 0.05 mm high the cover stands 0.31 mm
off the north face, at 0.1 mm 0.61 mm, more than the cord's whole squeeze (0.46). Version 1 only stands that much higher.
Before 5 is made, its cover needs a little play on the slopes (about 0.1 mm), so that the north wall always closes first and
the top screws take up the rest; the Fusion design does not have it yet. About 450 mm of 5's 720 mm of groove lie on slopes,
about 50 of 1's 729; 1's top screws are all one length (4 mm of cover), 5's need three.

## Files and checks

`variants.py` parameters, `model.py` (1, 2), `model_liquid.py` (3, 4) and `model_oring.py` (5) the Fusion features, appended to
`../fusion/model.py`, `build.py` runs them, `reference.py` (1, 2), `liquid.py` (3, 4) and `wedge_oring.py` (5) the same cases as plain FreeCAD
solids built separately, `compare.py` one against the other, `check.py` the assembly and the O-ring, `check_liquid.py`
the assembly of 3 and 4, `seals.py` the O-ring and silicone shapes for the site's 3D pages. `step/` holds each body, `*.f3d` each design with its board link.

    python3 mechanical/two-piece/build.py cover            # clamshell, wedge, sealed, wedge_oring; --scratch, --create, --rebuild "why"
    freecadcmd mechanical/two-piece/reference.py
    NODE60_CASE=cover freecadcmd mechanical/two-piece/compare.py
    NODE60_CASE=cover freecadcmd mechanical/two-piece/check.py          # after board_step.py and params.py
    freecadcmd mechanical/two-piece/liquid.py                           # 3 and 4
    NODE60_CASE=wedge freecadcmd mechanical/two-piece/check_liquid.py   # or sealed; NODE60_REF=1 takes liquid.py's solids

1 and 2, on the Fusion bodies (2026-12-16): they match the reference but for the outside rounds and chamfers. Every
assembly step, sampled each 0.2 to 2 mm, touches nothing but the connectors' seals. Gland depth is 1.3200 mm at every
point where something presses on the cord (452 points round the whole loop for option 1). SurLok plugs 3.09 mm, cables
4.01 mm from option 1's cover. Planted faults are found. Fusion's own fit check finds only the eight seals.

3 and 4, on the Fusion bodies (2026-12-16): both match the reference but for the outside rounds and chamfers, the wedge
cover's R1.5 corner and the broken edge round the wedge tub's two front corners (19 mm³), which the reference leaves out.
The pieces meet with no overlap, and at home the wedge's faces with no gap. Every step touches nothing but the seals; plugs 2.02 mm
from the wedge (J911, J902 outward), 3.09 mm from the sealed clamshell. Planted faults are found. Fusion's own fit check
finds only the seals: 8 overlaps for 3, 16 for 4 (each seal against both pieces).

5, on the Fusion bodies (2026-12-16): matches its reference; the gland is 1.3200 mm at all 452 points round the loop, each with the
cover on it; every step touches nothing but the seals; plugs 1.90 mm (J911, J902 outward); planted faults are found;
Fusion's fit check finds only the eight seals.

Not checked for any of the five: bringing the pieces together by hand, the seal itself, strength, machining quotes. No drawings
or print files were made for them. Each has a 3D page on the site (`docs/src/mockups/case-pages.mjs`).
