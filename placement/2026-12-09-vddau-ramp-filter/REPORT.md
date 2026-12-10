# Ramp filter on VDDAU_AON: R301 49.9 Ω and C312 22 µF (2026-12-09)

The user's decision of 2026-12-09 ("Yes, fit it now") on finding 2 of the pin-level datasheet check. The reasons
and the numbers are in `reviews/2026-12-09-pre-order/vddau-ramp/README.md`: Microchip asks for a supply ramp of
300 µs/V or slower at the LAN8670, and U301, which has no soft start, charges the rail at 3 to 13 µs/V.

## Status

Done: C312 and R301 are on the schematic and the board. The 49.9 Ω part came with
karlTbowers/dropout-kicad-library pull request 57 (merged by the user on 2026-12-09, merge commit `0aa96d8`, which
the library submodule points at).

## Circuit

| Part | Value | Where |
|---|---|---|
| R301 | 49.9 Ω ±1 % 0402 (AC0402FR-0749R9L), was 0 Ω | between `VDDAU_AON_REG` (U301, C302) and `VDDAU_AON` |
| C312 | 22 µF 10 V X7R 1210 (GCM32ER71A226KE12L, the part of C307 and C308) | `VDDAU_AON` to GND |

τ = 1.1 ms: 333 µs/V at the start of the rise, 914 µs/V from 10 to 90 %. R301 carries 0.90 mA awake (45 mV) and
1.13 mA with the force-on shunt (57 mV), so VDDAU is 3.19 V at least against the PHY's 3.135 V. R301 remains the
rail's removable link; C302 stays at U301's pin, inside its 1 to 200 µF range. C509 and C510 stay at the PHY's pin.
To measure at bring-up: the ramp at TP301 when the battery is connected.

## Schematic

`edit_sch.py cap sheets/regulators.kicad_sch`: C312 right of R301 in the always-on regulator's box. Netlist: C312
pin 1 on `VDDAU_AON`, pin 2 on GND, nothing else.

`edit_sch.py res sheets/regulators.kicad_sch lib/dropout-kicad-library/symbols/DropOut_Resistor.kicad_sym`: R301
becomes AC0402FR-0749R9L, with the tolerance and voltage a jumper does not show, and the sheet's design notes say
what the filter is for. Netlist connections unchanged by it.

ERC zero at every severity (the one excluded item as before); `scripts/check_schematic.py` OK, 354 parts.

![C312 on the regulators sheet](pictures/schematic_c312.png)

## Board

`build.sh` rebuilds it from the board of commit `f6957b9`; `hand.json` holds the pose and the copper.

- There is no room for a 1210 near R301: the test points' reference text (the user's silkscreen, not moved) and
  the `FORCE_ON` track fill the bottom side north-east of U501. **C312 stands on B.Cu at (177.9, 36.61)**, under
  J903, between that connector's mounting hole and Y501, 15 mm east of R301, pad 1 (`VDDAU_AON`) south. For a
  1 ms filter behind 49.9 Ω the distance does not matter.
- The line leaves TP301 through a via in its pad at (163.85, 41.5), runs 17.1 mm on F.Cu, east along y 42.1 and
  north at x 177.0, to a via in C312's pad 1 at (177.9, 38.45). Nothing else is on F.Cu there; the track is
  2.7 mm north of the T1S trunk's corridor. Both vias sit in gaps between In2's RMII lines.
- C312's GND pad joins the B.Cu pour and has no via of its own: six RMII lines run under it on In2.
- C312's reference text is hidden, as for every capacitor.
- R301 keeps its footprint and place, B.Cu at (162.3, 41.23): `scripts/sync_footprint_fields.py` copied its new
  fields and `set_value.py` its value text, which the sync leaves alone (parity reported "Value doesn't match"
  until then).

Checks (`drc.json`): DRC with zones refilled, 0 errors, 0 unconnected, the 16 known silkscreen warnings, parity the
19 known field warnings. Compared item by item with the board before: one new footprint, R301's fields, five track
segments and two vias, nothing else; every zone keeps its piece count. 3,930 vias.

Not re-run: `prove_rules.py`, the T1S length and RMII timing scripts (no existing track changed).
