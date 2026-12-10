# R501: the LAN8670 bias resistor, 0.1 % thin film (2026-12-09)

Finding 1 of the pin-level datasheet check. Microchip (DS60001573K, RBIAS pin) asks for 12.4 kΩ "within ± 1%
tolerance across the entire expected operating temperature range". R501 was Yageo AC0402FR-0712K4L (±1 %,
±100 ppm/K): about ±2 % from -40 to +125 °C.

R501 is now Susumu RG1005P-1242-B-T5: 12.4 kΩ ±0.1 %, ±25 ppm/K thin film, 1/16 W, 75 V, AEC-Q200, -55 to +155 °C.
Over -40 to +125 °C that is 0.1 % + 25 ppm/K × 100 K = 0.35 % before ageing (Susumu's catalog page: "Less than
±0.1% drift after 10000 hours of reliability test").

- Part search and the reason only this candidate went into the library: `../REPORT.md`, finding 1, and
  karlTbowers/dropout-kicad-library pull request 55 (merged by the user on 2026-12-09, merge commit `9e2575e`,
  which the library submodule now points at).
- `swap_part.py sheets/t1s.kicad_sch lib/dropout-kicad-library/symbols/DropOut_Resistor.kicad_sym` changed the
  symbol on the T1S sheet: fields, the sheet's copy of the library symbol and the design note. Same symbol shape,
  same footprint `R_0402_1005Metric`, same place. Netlist connections identical before and after.
- Board: `scripts/sync_footprint_fields.py` copied the new fields onto R501's footprint; nothing else on the board
  changed (compared item by item). R501 stays on B.Cu at (159.025, 43.075).
- Checks (`erc.json`, `drc.json`): ERC zero at every severity (the one excluded item as before); DRC 0 errors,
  0 unconnected, the 16 known silkscreen warnings, parity the 19 known field warnings.

Stock on 2026-12-09: 166,144 at DigiKey ($0.17 @1), none at Mouser (140 days).

## The other three candidates and the 0402 footprint (later on 2026-12-09)

The user had the other three candidates built in the library too ("Build them now"): Vishay TNPW040212K4BEED,
Stackpole RNCF0402BTE12K4 and Panasonic ERA-2AEB1242X, in karlTbowers/dropout-kicad-library pull request 56, which
the user merged the same day (merge commit `c44546e`). Their bodies are outside the envelope `R_0402_1005Metric`
was generated from, so the footprint every 0402 resistor uses changed: pads 0.59 × 0.60 mm at ±0.455 became
0.59 × 0.64 mm at ±0.465, the courtyard 1.80 × 0.90 became 1.82 × 0.94 mm.

The user then chose to bring this board to the new footprint ("Update the board"): run
`placement/2026-12-09-r0402-land/` (REPORT.md there).
