# U302 MODE/SYNC on a strap: R313 and R314 (2026-12-09)

The user's decisions of 2026-12-09 on finding 4 of the pin-level datasheet check, on the schematic and the board:
first the strap ("add strapping resistors so that this pin can be set to either auto mode or not"), then which
position is fitted ("Forced PWM (R313)").

## Why

U302 (LMQ66430MC3RXBRQ1, the 3.3 V buck) had MODE/SYNC, pin 13, tied straight to GND: auto mode. TI's data sheet
(SNVSBV1F) says of auto mode that the part holds a minimum peak current and lowers its frequency at light load
(7.4.3.2), and that spread spectrum is off while the clock is slowed (7.3.7). With 2.2 µH at 13.5 V that starts
below about 0.3 to 0.6 A, and the frequency then passes through the AM band. Forced PWM holds 2.2 MHz at any load.
DEC-026 chose forced PWM for the 1.5 V buck for the same reason.

What the data sheet says about the pin:

| Item | Value | Where |
|---|---|---|
| Low, auto mode | under 1 V (VMODE_L) | 6.5, Table 7-1 |
| High, forced PWM | over 1.6 V (VMODE_H) | 6.5, Table 7-1 |
| Absolute maximum | 5.5 V | 6.1 |
| Time at one level to change mode | 12.5 µs at least (tMODE) | 6.5 |
| Open pin | "Do not float this pin." | pin table |
| Clock on the pin | 0.2 to 2.5 MHz synchronizes the part, which then runs as in forced PWM | 6.5, 7.3.2 |
| Start-up | "the device is not allowed to enter FPWM mode until the soft-start time has elapsed" | 7.3.1 |

The pin's input current is not in the data sheet.

## Circuit

Pin 13 is the net `3V3_MAIN_MODE`.

| Part | Value | From the pin to | Fitted | Mode |
|---|---|---|---|---|
| R313 | 2.2 kΩ 0402 (AC0402JR-072K2L) | 3V3_MAIN | yes | forced PWM (user, 2026-12-09) |
| R314 | 2.2 kΩ 0402 (AC0402JR-072K2L) | GND | no | auto, as the board was until then |

Fit one, never none. To change the mode, move the resistor from one position to the other.

Two choices here are Claude's, not data sheet figures:

- **The high level is 3V3_MAIN, not VCC.** TI's evaluation board for the sister part (LMR66430-2EVM, SNVU857,
  Figure 4-2) selects the mode with a jumper between GND and VCC, through 0 Ω. On this board VCC (pin 10) is west
  of the `3V3_MAIN_FB` track and pin 13 east of it, so VCC would need two vias to cross it, and the data sheet
  asks that VCC carry no load but a power-good pull-up. 3V3_MAIN is 2 mm from the pin, at R310. It is inside the
  pin's ratings (3.50 V at most, by the supervisor), and following the output changes nothing at start-up, since
  the part allows no forced PWM during soft start anyway. One difference from VCC: with the output link R302
  removed, 3V3_MAIN is not powered, so R313 then pulls the pin low and the buck runs in auto mode; for forced PWM
  on a bench with R302 out, feed R313's 3V3_MAIN pad from the regulator side.
- **2.2 kΩ, not 0 Ω.** The part already on the BOM for the board-ID straps. With both positions fitted by mistake
  it draws 0.75 mA and leaves the pin at half the rail (an undefined mode) instead of shorting the rail; a clock
  can be injected at the unfitted position's pad against the fitted resistor. TI's board has 0 Ω in the line and
  an unfitted 100 kΩ pull-down position.

## Schematic

`edit_sch.py sheets/regulators.kicad_sch sheets/mcu-nvm.kicad_sch`: the wire from pin 13 to its ground symbol
goes; the two resistors stand in a column left of U302 with the label `3V3_MAIN_MODE`, a population note beside
them, and the sheet's design notes say what each position does. The resistor's library symbol is copied from the
MCU sheet, which already uses it.

Netlist before and after (337 nets, one more): `3V3_MAIN_MODE` new with U302 pin 13, R313 pin 2 and R314 pin 1;
3V3_MAIN gains R313 pin 1; GND loses U302 pin 13 and gains R314 pin 2. Nothing else changed. Moving the fitted
flag from R314 to R313 left the netlist as it was. ERC: zero at every
severity (the one excluded item, U501 pin 11, as before). `scripts/check_schematic.py`: OK, 353 parts.

![The strap on the regulators sheet](pictures/schematic_u302_strap.png)

## Board

`build.sh` rebuilds it from the board of commit `fe91fdb`; `hand.json` holds the poses and the copper.

- **R314** on B.Cu at (108.75, 43.7) and **R313** at (109.95, 43.7), side by side north-east of U302, their
  `3V3_MAIN_MODE` pads south and joined by 1.2 mm of track. They stand east of U302's reference text (the user's
  silkscreen, not moved) and north of the GND via at (109.95, 44.95).
- Each north pad has a 0.45/0.25 mm via in it: GND at (108.75, 43.245), 3V3_MAIN at (109.95, 43.245) into the In3
  plane.
- Pin 13's old 1 mm track and its GND via at (107.5, 47.45) are gone. The line leaves the pin east, runs north at
  x 107.55 between U302 and R310 and then north-east to R314: 5.9 mm of 0.2 mm track on B.Cu, on the side of the chip away
  from the switch node (pin 7, west).
- Both resistors' reference text is hidden, as for every resistor on the board.

![Bottom copper round U302, seen from the top side](pictures/board_bottom_copper_seen_from_top.png)

Checks on the board (`drc.json`, `erc.json`): DRC with zones refilled, 0 errors, 0 unconnected, the 16 known
silkscreen warnings, parity the 19 known field warnings. Compared item by item with the board before: two new
footprints, U302 pad 13's net, three items of copper removed and eight added, nothing else; every zone keeps its
piece count (the GND pours lose 0.3 to 4.9 mm² to the new pads and vias). 3,928 vias (3,927 before). The change
of which position is fitted touched only the two footprints' not-fitted flags.

Not done: `prove_rules.py` was not re-run (no rule changed and the test ground is 4 mm west of this copper); the
site's hero images were not re-rendered (two 0402 parts on the bottom side).

## What forced PWM changes

- The buck holds 2.2 MHz with spread spectrum down to no load, so it no longer passes through the AM band.
- Its light-load efficiency is lower: the inductor current reverses each cycle instead of the part skipping
  pulses. Only while the node is awake; parked, U302 is off (INH low) and draws the same as before.
- The 1 % rise of the output at no load in auto mode (data sheet Figure 7-17) is gone.
- A loop measurement across R309 (DEC-029) no longer needs a load to stay in PWM.

Not measured: the awake current at light load in forced PWM, and the spectrum. Both are for the bench.
