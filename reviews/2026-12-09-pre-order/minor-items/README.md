# The pin check's five minor items (2026-12-09)

Each read again against its data sheet and the board. Nothing was changed. Four need no change; one (the
ferrite position on the PHY's analog supply) is a real choice.

## 1. No 10 kΩ in the switches' FLT lines: no change

- TI (SLVSHR0 Table 9-1) lists 10 kΩ "RPROT" to "protect micro-controller and device GPIO pins", and Figure 9-1
  draws one in each logic line including FLT.
- What it protects against is the switch's ground moving against the MCU's: a ground network (resistor and
  diode in the GND pin) or reverse battery. Node60 has neither: the switches' GND pins are on the board's
  ground plane, and the LM74910H blocks reverse battery ahead of them (TI's section 8.4.1.3, option 1).
- FLT is an open-drain output with 4.7 kΩ to the switch's VDD, on the same 3.3 V as the MCU.
- Left as it is. The SPI lines have 33 Ω and DI its 10 kΩ already.

## 2. No ferrite-bead positions at the PHY: the one open choice

- Microchip (DS60001573K section 6.4): beads are optional ("may optionally add"), about 300 Ω at 100 MHz, with
  10 µF on the device side; "During the prototype phase, it is recommended to include the option".
- What the board has:
  - VDDAU (pin 25): R301 49.9 Ω and C312 22 µF ahead of C509/C510. That is already a filter, and R301's pads
    take a bead.
  - VDDA (pin 29) and VDDP (pins 8, 18): straight on the 3V3_MAIN plane the MCU and the 2.2 MHz buck share,
    with 10 nF, 100 nF and 10 µF at each group.
- A position for VDDA means a small island for pin 29, C506, C507 and C508 fed through one 0402 from the
  plane. Pin 29 sits between the T1S pins and the choke, the tightest spot on the board, laid by hand.
- A bead that is not there cannot be added after the boards are made; a 0 Ω link in an unneeded position costs
  nothing. Whether it fits without disturbing the T1S pair is not known until it is tried.

## 3. Y501's duty cycle equals the PHY's limit: no change, measure

- LAN8670 Table 7-28: REFCLKIN duty cycle 45 to 55 %. ECS-3225SMVQ: 45/55 %. The two limits are the same
  figure, so the paper margin is zero; this is the usual pairing for a 50 MHz RMII oscillator.
- The 33 Ω resistors and the two branches change edges, not the duty cycle, by any amount that matters.
- Bring-up: measure the duty cycle at the PHY's branch (R503) at -40, +25 and +125 °C.

## 4. U302's output capacitance with R302 out: no change, a bring-up note

- TI (SNVSBV1 Table 8-4, 2.2 MHz, 3.3 V): 2 × 22 µF nominal, 40 µF minimum effective.
- Fitted: C307, C308, 2 × 22 µF 10 V X7R 1210 at the regulator, as TI's nominal column; four 10 µF more on
  3V3_MAIN behind the link R302. With R302 fitted the rail has about 84 µF nominal.
- With R302 out (bring-up only) the regulator has the two 22 µF alone, a little under 40 µF effective at 3.3 V
  and ±10 % (Murata's bias curve for this part was not read), and no load.
- Bring-up note: with R302 out, check only that the regulator starts and its voltage is right; judge ripple,
  transient and the Bode plot (R309) with R302 fitted and a load.

## 5. R209 is 49.9 Ω against TI's 50 to 100 Ω: no change

- TI (SNOSDE6 section 9.2.3.6): "The recommended range of RSET is 50Ω to 100Ω. RSET is selected as 50Ω, 1%".
  TI's own choice, a 1 % 50 Ω resistor, spans 49.5 to 50.5 Ω; 49.9 Ω is the E96 value inside that.
- The calculations page already works every threshold from 49.9 Ω.

## Also on the report's minor list

- No 10 µF bulk capacitor on VDDAU: overtaken. C312, 22 µF, is on VDDAU since the ramp filter of 2026-12-09.
- U202's VBUS current while parked: not in TI's data sheet; up to 12 µA of the 52 µA budget if its 1 MΩ input
  stays connected. Measure at bring-up.
- K501's data sheet link: a library pull request, not made yet.

## Outcome (user, 2026-12-09)

Items 1, 3, 4 and 5: no change. Item 2: a VDDA position was tried on a copy
(`placement/2026-12-09-vdda-bead-trial/REPORT.md`) and not taken ("Yes, leave it"): it fits only 6 mm from the
pin and makes the default build's supply path longer.
