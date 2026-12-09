# Pre-order reviews, 2026-12-09

Asked by the user: review U201's exposed pad ("I think we need to add GND vias") and the SPI buses for length
matching, timing and the highest clock they can run at. Board: commit `0bc4881`. Nothing on the board changed.

## U201 (LM74910H-Q1): the exposed pad stays unconnected

No GND vias. TI's data sheet (SNOSDE6C, pin table) names the pad RTN and says: "Leave exposed pad floating. Do
not connect to GND plane." Its absolute maximum for RTN to GND is -65 V to 0.3 V, so the pad sits below ground
when the supply is reversed; grounding it would defeat that. The package drawing's note 3 asks for the pad to
be soldered to the board, which it is (pad 25, 2.1 x 2.1 mm, with paste).

On the board pad 25 is on no net, has no via, no track and no pour touching it, as the schematic's no-connect
and the LM74910H calculations page already say. kicad-happy's TV-001 ("U201 none, 0/5 min") is its generic
exposed-pad rule and does not apply to this part.

Also looked at, from TI's layout guidelines (section 9.5.1): C208, the 100 nF from VS to GND, has its VS pad
1.65 mm from pin 22; its GND pad is 6.7 mm from the chip's GND pin 13, which is on the opposite side of the
package, so the return goes through the ground plane. kicad-happy's "5.3 mm" (DC-001) is not this capacitor's
distance to the VS pin.

## SPI buses

Lengths from the copper (`spi_lengths.py`, which uses the RMII script's path finder: 6.0 ps/mm outside, 7.0
inside), each line through its 33 ohm series resistor:

| Bus | SCK | MOSI | CS | MISO | SCK out + MISO back | SCK to MOSI skew |
|---|---|---|---|---|---|---|
| SPI4 to U601 | 362.2 mm | 377.3 mm | 363.5 mm | 369.1 mm | 4.96 ns | 0.09 ns |
| SPI5 to U701 | 286.8 mm | 297.2 mm | 297.6 mm | 293.8 mm | 3.91 ns | 0.06 ns |
| SPI3 to U801 | 165.7 mm | 178.1 mm | 174.4 mm | 171.8 mm | 2.25 ns | 0.07 ns |
| SPI2 to U402 (flash) | 7.6 mm | 6.3 mm | 17.6 mm | 13.7 mm | 0.13 ns | 0.01 ns |

The switch buses are longer than on 2026-11-13 (212 mm and 106 mm then): the hand route of December 2026
re-laid them. Every test point sits on its line, with no stub over 1 mm.

**Length matching: none needed.** Within a bus the lines differ by 15 mm at most, 0.09 ns, against windows of
15 ns and more. What the length costs is the out-and-back time on reads, 2.3 to 5.0 ns.

**Timing** (`spi_timing.py`; worst-case figures from the three data sheets, listed in the script):

| Bus | Highest clock with every margin positive | Tightest margin at 8 MHz | at 6 MHz | at 5 MHz | at 4 MHz |
|---|---|---|---|---|---|
| SPI4 to U601 | 6.3 MHz | -16.5 ns | +4.4 ns | +21.0 ns | +46.0 ns |
| SPI5 to U701 | 6.5 MHz | -14.4 ns | +6.5 ns | +23.1 ns | +48.1 ns |
| SPI3 to U801 | 6.8 MHz | -11.0 ns | +9.8 ns | +26.5 ns | +51.5 ns |
| SPI2 to U402 | 10 MHz (the MCU's limit on these pins) | +15.2 ns | +36.0 ns | +52.7 ns | +77.7 ns |

- **The tight path on every bus is the read:** SCK out, the device's output delay, MISO back, then the MCU's
  input setup. For a switch: half a period must cover 3 ns of clock duty error, 30 ns of SDO delay
  (TPS2HCS08-Q1, td_SDO) and 36 ns of MCU setup, 69 ns before any copper. Half a period at 8 MHz is 62.5 ns.
  **So 8 MHz does not close on worst-case numbers even with zero track length;** the best any layout could do
  is 7.2 MHz.
- **The MCU setup figure is 36 ns, not 25 ns.** NXP's data sheet (Rev. 14, Table 47) gives 25 ns in its
  "Controller" rows, which apply only to the pin combinations of Table 48: LPSPI0 on PTB0, PTB1, PTC8, PTC9.
  Every other combination, so LPSPI2/3/4/5 here, takes the "Controller_10Mbps" rows: 10 MHz at most, setup
  36 ns, data valid 21 ns, output hold -15 ns. The margin of "about 3.5 ns at 8 MHz" recorded on 2026-11-13
  used the 25 ns row and is wrong.
- **Writes have room:** SDI setup margin is +23 ns and hold +15 ns even at 8 MHz.
- **One allowance is an estimate:** the "highest clock" column assumes the switch's SDO needs one reflection
  on the line to carry the MCU's input past 0.7 x VDD (its drive strength is not in the data sheet); if it
  switches on the first wave the figures are 6.8, 6.9 and 7.0 MHz. NXP's figures also assume 1 ns input edges,
  which a 300 mm line through 33 ohm will not give at the MCU. Both are things to look at on the bench
  (GATE-OUT-02).
- **Delayed sampling** (LPSPI_CFGR1[SAMPLE], NXP's "Controller Loopback", setup 6 ns) is characterised in the
  data sheet only for LPSPI0 on this MCU, so it is not counted on here.
- **Flash:** 10 MHz is the MCU's ceiling for these pins; the flash itself reads at 50 MHz. At 10 MHz the read
  margin is +2.7 ns, at 8 MHz +15 ns.
- **Chip-select timing is a firmware setting:** the switch needs 45 ns from CS low to the first SCLK edge, 45 ns
  after the last, and 500 ns between frames.

**What follows for the design:** no layout change. The clock the project names for the switch buses, "8 MHz at
most" (DEC-018, the pin plan, the compute and firmware pages), is TI's device limit, not what this MCU can
read back at. Put to the user: name a working clock of 5 MHz (21 ns or more of margin on every bus) with 6 MHz
as the ceiling until bench measurements say otherwise.

## Part heights against the enclosure (added 2026-12-09)

Asked by the user as the next pre-order review, since the hand route of December 2026 moved top-side parts after
the placement gate's height check of 2026-11-03 (J401 and C207 moved; the connectors and D201 did not). Heights are
measured from each part's 3D model body (`part_heights.py` of the placement skill, CadQuery mesh; every part with a
model measured, the 77 without one are test pads and fiducials), checked against enclosure version 15 by
`heights/check_heights.py`; its output is `heights/check_heights.txt`. KiCad had the board open, so the saved file
(commit `f8d5ef6`'s) was read only.

| Where | Room | Tallest there | Clear |
|---|---|---|---|
| Under the board, to the floor | 6.18 mm | K501 5.20 mm, then R201 3.80 mm | 0.97 mm |
| Top, under the low lid | 9.03 mm | C207 8.01 mm (and C217, same part, not fitted) | 1.02 mm |
| Top, under the raised front | 29.48 mm | J904 to J909, 27.84 mm | 1.64 mm |
| Top, under the T1S hood | 29.48 mm | J903, J912, 28.48 mm | 1.01 mm |

- **Nothing collides. One part is over a limit, and it is the known one:** J402, the bench header, stands 9.65 mm,
  0.62 mm more than the low lid leaves (bench use only, user 2026-12-08; a board that takes the lid is built
  without it).
- **Lid bosses** (8 mm across, reaching to 5.03 mm above the board): J401 is the only part taller than that near
  one. Its courtyard overlaps the boss of J902 at KiCad (224.5, 61.6) by 0.73 mm, but what stands tall, the
  header's body and pins (3.43 x 6.35 mm, from the model), is 1.74 mm clear of the boss in plan; only its
  gull-wing leads, under 0.6 mm high, come closer. D201 (4.85 mm) is lower than the bosses and 2.33 mm clear of
  two of them in plan.
- **Edge connectors:** the part of each header that stands above the low lid (measured from the models with
  `heights/model_slice.py`) lies inside its raised section: the output headers 8.78 mm inside the raised front's
  inner edge, the T1S headers 3.0 mm inside the hood's side edges.
- **Two margins near 1 mm, both as designed:** K501 over the floor and C207 under the low lid.

Not covered: plugs and cables (`scripts/check_surlok_clearance.py` does those; the connectors have not moved),
tolerances of the machined enclosure, and anything not in a 3D model.

## NTC layout review, GATE-TMP-01 (added 2026-12-09)

The gate asks to confirm thermal coupling, copper isolation, divider tolerance, ADC range and routing for the
shunt's NTC and the three switch-package NTCs. Layout facts from `ntc/ntc_layout.py`, the budget from
`ntc/ntc_budget.py` (output in `ntc/ntc_budget.txt`). Board: commit `f8d5ef6`'s, read only.

All four channels are the same circuit: 3V3_MAIN, 10 kΩ ±0.1 % (R212, R607, R707, R807), the node, the NTC
(NCU18XH103F6SRB, 10 kΩ ±1 %, B 3380 K ±1 %) to GND, 100 nF C0G on the node, and the node straight to a
precision channel of ADC2 (P1 to P4). VREFH is 3V3_MAIN, so the reading is a ratio of the rail.

**Verdict: nothing here needs a layout change before fabrication. Two things differ from what the architecture
page expects and are put to the user below.**

| | RT201 at R201 | RT601 at U601 | RT701 at U701 | RT801 at U801 |
|---|---|---|---|---|
| Body to body, same side (B.Cu) | 1.05 mm | 2.15 mm | 1.70 mm | 1.70 mm |
| Pull-up / filter, along the copper from the NTC | 65 mm / 37 mm | 1.7 mm / 4.0 mm | 1.6 mm / 4.1 mm | 1.4 mm / 3.0 mm |
| Line to the MCU ball | 82 mm | 349 mm | 282 mm | 193 mm |
| Closest battery-potential copper, outer layers | 0.50 mm | 0.50 mm | 0.45 mm | 0.50 mm |
| Closest battery-potential copper, inner layers | 0.15 mm (In2, In3) | 0.15 mm (In2, over 7 mm) | over 3 mm | over 3 mm |

- **Thermal coupling.** Each NTC stands beside its part on the same side, 1.1 to 2.2 mm from the body; the
  switch NTCs sit on the output-pin side. None shares copper with the hot copper of its part: the sense pad has
  only its track, and the GND pad goes to the ground pour and planes through a via. So each reads the board
  beside the part, not the part. That is the placement the architecture asks for ("beside each package",
  "tight to the shunt body"); how far the reading lags and sits below the part is a bench question (GATE-TMP-03,
  GATE-TMP-04), not one the layout can answer.
- **Copper isolation.** On the outer layers no battery-potential copper (VBAT nets, outputs, the shunt's sense
  nets) comes closer than 0.45 mm to an NTC net. Inside, NTC_RSENSE's vias pass the VBAT_PROT pours on In2 and
  In3 at the 0.15 mm rule minimum, and NTC_SW1 runs 7 mm beside the In2 pour at 0.15 mm. Nothing stands between
  these lines and their ADC balls: no series resistor.
- **ADC range.** The node moves from 3.17 V at -40 °C to 0.17 V at +125 °C and 0.10 V at +150 °C: 96 % to 3 % of
  full scale, never at a rail.
- **Divider tolerance.** Every term at its limit, added straight: ±0.95 °C at 25 °C, ±1.9 °C at 85 °C,
  ±2.6 °C at 105 °C, **±3.4 °C at 125 °C**, ±5.0 °C at 150 °C. At 125 °C the NTC's own tolerance is ±1.7 °C
  (Murata's error chart for this grade reads the same), the ADC's ±6 LSB is ±1.3 °C because the node is at 5 %
  of full scale there (4.5 LSB per °C), pin leakage 0.2 °C, the pull-up 0.15 °C. Root-sum-square, about
  ±2.2 °C. **The temperature page's planning figure, "about ±1.5 °C at +125 °C", is not met.**
- **Self-heating.** With a 10 kΩ pull-up from 3.3 V the NTC carries 0.165 mA at 25 °C. Murata's "maximum
  operating current" for the part is 0.1 mA at 25 °C, the current that warms it 0.1 °C (0.1 mA squared times
  10 kΩ is 0.1 mW, at 1 mW/°C); the divider is above that curve from about -20 to +85 °C, by 65 % at 25 °C.
  The cost is up to 0.27 °C of self-heating in still air, less on a board. The 5 V maximum voltage is met.
- **Routing.** The lines run on In2 between the In1 ground plane and In3. The only long neighbours are the
  switches' current-sense lines (24 and 34 mm beside NTC_SW1 and NTC_SW3); SPI lines run beside them for 3 mm
  at most. On the three switch channels the pull-up and filter stand at the NTC, so 190 to 350 mm of line reach
  the ball with nothing at the MCU end (placement decision D32 had them at the MCU; the hand route of December
  2026 put them back at the switches). Electrically that works: the 100 nF is the charge reservoir, through
  under 1 Ω of track. The NTC's ground and the pull-up's 3V3 are then taken at the switch, 140 to 190 mm from
  the MCU's references; the board carries no load return current, so the offset is small (not measured).
- **For firmware:** sample these channels at 1 kHz or less (each conversion takes up to 46 pC from the 100 nF,
  refilled through 5 to 10 kΩ; at 10 kHz that is up to 3 LSB of offset), and use Murata's resistance table for
  this part number, not the B value.

Put to the user: sign the gate off as it stands, with the page's accuracy figure corrected; or first change the
divider (a value change on the same 0603 pads, possible after bring-up too: a lower pull-up gives more counts
per degree at the hot end and more self-heating) or add a series resistor at each ADC ball (new footprints).
