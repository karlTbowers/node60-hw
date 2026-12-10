# The switches' SNS pins: what reads the output currents

Finding 5 of the pin-level check (`../REPORT.md`). Analysed on 2026-12-09. Numbers: `sns.py`, `sns.txt`.

## What the board has

Each TPS2HCS08A-Q1 (U601, U701, U801) has its SNS pin (2) on a local net `SW_SNS` with 698 Ω (R605/R705/R805)
and 4.7 nF C0G (C604/C704/C804) to the IC's ground, both inside TI's Table 9-1. From there 10 kΩ
(R606/R706/R806) leads to `SW1_SNS`, `SW2_SNS`, `SW3_SNS`: a test pad (TP601/TP701/TP801, beside the switch)
and an ADC ball of U401 (A7, A9, A10; ADC1 precision channels 0, 1, 4), over 337, 262 and 146 mm of track.
There is no capacitor on the MCU side of the 10 kΩ.

## What the architecture says

The Rev A text treats SNS as a steady analog output that SPI points at one channel, read by the MCU's 12-bit
ADC:

- outputs page, "SNS path and 100 mA resolution": "SPI selects the observed output. The selection state is
  stored with every sample", and a table of MCU ADC counts (17.3 counts per 100 mA);
- REQ-MON-003, consequence: "3 × SPI-selected SNS ADC inputs plus INA228A-Q1 digital input-current monitor";
- DEC-008: "shared analog SNS telemetry"; DEC-009 repeats the count argument;
- firmware page: "Select SNS, sample ADC, average, calibrate, timestamp"; verification page: "SNS mux";
  interfaces page: "document every SPI diagnostic-mux mapping";
- GATE-MON-02 "SNS telemetry": "0–10 A sweeps; 100 mA separation; KSNS1 error and drift".

That describes a switch with an analog sense output. It is not how this part works.

## What TI's data sheet says (SLVSHR0, May 2025)

- Section 8.4.2.2 is titled "Digital Current Sense Output". The sense current of each channel "is multiplexed
  internally and is outputted on the SNS pin by the ADC scheduler", converted by the part's own 10-bit ADC and
  stored in `ADC_RESULT_CHx_I` (registers 11h and 1Ah), with a ready bit per channel.
- Section 8.4.2.1: "the device only enables the current sense circuitry when the ADC is converting either of
  the ISNSx signals and disables it during all other signal conversions." The scheduler runs ISNS1, ISNS2,
  TSNS1, TSNS2, VBB_SNS, VSNS1, VSNS2, VDS_SNS1, VDS_SNS2 in turn (those enabled), then an optional delay
  (`ADC_ISNS_SAMPLE_CONFIG`); in I²t mode it runs only ISNS1 and ISNS2, back to back.
- Section 6.5: each current conversion lasts 50 µs at least ("Isample", including multiplexer and conversion
  time). ADC reference `VADCREFHI` 2.76 / 2.81 / 2.90 V.
- The register map has no control that points SNS at a channel, and no pin or bit tells the MCU which
  conversion is running. The nearest is `ISNS_DIS_CHx` (bit 13 of `CHx_CONFIG`), which takes one channel's
  current out of the scheduler; but "If I2T protection is used, the current sense function has to be enabled",
  so it cannot serve as a selector while I²t protects the wire.
- Figure 9-1 and Table 9-1 give SNS only its resistor and capacitor to ground. The 10 kΩ tap to an MCU is
  Node60's addition.

So the pin carries a train of pulses: channel 1's level for 50 µs or more, channel 2's level, then nothing
while the other conversions run. The 3.3 µs filter settles inside each pulse (to one count in 23 µs), so it
does not average them, and it must not: the part's own ADC reads the same node. An MCU sample taken at an
arbitrary moment lands on channel 1, on channel 2 or on zero, and an averaged reading is the two currents
mixed in a ratio that depends on which conversions are enabled.

## What that does to the numbers

Per-output current comes from the SPI registers, at the switch's resolution, not the MCU's:

| | Switch's ADC over SPI | MCU ADC (Rev A's assumption) |
|---|---|---|
| Resolution | 10 bit on 2.81 V: 2.75 mV | 12 bit on 3.3 V: 0.806 mV |
| Current per count (KSNS1, 698 Ω) | 19.7 mA (19.3 to 20.3 over the reference's range) | 5.8 mA |
| 100 mA step | 5.1 counts | 17.3 counts |
| 10 A | 508 counts | 1,732 counts |
| Full scale | 20.1 A | 23.6 A |

REQ-MON-002 ("resolves 100 mA steps over the full 0–10 A range; absolute accuracy is specified separately")
still has five counts per step, so it is not broken on paper, but the margin for noise is a third of what the
page claims.

Accuracy: the outputs page's table holds only TI's ratio error (KSNS1 ±4 % at 10 A, ±5 % at 1 A, ±18 % at
100 mA). The switch's ADC has its own row in TI's table ("ISNS ADC accuracy", by SNS pin voltage, given for
the low-current mode at ×1 scale): ±3 % at 2.7 V, ±3.25 % at 1.4 V (10 A here), ±4 % at 0.7 V (5 A), ±15 % at
0.1 V (0.72 A), and nothing below 0.1 V at ×1. Taking it as the ADC's error whatever the mode (my reading: TI
does not give it separately for KSNS1):

- 10 A: ±4 % and ±3.25 %, ±7.3 % summed, ±5.2 % root-sum-square;
- 5 A: ±5 % and ±4 %, ±9 % summed;
- about 0.7 A: ±5 to 7 % and ±15 %, about ±20 % summed. ±15 % of 0.1 V is ±15 mV: ±5.5 counts, ±107 mA;
- under 0.7 A: no ADC figure from TI in the mode DEC-009 keeps (KSNS1, ×1 scale, I²t on).

Whether TI's ratio rows already include the part's ADC is not stated; the two are separate rows, so I add
them. A static offset would not stop the part from resolving 100 mA steps (a difference), but the absolute
reading near 100 mA may be off by about its own size. GATE-MON-02 measures it.

## Is the tap harmful?

No.

- Load on SNS: the MCU's pad leakage through 10 kΩ, against 698 Ω: microvolts.
- SNS above the MCU's 3.3 V: the sense current saturates at 6 mA or more (TI gives a minimum only), 4.19 V
  across 698 Ω; SNS is rated 7 V absolute. At 7 V the 10 kΩ lets 0.37 mA into the ADC ball; NXP's limit is
  3 mA (S32K3xx data sheet Rev. 14, `IINJPAD_DC_OP`). While it flows NXP's ADC error on neighbouring channels
  is ±8 counts in place of ±6. This closes the "not checked" line of the pin tables.
- The switch and the MCU share 3V3_MAIN, so neither drives the other unpowered.

## What the tap is good for

- **Bring-up:** TP601/TP701/TP801 show the pulse train on a scope: the scheduler running, each channel's
  level, the filter settling, saturation in a fault.
- **A second reading (not designed):** the MCU could sample fast (1 µs conversions; about 1.7 µs of sample
  time through the 10 kΩ) and pick the pulses out by their order after the gap, giving a reading that does
  not depend on the switch's reference and ADC (±6 counts of 0.806 mV, ±35 mA). TI documents neither the pulse
  timing beyond the 50 µs minimum nor the pin's level between pulses, and gives no sync, so this would rest on
  bench characterisation. The hardware already allows it; nothing needs adding.

## Options

1. **Record it, change no hardware (my recommendation).** Per-output current is `ADC_RESULT_CHx_I` over SPI:
   10 bit, 19.7 mA per count, 5.1 counts per 100 mA. The three taps stay as bring-up observation points with
   their ADC balls, firmware leaving the channels unused unless a later build cross-checks. Text to correct:
   the outputs page's SNS section and accuracy table (add the ADC's error), REQ-MON-003's consequence,
   GATE-MON-02's evidence (read over SPI; scope picture of SNS; the error at 100 mA and 1 A), DEC-008 and
   DEC-009's wording as a new revision of each, the firmware, verification, interfaces and compute pages,
   `mcu-config.yaml`'s notes.
2. **Take the taps off** (R606/R706/R806 not fitted): three ADC balls idle, and the test pads go dead, since
   they are on the MCU side of the 10 kΩ. Nothing gained.
3. **Make the MCU's ADC the telemetry source** by sampling in step with the pulses. Finer counts and a second
   opinion on the switch's ADC, but it depends on timing TI does not specify. Not something to promise in the
   architecture before GATE-MON-02 has scope pictures; option 1 leaves it open.

## Found on the way

The part has its own PWM generator: registers `PWM_CH1` (Eh) and `PWM_CH2` (17h), eight frequencies from 0.8
to 1,770 Hz and the duty in steps of about 0.39 %, usable only with `CAP_CHRG_CHx` = 0. The bring-up
test-point note of 2026-12-07 had left that unread (the DI pin cannot dim an output in ACTIVE). Not needed by
any requirement today.

## Not checked

Whether a newer revision of SLVSHR0 or a TI application note describes reading SNS with an external ADC;
how long the conversions other than ISNS take; the SNS pin's level between current conversions (assumed
pulled to ground by RSNS with the sense circuit off); the track capacitance of the three lines (a few tens of
picofarads by rule of thumb, which with 10 kΩ is under a microsecond).

## Outcome (user, 2026-12-09: "Yes, correct the text")

Option 1: no hardware change, the record corrected.

- Outputs page: the section is now "Current telemetry and 100 mA resolution", with the switch ADC's counts, a
  section on the SNS taps, and the ADC's error beside the ratio error.
- REQ-MON-003's consequence; GATE-MON-02, now "Output current telemetry", measured over SPI against a reference
  meter, with a scope picture of the SNS pulses.
- DEC-008 rev. B and DEC-009 rev. B, each with a section saying what changed.
- Firmware, verification, interfaces and compute pages, the signal diagram, DEC-018's firmware line, the pin-plan
  notes of `SW1_SNS` to `SW3_SNS` in `mcu-config.yaml`, and a Rev B line on the revisions page.
- The design note on the output-switch schematic sheet (text only): the SNS lines, and "8 MHz max", which DEC-018
  rev. C had already made 5 MHz (6 at most). Netlist identical before and after, ERC unchanged (the one excluded
  item), sheet rendered and looked at.
- Also corrected on the firmware page: the PHY's interrupt is EIRQ 7, not 17 (moved on 2026-12-03).

Still for the bench (GATE-MON-02): the real error at 100 mA, 1 A and 10 A, and what the SNS pin shows between
conversions.
