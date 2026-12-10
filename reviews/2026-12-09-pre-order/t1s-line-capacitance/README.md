# T1S DC-block capacitors in 1206, and the line's capacitance (2026-12-09)

Finding 6 of the pin-level datasheet check: C511 and C512 are 1206 where Microchip lists 0805. Looking at what
the larger pads cost led to two things nobody had checked: how much capacitance the board's own copper puts on
the T1S line, and the copper under the common-mode choke. Nothing on the board or schematic was changed.

## The capacitor size

**What the board has.** C511 (P) and C512 (N): Murata GCM31C5C2A104JE02L, 100 nF ±5 %, 100 V, C0G, 1206, on the
top side at (156.2, 47.45) and (153.8, 47.45), pads 1.2 × 1.8 mm.

**What the documents say.**

- Microchip AN1718 rev. D (DS60001718D), Tables 1-1 and 1-2: "C1, C2: CAP, 0.1 uF, 100V, 0805 (2012 metric)",
  with the note "Components with a specific size listed, ex. 1206 (3216 metric) have been chosen specifically
  for EMC Susceptibility mitigation. Please do not deviate from these sizes." The same note's text on the
  capacitors says they "should be sized according to the application's EMI/EMC and system requirements". No
  dielectric is named, and no reason is given for any one size.
- OPEN Alliance 10BASE-T1S Implementation Specification V1.0, the table under Figure 4: C1, C2 100 nF, tolerance
  ≤ 10 %, voltage ≥ 50 V (100 V recommended for 48 V systems, 50 V "sufficient" for 12 V). Its footnote 2 says
  the semiconductor maker's definitions for the external parts are to be followed, which points back to AN1718.
- Microchip's EVB-LAN8670-RMII schematic (rev. 4) shows C200/C201 as "0.1uF" with no size or dielectric.

**Why the board has 1206.** The schematic was drawn with 100 nF C0G in 0805. When every passive became a
library part (commit `3812e6b`, 2026-10-23) the rule was "the drawn package, else the next larger", and the
library had no 100 nF C0G in 0805. There is none to have: DigiKey's parametric search on 2026-12-09 lists no
100 nF C0G/NP0 capacitor in 0805 at any voltage (the largest is 68 nF, 100 V, not AEC-Q200), against 161 in
1206. So a part that meets Microchip's "0.1 uF, 100 V, 0805" is X7R-class, and the choice is between Microchip's
size and the C0G dielectric, not between two sizes of the same part.

**What the size changes here.**

- Pad capacitance: 1206 pads put 0.15 pF more across the line than 0805 pads (`line_c.py`).
- Dielectric, if the size followed Microchip: X7R, ±10 % and up to ±15 % more over temperature, against ±5 %
  and flat for C0G. A mismatch between the two capacitors unbalances the pair; at 100 nF the capacitor is
  1.6 Ω at 1 MHz against 50 Ω per leg, so the effect is small either way.
- What Microchip's note is protecting is not stated, so whether a 1206 C0G part does as well in an immunity
  test as the 0805 part Microchip tested is not known. It is for the EMC gate.
- Changing to 0805 moves the four capacitor pads on the hand-laid T1S line (pad centres 2.9 mm apart become
  1.75 mm): about 0.6 mm of track added at each pad, the same on both lines.

**Parts, observed at DigiKey on 2026-12-09.**

| Part | What | Stock | Price at 1 | In the library |
|---|---|---|---|---|
| GCM31C5C2A104JE02L (fitted) | 100 nF C0G 100 V 1206, AEC-Q200 | 230 (Mouser lists it, no figure) | $0.69 | yes |
| GRT31C5C2A104JA12L | the same ratings, Murata GRT, AEC-Q200, same pads | 1,626 | $0.64 | no |
| CGA5L2C0G1H104J160AA | 100 nF C0G 50 V 1206, TDK, AEC-Q200, same pads | 75,784 | $0.80 | no |
| CGA4J2X7R2A104K125AA | 100 nF X7R 100 V 0805, TDK, AEC-Q200 (C514 is this part) | 45,898 | $0.18 | yes |

The fitted part's stock is thin (230); five boards need ten.

## Found on the way 1: the board's copper against the capacitance budget

DEC-012 rev. C adds up the parts on the line (PHY, choke, four ESD diodes) at data sheet maxima: 20.5 pF of
OPEN Alliance's CMDI ≤ 25 pF, "about 4.5 pF" left for the connectors, the trunk and the PHY stub. That 4.5 pF
was never compared with the copper. `line_c.py` estimates it from the board (`line_c_end.txt`,
`line_c_drop.txt`):

| Board copper, per line to the planes | pF |
|---|---|
| Two connector pins (J903, J912): a 2.2 mm pad on every layer, 0.15 mm from all four planes | 6.5 |
| Tracks: 43 mm on F.Cu and 7 mm on B.Cu at 0.165 mm, 0.14 mm over In1 / In4 (62 Ω, 92 fF/mm) | 4.4 |
| SMD pads: C511 or C512 (2 pads, 1.05), K501 (2 pads, 0.9), the fitted termination resistor (0.6), choke, PHY, ESD | 3.0 |
| Two vias | 1.3 |
| **Per line** | **15.3** |
| **Across the line** (the two lines in series, plus 0.2 pF for the coupled runs) | **about 7.8** |

So the node comes to about **28 pF at data sheet maxima** (20.5 + 7.8) against 25 pF. The estimate is rough:
tracks about ±15 %, pads ±30 % (a 20 % fringe allowance is in), pins and vias ±50 % (Johnson and Graham's via
formula, which was not made for a 2.2 mm pad 0.15 mm from a plane; a coplanar-edge estimate gives 0.7 pF per
plane where it gives 0.8). With the parts at typical values the total is lower, and TDK publishes no
capacitance class for the choke (the open risk in DEC-012).

**How much it matters.** OPEN Alliance gives 25 pF as a recommended target, valid for 8 nodes on 25 m, and says
more nodes need less. A segment with fewer nodes has room. But the board has no margin where the record says it
has 4.5 pF, and AN1718 section 2.0 says of these traces that "keeping capacitance low is more critical than
maintaining exact impedance" and builds its own board without a reference plane under them.

**What can be had back without moving a track** (estimates, same script):

| Change | Across the line |
|---|---|
| Open all four planes to 1.0 mm round each of the four connector pins (0.5 mm: 2.2 pF). Nearest other copper is 0.9 mm from a pad edge (a GND via at J912 pin 2); In2's nearest track is 1.28 mm away | about −2.7 pF |
| Cut In1 away under the four C511/C512 pads (the next plane, In2's ground flood, is 0.75 mm down) | about −0.5 pF |
| The same on In4 under K501's four line pads and the four termination resistor pads | about −0.6 pF (not in the script; by the same ratio) |
| C511/C512 in 0805 | −0.15 pF |

The first three together bring the node to about 24.5 pF at data sheet maxima. Opening In1 under the whole
trunk would take about 1 pF more and raise the pair's impedance well above 100 Ω; not proposed.

## Found on the way 2: copper under the choke

AN1718 section 2.0, item 6: "An all-layer void underneath the CMC (L1) should be used to prevent any coupling
from the CMC core and coils to/from the internal planes and traces." The project's own records repeat it as a
layout rule (DEC-012 "no copper in any layer under the choke", DEC-017, placement decision D05), but no rule
area was ever drawn for it and the board does not have it. Under FL501's body (x 153.75 to 156.25, y 42.9 to
46.1, bottom side) there is:

- GND fill on In1, In2 and In4 and 3V3_MAIN fill on In3, unbroken;
- GND pour on B.Cu between the choke's pads, and on F.Cu over its north half;
- two GND vias at (154.5, 44.8) and (155.6, 44.8);
- `T1S_WAKE_IN_MCU` on In2.

This is not a capacitance matter (the choke's pads are 0.5 pF of the table above). Planes under a choke couple
its two sides to each other and to ground, which lowers the common-mode rejection it is there for. How much
is not something this review can compute; Microchip states the rule without a number. A void in the fills of
all six layers under the body needs the two GND vias moved or deleted and leaves the In2 track crossing it
(moving it means re-laying a line that was hand-routed on 2026-12-07).

## Options

1. **Capacitors: keep 1206 C0G and record the deviation (my recommendation).** Add the reason to DEC-012 and
   to the schematic note. Consider adding GRT31C5C2A104JA12L or the 50 V TDK part to the library as alternates
   on the same pads, since the fitted part has 230 in stock.
2. **Capacitors: change to 0805 X7R 100 V** (CGA4J2X7R2A104K125AA, in the library): Microchip's size to the
   letter, 0.15 pF less, a wider tolerance, and four pads moved on the T1S line.
3. **Capacitance: open the planes** round the four connector pins, under C511/C512 and under the relay's and
   termination resistors' line pads: rule areas only, no track moved, about 3.8 pF back. My recommendation is
   to do this before ordering, on a copy first, with DRC, the plane-piece check and the T1S and RMII checks.
4. **Choke: void the fills under FL501** on all six layers, moving the two GND vias; the In2 track either
   stays (a partial void) or is re-laid. Microchip asks for it and so do DEC-012 and DEC-017.
5. **Leave the copper as it is** and let GATE-NET-02 measure the node; correct DEC-012's "about 4.5 pF left"
   to say the copper is estimated at 7.8 pF.

Whatever is chosen, DEC-012's capacitance table needs the copper's line.

## Not checked

- IEEE 802.3cg-2019 clause 147.9.2 (AN1718 quotes 15 pF from it); the standard was not read.
- Mode conversion or immunity of a 1206 C0G against an 0805 X7R part; no data from Microchip.
- The connectors' own capacitance (pins in the housing) and the solder mask's effect on the tracks.
- What the In3 3V3_MAIN plane and In2's ground flood look like after the openings (piece counts); that is part
  of doing option 3.
- Mouser's and Newark's stock figures (the lookup returned the listings without them).

## Outcome (user, 2026-12-09)

Option 3 was done ("Yes, open the planes", then "Yes, land them"): the openings are on the board, run
`placement/2026-12-09-t1s-plane-openings/`. Board copper about 3.6 pF across the line, node about 24.1 pF at
data sheet maxima. The capacitors stay 1206 C0G (option 1), recorded in DEC-012 rev. D. `line_c_end.txt` and
`line_c_drop.txt` here are the board before the openings; the run folder has it after. Option 4, the void under
the choke, landed the same day too (`placement/2026-12-09-choke-void/`).
