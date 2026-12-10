# K501's set voltage when hot (2026-12-09)

Finding 7 of the pin-level datasheet check. Nothing was changed.

## The circuit

K501 is Omron's G6KU-2F-Y-T1 with the 3 V coil (single-winding latching, rated to +125 °C). Q501 and Q502
(DMC2710UVQ) form an H-bridge from 3V3_MAIN; firmware gives one 10 ms pulse to set (end node) or reset (drop
node), at commissioning and again at every cold boot (DEC-017). Nothing reads the relay's state back.

## What Omron says (K106-E1-16)

- 3 V coil: 46.6 mA, 64 Ω ±10 %, must set and must reset 75 % of rated voltage at most (2.25 V), maximum 150 %.
  All "at a coil temperature of 23°C".
- Precautions, "Changes in Must-operate Voltage Due to Coil Temperature": the catalog values may not be met
  "when the ambient temperature exceeds 23°C"; copper is about 0.4 % per °C and the coil follows it. Omron
  gives no hot maximum.
- The graph of must set/reset voltage against ambient (T1 type, average relay) rises from about 50 % at 23 °C
  to about 72 % at +125 °C, the same factor of 1.4.

## The numbers (`k501.py`, `k501.txt`)

The coil is off except for the pulse, so its temperature is the board's at the relay.

| Coil temperature | Worst-case relay needs | Average relay needs | Coil gets, rail 3.30 V | Rail 3.27 V | Rail 3.10 V |
|---|---|---|---|---|---|
| 23 °C | 2.25 V | 1.50 V | 3.22 V | 3.19 V | 3.03 V |
| 85 °C | 2.81 V | 1.87 V | 3.22 V | 3.19 V | 3.02 V |
| 105 °C | 2.99 V | 1.99 V | 3.22 V | 3.19 V | 3.02 V |
| 125 °C | 3.17 V | 2.11 V | 3.22 V | 3.19 V | 3.02 V |

"Gets" takes off the two FETs at their maximum on-resistance (0.9 Ω P-channel, 0.5 Ω N-channel at 25 °C, with
an allowance of 1.5 times at 125 °C read off the data sheet's curves) and the lowest coil resistance.

- At a 3.30 V rail a worst-case relay still sets at 125 °C, with 0.05 V to spare (up to about 130 °C).
- At 3.10 V, the lowest rail the supervisor lets the MCU run on, it sets only up to about 108 °C.
- An average relay has more than 1 V of margin everywhere.

3.27 V is U302's guaranteed minimum in its fixed 3.3 V mode (TI: 3.27 / 3.3 / 3.32 V, forced PWM): a
worst-case relay then sets up to about 127 °C. Not checked: the FETs' hot on-resistance beyond the curves.

## What a failed pulse does

The relay stays where it was. At a cold boot that is already the stored state unless a shock flipped it. So the
case that bites is: a change of termination commanded (or a flipped relay restored) while the board is above
about 108 °C, on a worst-case relay, with the rail at the bottom of its window. The node would then sit with
the wrong termination and nothing would report it.

## Options

1. **No hardware change; a firmware rule and a bench check (my recommendation).** Firmware pulses the relay
   only when the board temperature (TMP175 or an NTC) is at or under 100 °C; above that it holds the request,
   reports it, and pulses when the board has cooled. GATE-NET-02 adds: set and reset at +125 °C ambient with
   3V3_MAIN at 3.10 V (R312 out), on the relays of the first boards. Recorded in DEC-017 and on the firmware
   page.
2. **More coil voltage.** There is no higher logic rail; a charge pump or a capacitor-boosted pulse is new
   circuitry on a routed board for a corner an average relay passes by 1 V.
3. **Lower-loss drive.** FETs with a tenth of the on-resistance would add about 0.05 V, about 6 °C.
4. **Leave it unrecorded.** Not recommended: nothing reads the relay back.

## Also in this finding's notes

The symbol's Datasheet field for this part points at Omron's K106-E1-15, which has no -T1 model; the -T1 data
are in K106-E1-16 (`Omron/G6K/G6K-T1_Datasheet_EN.pdf` in the vendor archive). A library fix, its own pull
request there.

## Should 3V3_MAIN be set a little higher? (user's question, 2026-12-09)

- **Ceiling:** the LAN8670 allows 3.135 to 3.465 V on VDDA, VDDP and VDDAU (DS60001573K Table 7-2); the
  supervisor's overvoltage trip is 3.50 V ±0.9 % (3.47 to 3.53 V).
- **How:** U302 runs in its fixed 3.3 V mode. A resistor in the VOUT/FB path (R309) would lift the rail by its
  value times the pin's current, which also feeds the internal supply and is not specified while switching, so
  the rail would move with it. The proper way is the adjustable mode: a divider at pin 11 with 5 to 10 kΩ in
  parallel (24 kΩ over 10 kΩ gives 3.40 V), about ±1.1 % with 0.1 % resistors: 3.36 to 3.44 V. That needs one
  new resistor position at pin 11 and takes R309 as the upper resistor, so the loop-test link goes.
- **Gain:** 3.40 V lifts a worst-case relay's limit from about 130 to 141 °C (3.36 V minimum: about 137 °C).
- **Cost:** 0.025 V left under the PHY's maximum at the top tolerance; every 3.3 V load dissipates about 6 %
  more; a layout change on the routed regulator; VDDA sits further above VDDAU (allowed up to 0.5 V).
- **Recommendation, taken:** leave it at 3.3 V. With U302 in tolerance (3.27 V) a worst-case relay already
  sets at 125 °C; the 108 °C figure belongs to a rail at the supervisor's floor, which is a fault or a bench
  condition, and the firmware rule covers it.

## Outcome (user, 2026-12-09: "record it")

Option 1: DEC-017 rev. B, the firmware page's T1S service row, GATE-NET-02's evidence and the revisions page.
No hardware change.
