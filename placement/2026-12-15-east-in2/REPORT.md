# East-edge In2 bundle after the mounting holes moved (2026-12-15)

The user moved all four mounting holes 5 mm outward (MH901 (260, 40), MH902 (50, 110), MH903 (50, 40), MH904 (260, 110), page frame), re-routed the In2 lines that MH904 now blocks, moved D401, D402 and R438, reshaped the In2 outlines of `PWR_OUT3_In2`, `PWR_OUT5_In2` and `PWR_VBAT_PROT_In2`, and shifted the top legend. Then: "feel free to fix those issues and also smooth out any of the spacing of all of the traces on In2 that I recently touched."

## The user's edit as found

DRC (zones refilled): 3 clearance errors and 6 silkscreen warnings more than main.

- Two new GND vias, (266.37, 59.34) and (266.38, 103.44), stood between the In2 lines `SPI3_SWITCH3_MISO` (x 265.97) and `NTC_SW2` (x 266.8), 0.83 mm apart. A through via doesn't fit there.
- "AWAKE" and "STATUS" overlapped the outlines of the moved LEDs.

## What changed (`rebuild.py`, `place_gnd.py`, `legend_fix.py`, run in that order on the user's board)

- The 22 lines of the bundle (y 49 to 139, x 252 to 269) were laid again, from the ends of their unchanged In2 runs (`paths.json` has every point):
  - **West of MH904:** ten lines at 0.50 mm pitch, x 253.3 to 257.8. MH904's pad clearance is 0.5 mm, so x 257.8 is 0.025 mm inside the limit.
  - **East of MH904:** twelve lines on main's 0.55 mm lanes, x 262.4 to 268.45, straight to the south corners.
  - **Past J909's screw hole:** `SW2_SNS`, `NTC_SW3` and `SPI5_SWITCH2_MISO` cross east of the hole with one 45° jog each, to x 260.75, 261.3 and 261.85.
  - **Turns:** concentric, at the spacings main had.
- **Vias on the lines:**
  - Moved onto the new lanes: SPI3 SCK (256.8, 105.78), MISO (266.25, 104.17) and CS_L (268.45, 105.24); `SW3_SNS` (256.3, 114.5); `SW3_FLT_L` (257.3, 116.2); `SW_LHI` (265.7, 117.6). Their B.Cu ends followed.
  - SPI3 MOSI stays at (267.35, 102.32).
- **GND vias:**
  - Deleted: the two in the channel, plus (257.23, 106.46) and (261.88, 133.65), which the new lanes cover.
  - Added: return vias at (267.25, 104.17) and (256.75, 106.38).
  - Moved: (252.91, 69.09) to (252.61, 69.49).
- **Legends:** "AWAKE" below D401 and "STATUS" above D402 (`legend_fix.py`, last argument 250.6 is STATUS's x).

## Checks (`checks/`)

- **DRC:** 0 errors, 0 unconnected, 16 silk-edge warnings (as main), parity 19.
- **`prove_rules.py` on the repo's board:** 41 of 41.
- **Mounting holes (`mhchk.py`):** no copper, pad or courtyard inside any of the four 7.4 mm circles on F.Cu or B.Cu, and no inner track within 0.5 mm of a hole wall.
- **T1S, RMII and trunk:** T1S lengths, RMII slack (TX setup 0.535 ns) and the trunk check are as on main.
- **SPI lengths:**
  - SPI3: SCK 156.7, MOSI 176.5, CS 173.0, MISO 170.3 mm; SCK-to-MOSI skew 117 ps.
  - SPI4 and SPI5: about 1 mm shorter than main.
- **Supply paths against main** (`measure_paths.*`):
  - OUT1: 0.905 → 0.908 mΩ.
  - OUT5: 0.914 → 0.918 mΩ.
  - OUT6: 0.847 → 0.848 mΩ.
  - VBAT_PROT to U601: 13.58 → 13.49 mV at 20 A.
  - All loads: 0.667 → 0.665 W.
  - These come with the user's edit, not the rebuild.
- **Planes:**
  - The rebuild alone: In2 GND +95 mm², 40 → 38 pieces; nothing else moved.
  - The user's zone edits: `PWR_OUT3_In2` gives its corner x 124.1 to 129.6, y 118.3 to 127.2 (49 mm²) to VBAT_PROT; `PWR_OUT5_In2` grows west to x 200.34; `PWR_VBAT_PROT_In2` steps in to x 248.66 between y 118.3 and 127.25. Its east edge now runs from (252.75, 69.75) to (253.08, 118.3), slightly off vertical.
