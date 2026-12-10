# The output switches' 28 V supply rating and the 34.0 V cut-off (finding 3 of the pin-level check, 2026-12-09)

The analysis, written before the choice. **The user chose to keep 34.0 V and record the limits ("Yes, record
it"): they are on the site's LM74910H-Q1 calculations page ("What the output switches need from this"), the
outputs page and the power page. No hardware change.**

## The finding

TI TPS2HCS08-Q1 (SLVSHR0), on the VBB pin:

| Statement | Where |
|---|---|
| Maximum continuous supply voltage 28 V | 6.1, absolute maximum ratings |
| Load dump voltage (ISO 16750-2:2010) 36 V | 6.1 |
| Short circuit supply voltage capability 24 V | 6.1 |
| 6 to 18 V: nominal, all specifications apply | Table 9-4 |
| 18 to 24 V: "double battery"; functional and short-circuit protected | Table 9-4 |
| 24 to 35 V: "Load dump voltage. Device is operational and lets the pulse pass through without being damaged but does not protect against short circuits." | Table 9-4 |

The LM74910H cuts the node off at 34.0 V (32.5 to 36.4 V with tolerances; `ladder.py`). Taken alone, that would
let a steady 28 to 34 V through to VBB, above its continuous rating.

## What the first look missed: the input TVS

D201, a Vishay XLD8A24CAHM3_A/I, sits from VBAT_IN to GND, ahead of the FETs (doc 87200, rev. 23-Jan-2026):
stand-off 24 V, breakdown 26.7 to 29.5 V at 5 mA, and once it conducts it folds back and holds 18 to 26 V at up
to 180 A. Vishay describes it as a load-dump part "withstanding 24 V jumper-start voltage test for 12 V".

So the input, and VBB behind it, cannot stay above D201's breakdown:

- **A surge** (load dump) trips D201 at 29.5 V at most, and the input is then held at 18 to 26 V. The node rides
  through it powered, and VBB never reaches the 34 V cut-off. This is what the calculations page already says of
  the 34 V choice: "the cut-off only acts if the TVS is not holding the input down".
- **A steady voltage above the breakdown** is not a state the node can be in: D201 conducts until it fails or the
  source fuse opens. That is a 24 V vehicle (28 V charging), which the node is not made for (REQ-PWR-002: 12 V
  nominal).
- **What is left over 28 V:** a steady input between 28 V and D201's actual breakdown, a window of 1.5 V at most
  at 25 °C (the breakdown's change with temperature was not read off Vishay's curve). Nothing in a 12 V vehicle
  sits there: Vishay and TI both name 24 V for the jump start.

## What stays true, and is not written down anywhere

1. **Above 24 V the switches do not protect their outputs against a short** (TI's 24 V short-circuit capability).
   A jump start is at that limit. The LM74910H's breaker (74.8 A) and fast trip (80 A) still act on the whole
   input.
2. **The cut-off's top tolerance, 36.4 V, is above the switches' 36 V load-dump rating.** It only matters if D201
   has failed open or is not fitted.
3. **The 28 V rating is not in the reasons recorded for the 34 V cut-off** (calculations page, "Why 34 V"; the
   user accepted 34.0 V on 2026-10-28).

## The choice

- **Keep 34.0 V and record the three points** on the calculations and outputs pages (Claude's recommendation).
  No hardware change. D201 becomes a part the switches depend on: say so where D201 is described.
- **Lower the cut-off under 28 V.** R206 7.15 kΩ and R207 2.74 kΩ give 24.9 / 26.0 / 27.9 V (reconnect at 22.7 to
  25.3 V), with the undervoltage cut-off and the BATT_MON ratio within 1 % of today's; two new 0603 values for the
  library. The cost is behaviour: the cut-off would then sit under D201's breakdown, so a load dump would switch
  the whole node off (the cut-off removes VBAT_PROT, and with it the MCU and the PHY's supply) before D201 acts,
  where today the node rides through it; and its lower edge, 24.9 V, leaves 0.9 V over a 24 V jump start.
