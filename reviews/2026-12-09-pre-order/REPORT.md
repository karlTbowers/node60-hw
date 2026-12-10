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

## Pin-level datasheet check (added 2026-12-09)

Every IC, transistor, diode, relay, choke, crystal, oscillator, the shunt and the two headers: 23 part types,
279 pins, each against the pin table of its local data sheet, with the net it is on. U401's 257 balls were
audited under GATE-MCU-01 and are not repeated. Four reviewing agents did one sheet group each from KiCad's own
netlist export; their reports, with every pin's table, are in `pins/`. Claude then read the data sheet text or
figure behind every item below, and behind the highest-risk pinouts (the power FETs, the relay coil, the dual
MOSFET, the debug header against NXP's MR-CANHUBK344 schematic).

**Result: no pin is wrong. No pin number, pin name, net or package disagrees with a data sheet.** What the check
found are data sheet conditions around the pins. None was changed; each is the user's call.

### Not met, or met only if a condition holds

1. **U501's bias resistor R501 is not within 1 % over temperature.** Microchip (DS60001573K, pin table, RBIAS):
   12.4 kΩ, "within ± 1% tolerance across the entire expected operating temperature range". R501 is
   AC0402FR-0712K4L, ±1 % and ±100 ppm/K: about ±2 % from -40 to +125 °C. A 0.1 %, 25 ppm/K part fits the same
   0402 pads; the library has no such 12.4 kΩ part yet. **No layout change; a library part and a schematic field.**
   **Part search, the same day** (0.1 %, ±25 ppm/K, AEC-Q200, 0402; every figure read in the maker's data sheet;
   stock and prices observed 2026-12-09):

   | MPN | Maker | Rated | DigiKey | Mouser |
   |---|---|---|---|---|
   | RG1005P-1242-B-T5 | Susumu | 1/16 W, 75 V, -55 to +155 °C | 166,144, $0.17 @1 | 0, 140 days, $0.096 @1k |
   | TNPW040212K4BEED | Vishay | 0.13 W, 75 V, -55 to +175 °C | 27,331, $0.26 @1 | 13,766, $0.229 @1k |
   | RNCF0402BTE12K4 | Stackpole | 0.1 W, 50 V, -55 to +155 °C | 20,417, $0.11 @1 | 0, 175 days |
   | ERA-2AEB1242X | Panasonic | 0.063 W, 50 V, -55 to +155 °C | 0 | 0, 287 days |

   Over -40 to +125 °C each is 0.1 % + 25 ppm/K × 100 K = 0.35 % before ageing, against Microchip's 1 %.
   **Only the Susumu part fits the library's 0402 footprint as it is** (the footprint is generated from the
   bodies built on it; the other three have a shorter bottom termination or a wider body tolerance, and adding
   one moves every 0402 resistor's pads by 0.005 to 0.01 mm). So the Susumu part alone is in
   karlTbowers/dropout-kicad-library pull request 55. **Done:** the user merged it the same day and R501 is now
   RG1005P-1242-B-T5 on the schematic and the board (`r501/README.md`); this finding is closed. The other three
   were built on the user's word ("Build them now"): library pull request 56, merged by the user, which changes
   the shared 0402 resistor footprint (pads 0.59 × 0.60 at ±0.455 → 0.59 × 0.64 at ±0.465). The user then had
   this board brought to it ("Update the board"): 98 footprints updated and six GND vias moved 0.01 to
   0.015 mm, run `placement/2026-12-09-r0402-land/`.
2. **VDDAU_AON very likely rises faster than the PHY allows.** Table 7-2 gives a power supply ramp rate of
   300 µs/V at least. VBAT_PROT rises at 3.9 to 7.5 V/ms (133 to 256 µs/V, from the HGATE current and C202),
   and U301 has no soft start, so the rail first jumps to its input through the current limit. Inferred, not
   measured. A resistor in R301's place with capacitance after it would slow it; to measure at bring-up.
   **Worked through later the same day (`vddau-ramp/README.md`):** the fast part is U301 itself, which has no
   soft start and charges the rail's 2.31 µF at its current limit, 3 to 13 µs/V, 23 to 90 times faster than
   the limit. 49.9 Ω in R301's place with 22 µF after it gives 333 µs/V at the start (914 µs/V from 10 to
   90 %) and costs 57 mV of VDDAU at most. That needs a new 0402 value in the library and one new 1210
   footprint. **The user chose to fit it ("Yes, fit it now"):** C312 (22 µF) is on the schematic and the board,
   run `placement/2026-12-09-vddau-ramp-filter/`, and R301 is 49.9 Ω since library pull request 57 was merged.
   This finding is closed on paper; the ramp itself is to be measured at TP301 at bring-up.
3. **The switches' supply can exceed its 28 V continuous rating.** TPS2HCS08-Q1, section 6.1: maximum
   continuous VBB 28 V, load dump 36 V. Table 9-4: from 24 to 35 V the device passes the pulse "but does not
   protect against short circuits". The LM74910H cuts off at 34.0 V, so a steady 28 to 34 V input reaches VBB.
   A 12 V system's standard tests (18 V, 24 V jump start) stay under 28 V. Not recorded with the 34 V decision.
   **Worked through later the same day (`vbb-rating/README.md`):** the first look left out the input TVS D201
   (breakdown 26.7 to 29.5 V, then holds 18 to 26 V), which is ahead of the switches. A surge trips it before the
   34 V cut-off is reached, and a steady input above its breakdown is not a state the node can be in. What is
   left over 28 V is a window of 1.5 V at most. Claude's recommendation: keep 34.0 V and record three points
   (no short-circuit protection of the outputs above 24 V; the cut-off's 36.4 V top against the 36 V load-dump
   rating if D201 is open; the 28 V rating itself). Lowering the cut-off under 28 V would switch the node off in
   every load dump. **The user chose that ("Yes, record it"):** recorded on the calculations, outputs and power
   pages; no hardware change; this finding is closed.

### Works as wired, but changes what the design can claim

4. **U302 runs in auto mode and will switch inside the AM band at this board's load.** MODE/SYNC (pin 13) is
   on GND. TI (SNVSBV1F): in auto mode the part holds a minimum peak current (0.55 to 0.86 A) and lowers its
   frequency at light load, and spread spectrum is off while the clock is slowed. With 2.2 µH at 13.5 V, full
   frequency ends at about 0.3 to 0.6 A; below that the frequency falls with the load, through 0.53 to 1.7 MHz.
   DEC-026 chose forced PWM for U303 for exactly this. **This is the one finding that would need copper**: pin 13
   to a level above 1.6 V, or two resistor positions to choose. Decide before ordering.
   **Done the same day (user: "add strapping resistors so that this pin can be set to either auto mode or not"):**
   pin 13 is the net `3V3_MAIN_MODE` with R313 (2.2 kΩ to 3V3_MAIN: forced PWM) and R314 (2.2 kΩ to GND: auto
   mode). On the schematic and the board; run `placement/2026-12-09-u302-mode-strap/`. **The user chose forced
   PWM** ("Forced PWM (R313)"): R313 is fitted and R314 is not, so this finding is closed.
5. **The switches' SNS pins are not steady analog outputs.** TI, sections 8.4.2.1 and 8.4.2.2: the sense
   current of both channels is multiplexed onto SNS by the internal ADC's scheduler, and the sense circuit is on
   only during the two current conversions of a nine-step round robin. The MCU's three ADC taps (`SW1_SNS` to
   `SW3_SNS`) therefore see alternating pulses; per-output current comes from the 10-bit SPI registers.
   REQ-MON-003 ("3 × SPI-selected SNS ADC inputs") and GATE-MON-02 describe an analog-SNS part. Harmless as wired.
   **Analysed 2026-12-09, `sns-telemetry/README.md`:** the site's whole SNS section assumes the MCU's 12-bit ADC
   reads a steady level that SPI selects (17.3 counts per 100 mA). The reading is the switch's own 10-bit
   register over SPI: 19.7 mA per count, 5.1 counts per 100 mA, and TI's ADC error (±15 % at 0.1 V, 0.72 A)
   comes on top of the ratio error the site lists. The taps do no harm (0.37 mA at most into an ADC ball,
   NXP allows 3 mA) and are useful on a scope. Claude's recommendation: no hardware change, correct the text
   (requirement, gate, DEC-008, DEC-009, five pages). **Closed 2026-12-09 (user: "Yes, correct the text"):** no hardware change; the outputs page, REQ-MON-003, GATE-MON-02 (now "Output current telemetry"), DEC-008 rev. B, DEC-009 rev. B, the firmware, verification, interfaces and compute pages, the pin-plan notes and the output-switch sheet's design note now say the reading is the switch's 10-bit register over SPI. The real error is for the bench at GATE-MON-02.
6. **C511/C512 are 1206; AN1718 lists 0805** for the DC-block capacitors, under "do not deviate from these sizes".
   **Analysed 2026-12-09, `t1s-line-capacitance/README.md`:** no 100 nF C0G exists in 0805 (DigiKey, that day),
   so Microchip's size means X7R; the 1206 pads cost 0.15 pF across the line. Found on the way: the board's own
   copper puts about 7.8 pF across the T1S line (estimate, `line_c.py`; the four connector pins 3.3 pF of it)
   where DEC-012 counted on 4.5 pF, so the node is about 28 pF at data sheet maxima against OPEN Alliance's
   25 pF; and the planes run unbroken under the choke FL501, against AN1718 section 2.0 item 6 and DEC-012's
   own layout rule. Opening the planes round the connector pins and under the capacitor, relay and
   termination pads gives back about 3.8 pF with no track moved. **Done 2026-12-09 (user: "Yes, land them"):**
   sixteen `T1S_OPEN_*` rule areas on the board (`placement/2026-12-09-t1s-plane-openings/`), copper 7.9 → 3.6 pF,
   node about 24.1 pF at maxima; C511/C512 stay 1206; DEC-012 rev. D. The void under the choke followed the same day
   (`T1S_VOID_FL501`, all six layers, two GND vias deleted; `placement/2026-12-09-choke-void/`). **Closed.**
7. **K501 may not set at +125 °C in the worst case:** must-set is 75 % of 3 V at 23 °C, about 3.15 V hot,
   against about 3.2 V at the coil. Switch the termination when the board is not hot, or retry.
   **Analysed 2026-12-09, `k501-set-voltage/README.md`:** at a 3.30 V rail a worst-case relay still sets at
   125 °C (3.17 V needed, 3.22 V at the coil); at the supervisor's 3.10 V floor only up to about 108 °C. An
   average relay has over 1 V of margin. A failed pulse leaves the relay where it was and nothing reads it
   back. Claude's recommendation: no hardware change, firmware pulses only at or under 100 °C, and a hot,
   low-rail test at GATE-NET-02. **Recorded 2026-12-09 (user: "record it"):** DEC-017 rev. B, firmware page,
   GATE-NET-02. The user's question whether to raise 3V3_MAIN: not needed, U302's guaranteed 3.27 V already
   sets a worst-case relay at 125 °C, and the PHY's 3.465 V maximum leaves little room. **Closed.**

### Minor

**Analysed 2026-12-09, `minor-items/README.md`:** the FLT resistors, Y501's duty cycle, U302's capacitance with
R302 out and R209 need no change (two bring-up measurements noted); the VDDAU bulk capacitor is overtaken by
C312. A bead position on the PHY's VDDA was tried on a copy (`placement/2026-12-09-vdda-bead-trial/`): it fits
only 6 mm from the pin, lengthens the pin's supply path and leaves the 10 µF on the wrong side. **Not taken
(user, 2026-12-09: "Yes, leave it"). The minor items are closed.**

- No 10 µF bulk capacitor on VDDAU and no ferrite-bead positions at the PHY (both recommendations).
- Y501's 45/55 % duty cycle equals the PHY's limit, with no margin on paper.
- U302's two 22 µF are under TI's 40 µF "minimum effective" when R302 is out for bring-up.
- No 10 kΩ in the switches' FLT lines (TI's figure draws one; it matters with a ground network).
- R209 is 49.9 Ω against TI's 50 to 100 Ω; U202's VBUS current while parked is not in its data sheet.
- K501's data sheet link names the revision without the -T1 model. `CLAUDE.md`'s note that `TMP175_ALERT_L`
  has no test point is out of date (TP211 is on it).

### Not checked

FTDI's cable pin order and Arm's own debug pinout document are not in
the local library. Bench items: the VDDAU ramp, the relay hot, the clock duty cycle, U302's frequency under load.
