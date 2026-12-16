---
id: DEC-032
title: "Case joint: thick walls flush with the connectors, 8 mm floor, locating lip, sloped shoulders"
status: accepted
date: 2026-12-09
revision: B
page: subsystems/enclosure
requirements: [REQ-QUAL-001]
parts: [AT13-2P-BM04, ATM13-2P-BM04, SLPRATPSR, SLPRATPSB]
gates: [GATE-HAR-01, GATE-THM-02]
rejected:
  - option: Keep version 15's 3 mm walls and outline
    reason: "Nothing can screw the lid or the north panel on: the board leaves 0.85 mm at the sides and 0.5 mm front and back, and the front wall has 2.1 mm between the output connectors' seals, so an M4 has nowhere to go inside the outline."
  - option: A screw rim round the top edge only, on 3 mm walls
    reason: "Modelled and compared. It carries the same screws for less aluminium; the user preferred walls thick all the way down."
  - option: Top and north wall as one piece
    reason: "The cover has to come down 13.4 mm north of its place and slide south over the T1S connectors; its hood hits both connectors on the way, whatever the wall thickness."
  - option: Relief pockets thinning the wall to 3 mm round each connector
    reason: "Modelled first, then removed: Amphenol's plug models, seated in the connectors, clear a full-thickness wall, and the pockets left 0.1 mm webs between the output connectors."
  - option: A rib under the floor's north edge, or a sill inside it, for the north panel's lower screws
    reason: "The rib stops the case sitting flat; the sill leaves 0.79 mm under the board's bottom-side parts on the way in and puts an M3 in 5.5 mm of metal. The user chose a thicker floor."
  - option: The T1S hood as part of the north panel
    reason: "It levels the lid's seal on the north side but leaves the two steps at the raised band, and its ledge is only 4.7 mm thick where it passes over the GND busbar."
  - option: Leave the lid's seat stepping up on vertical faces
    reason: "The lid screws pull down and squeeze nothing on a vertical face, however deep the wall is."
---

## Context

DEC-025 fixed the board, the connector placement and the enclosure's inside (version 15), with an assumed 3 mm wall and floor and nothing said about how the three pieces of the case (tub, lid, removable north panel) are fastened or sealed. When the case was modelled in FreeCAD on 2026-12-09 it turned out that version 15's outline has no room for a single screw.

The user worked through the options on models that day: a rim against thick walls, a locating lip, a one-piece cover, the floor, the connector pockets, the seal line. Each was built as a solid and checked against the board with every part's 3D model (`mechanical/joint-study/`).

## Decision

Version 15's inside, board and connector placement stay as DEC-025 has them. The case round them is:

- **Side walls 11 mm**: version 15's 3 mm wall plus 8 mm outward, which puts an M4 on a line 4 mm outside the old wall.
- **Front wall 14.8 mm and north panel 12.9 mm**, each as thick as its connectors are long, so the six output connectors and the two T1S connectors end flush with the outside. No pockets round them.
- **Floor 8 mm**, grown downward, so the north panel's lower screws go into its edge and the bottom stays flat.
- **Three pieces**: tub (floor and three walls), lid, north panel. The north panel stays separate because the T1S connectors pass through closed cutouts in it.
- **A locating lip** under the lid, 2 × 2.5 mm (3 × 4 mm since 2026-12-15, 0.2 mm from the walls, with R3 inside corners and a 0.5 mm lead-in), inside the side walls and the north panel. It holds the lid in place before the screws go in.
- **Sloped shoulders**: where the lid's seat climbs from the low level to the raised band (on each side wall) and to the T1S hood (on the north panel), wall and lid slope, 45° on the side walls and 60° beside the hood (50° until 2026-12-11, when the user had the hood's slopes made steeper so they end 5.35 mm closer to the T1S connectors), so one gasket groove runs all the way round and the lid screws squeeze it. Each slope starts at the outer edge of the band or the hood, the lid's block over it slopes away on its other side too (a 60° hip until 2026-12-12, a quarter cone of the same reach since, so it stays clear of a battery plug pointing outward), and the top edges of the band and the hood had a 2 mm chamfer (rounded since 2026-12-12), so no ledge or square end is left to machine.
- **M4 screws**: 19 for the lid, 9 for the north panel.
- **The lid's outside rounded** (2026-12-12, user: "smooth curves just like you just made the wall slopes", then "make these areas look better and smoother"): R7 on each slope's upper edge and foot, as the wall top under it, and R4 on the band's and the hood's top edges (in place of the 2 mm chamfers), the hood's outer corners and where each block meets the band or the hood, all one Fusion fillet so the corners blend. The same day the user chose cone ends for the blocks over the hips ("Option 2 is plan of record", after the two were built side by side): each block ends in a quarter cone from the slope's top corner, tangent to the slope, its foot the hip's footprint, so no clearance changed.
- **Machining** (2026-12-12, user: "the notes plus 0.5 mm chamfers in the model"): every sharp outer edge of the closed case is chamfered 0.5 × 45° (no more for the north panel, whose side screws' heads come within 0.5 mm of its sides), and the drawing carries notes for the shop: edges broken, the groove deburred only, its bottom corners R0.1 to R0.4, the sealing faces Ra 0.8 µm, the M4 threads countersunk. Further 3D rounds were not added: the slopes, cones and rounds already need a ball-end cutter and are the main machining cost.
- **Receptacle screws** (2026-12-13, user): under each SurLok receptacle one solid 26 × 26 mm pad replaces the four Ø8 columns, and the receptacle's four M4 screws go into blind holes tapped in the aluminium from the top, 5 mm of thread with metal left under each, so no screw hole opens into the cavity.
- **The gasket** (2026-12-12, on the user's word; every figure Claude's, from Parker's O-Ring Handbook, Design Chart 4-2): a 1.78 mm O-ring cord (silicone 70 Shore A suggested) in a groove 2.65 mm wide and 1.32 mm deep cut into the tops of the tub and the north panel, one loop about 729 mm long, 1 mm in from the cavity. The lid lands metal on metal beside it, so the groove sets the squeeze: 26 % nominal, 19 to 32 % at the tolerances. The groove's depth is measured across the surface on the slopes too, and each slope's two knees are rounded to R7 (wall and lid alike) so the cord is squeezed the same through them. The groove's corners in plan are R5.5 inside; for that the north panel now rounds the cavity's two north corners to R4.5, as the tub's front ones are. Since 2026-12-14 (user: the panel's corner fills thinned to a feather edge against the tub, which a shop cannot make well) the tub and the north panel meet on one flat face 6 mm south of the cavity's north face: the tub's floor and walls end there and the panel carries a 6 mm strip of floor and wall stubs with both rounded corners in it, so the groove crosses the joint on the straight. The panel's screws are 6 mm longer for it. No standard ring is that size (AS568 -0xx ends at 133 mm inside diameter), so the ring is cord joined into a loop, from an O-ring supplier; no JLC company offers a ring, cord or dispensed gasket that covers −40 to +125 °C.

Outside the case is 253.7 × 138.7 × 49.7 mm (version 15: 237.7 × 117 × 44.7), about 688 cm³ of aluminium in the three pieces, roughly 1.9 kg. The model was `mechanical/node60-enclosure.FCStd` and is in Autodesk Fusion since 2026-12-11 (`mechanical/node60-enclosure.f3d`); the [3D page](../../mockups/node60-case.html) shows it.

## Consequences

- **DEC-025's outside dimensions no longer hold.** Its board, placement, busbars and inside heights do.
- **The drawings on the enclosure pages show version 15's inside and placement**, with its 3 mm walls. They are still right for the connector positions, the panel cutouts and the busbars; the outline and wall thickness are this decision's.
- **The connector flange screws** (thread-forming, from outside into each connector's flange) pass through 14.8 and 12.9 mm of wall, so they are longer than for a 3 mm panel or need a counterbore. Not designed.
- **TE's application specification 114-151046** recommends a panel of 6.25 mm at most for the Deutsch equivalents of these connectors, without giving the reason; Amphenol's drawings give no limit. Amphenol's plug models clear the thick walls by 0.8 mm (output plug) and 1.3 mm (T1S plug), with both latches rising only 4 mm or more outside the wall. Confirm on a printed wall piece with real connectors and plugs (GATE-HAR-01's samples).
- **The T1S panel cutout was corrected** in `scripts/enclosure_geometry.py`: a 17.60 mm slot with a 14.00 mm key (the two widths had been swapped).
- **Weight and heat**: about 1.8 kg of aluminium round the board changes the thermal picture for GATE-THM-02, in the node's favour.
- **Machining:** 60° slopes on all four were modelled in the user's machining review the same day (11.8 mm long where 45° and 50° are 20.5 and 17.2) and not taken; on 2026-12-11 the user took 60° for the two slopes beside the hood only. (Before the gasket was designed, a gasket on a 60° slope would have got about half of the screw's squeeze; with the groove's depth measured across the slope and the lid landing metal on metal, every slope squeezes the cord the same.) The sloped faces need the part tilted or surfaced with a ball cutter, on all three pieces. The case is within 0.5 to 1.6 mm of every connector (1.6 mm above the output connectors, 1.0 mm above the T1S pair, 0.7 and 0.9 mm behind them, 0.5 mm beside the T1S pair), so nothing can move closer. The upright walls of the band and the hood are 2.5 mm for that; at 3 mm the hood was exactly as wide inside as the two T1S connectors.
- **Still not designed**: the seal between the north panel and the tub and where it meets the lid's gasket at the two north corners (along the floor's edge only 2 mm is left between the panel's screws and the cavity floor); the ring's supplier and joint; masking the groove from the anodize (JLCCNC has no masking option: mark it on the drawing); threads or inserts; how the board is held (it has no mounting holes); a vent; mounting to the vehicle; every radius. Inside corner radii are in on the connector cutouts and the hood; the tub's two front cavity corners are R4.5, for which the board's outline corners were rounded to R5 on 2026-12-10. The lip's size is a first figure from the study and may change. The lid screws were 19 from the study until 2026-12-12, when the user had them made 22 for the seal (Claude's layout): evenly spread along the gasket, 18 to 42 mm apart where they were 10 to 67 mm, one either side of each slope, one at each north corner, and the hood's three clear of the T1S connectors' cutouts, which two of the old ones nearly broke into.
- **A printed case** needs a wider rim for M4 inserts (about 11 mm) and looser fits than the machined one; not modelled.
