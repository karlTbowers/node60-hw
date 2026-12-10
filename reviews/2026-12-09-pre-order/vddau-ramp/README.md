# VDDAU_AON's ramp at the PHY (finding 2 of the pin-level check, 2026-12-09)

The analysis, written before anything was changed. **The user then chose the recommended filter ("Yes, fit it
now"): R301 is 49.9 Ω and C312 22 µF, on the schematic and the board, run
`placement/2026-12-09-vddau-ramp-filter/` (REPORT.md there).**

## The limit

Microchip LAN8670 data sheet DS60001573K, Table 7-2, Operating Conditions: "Power Supply Ramp Rate", minimum
300 µs/V. It is one line for all three supplies and is not explained further: 3.3 V may take no less than about
1 ms to arrive. The data sheet does not say what happens when a supply rises faster, nor whether the figure is the
steepest slope allowed or an average over the rise.

- **3V3_MAIN (VDDA, VDDP) meets it.** U302's soft start takes 2 ms at least to 90 % (LMQ66430-Q1 tSS 2 / 3.5 /
  4.6 ms): 670 µs/V or slower.
- **VDDAU_AON very probably does not.**

## Why VDDAU_AON is fast

VDDAU_AON comes from U301, a TPS7B8133-Q1 (SBVS370F), with EN tied to IN. It has no soft start. When its input
passes the undervoltage lockout (2.7 V at most, falling, 200 mV hysteresis) the output starts from 0 V with the
input already near 3 V, and the pass element charges the output capacitance at the current limit (180 / 510 /
690 mA). On the rail: C302 2.2 µF at U301, then the 0 Ω link R301, then C509 10 nF and C510 100 nF at the PHY.

| Current limit | Slew | Ramp | Against 300 µs/V |
|---|---|---|---|
| 180 mA | 78 V/ms | 12.8 µs/V | 23 times too fast |
| 510 mA | 221 V/ms | 4.5 µs/V | 66 times |
| 690 mA | 299 V/ms | 3.3 µs/V | 90 times |

After that first jump the output follows the input up to 3.3 V. **This is inferred from the two data sheets, not
measured.** Not looked at: how VBAT_PROT itself rises when the battery is connected with the LM74910 still in its
sleep state (INH is low until the PHY has power); it changes the last part of the rise, not the jump.

It happens when the battery is connected, and again whenever VBAT_PROT has collapsed and returns (an input under
the 5.47 V undervoltage cut-off for long enough). It does not happen on a bus wake: VDDAU_AON is always on.

What is at stake: the PHY's power-on reset runs from VDDAU (2.5 V rising), and the PHY's INH pin is what starts
every other rail. A PHY that came up wrong after a battery connection would leave the node off until the battery
is disconnected again.

## What would slow it

A resistor in R301's place and a capacitor after it (`ramp.py`, `ramp.txt`; U301's output taken as a step, which
is the worst case). The resistor carries the PHY's 570 µA (typical; the data sheet gives no maximum) plus 330 µA
through INH into R515, 0.90 mA awake, 1.13 mA with the force-on shunt fitted, and 56 µA asleep. VDDAU must stay
at or above 3.135 V; U301 gives 3.25 V at least.

| R | C | First slope, nominal / worst C | Average 10 to 90 %, nominal / worst C | Drop awake / bench | VDDAU at least |
|---|---|---|---|---|---|
| 33 Ω | 22 µF | 220 / 146 µs/V | 604 / 401 µs/V | 30 / 38 mV | 3.21 V |
| **49.9 Ω** | **22 µF** | **333 / 221 µs/V** | **914 / 606 µs/V** | **45 / 57 mV** | **3.19 V** |
| 100 Ω | 22 µF | 667 / 442 µs/V | 1831 / 1215 µs/V | 91 / 114 mV | 3.14 V |
| 49.9 Ω | 10 µF | 151 / 110 µs/V | 415 / 303 µs/V | 45 / 57 mV | 3.19 V |
| 33 Ω | 2 × 22 µF | 440 / 292 µs/V | 1208 / 802 µs/V | 30 / 38 mV | 3.21 V |

"Worst C" is 14.6 µF for a 22 µF 10 V X7R part (tolerance, DC bias at 3.3 V and temperature together): Claude's
estimate, Murata's own curves were not read.

**Claude's recommendation: 49.9 Ω and 22 µF.** It meets the limit on either reading with nominal parts and on the
average reading with the worst capacitor, and leaves 59 mV of supply margin. 100 Ω meets the strict reading
everywhere but leaves 1 mV of margin on a limit that holds all the time, where the ramp matters once.

What it takes:

- **R301** is a 0402 (AC0402JR-070RL, 0 Ω). A 49.9 Ω 0402 is not in the library: AC0402FR-0749R9L would be one
  more row in the library's passives table, on the same footprint. R301 would no longer be 0 Ω, which departs from
  this project's answer "0 Ω debug resistors on every regulator output"; it stays a removable link.
- **A 22 µF capacitor** on VDDAU_AON: GCM32ER71A226KE12L, 1210, already on the BOM (C307, C308). It is a new
  footprint. A coarse search of the bottom side found room 9 mm from R301, by the north edge near (168, 34); for
  a 1 ms filter that distance does not matter, and C509 and C510 stay at the pin. It would also be the bulk
  capacitor Microchip shows on VDDAU ("typically 10 μF", section 6.4), which the board lacks (minor finding 3).
- U301 stays inside its output-capacitor range (1 to 200 µF): C302 remains at its pin.
- An always-on 22 µF X7R adds its leakage to the parked current: a fraction of a microamp at room temperature.

## The other ways

- **Add only the capacitor's footprint now**, unfitted, and keep R301 at 0 Ω: the board behaves as today, and the
  filter can be fitted at bring-up if the measurement asks for it, without a new board.
- **Change nothing and measure at bring-up.** If the PHY then misbehaves at battery connection, the fix needs a
  capacitor the board has no place for.
- A regulator with a soft start in U301's place: a new part and footprint, not looked at further.
