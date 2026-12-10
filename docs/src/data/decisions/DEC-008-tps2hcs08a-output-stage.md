---
id: DEC-008
title: Three TPS2HCS08A-Q1 dual smart high-side switches
status: accepted
date: 2026-10-13
revision: B
page: subsystems/outputs
requirements: [REQ-OUT-001, REQ-OUT-002, REQ-MON-001]
parts: [TPS2HCS08AQPWPRQ1]
gates: [GATE-THM-01, GATE-OUT-01, GATE-OUT-02, GATE-MON-02]
rejected:
  - option: TPS481HS04-Q1
    outcome: future
    reason: Advance Information only; remains a future higher-current revision only after production release.
---

## Context

Six independently commanded battery-side outputs each target 10 A continuous, with per-output current and voltage telemetry and wire protection.

## Decision

Use three **TPS2HCS08A-Q1** dual-channel smart high-side switches (TPS2HCS08AQPWPRQ1, HTSSOP-16 PowerPAD) for the six-output active design: SPI control with CRC (one LPSPI bus per device since rev. B, DEC-018; Rev A used a daisy chain), per-output current telemetry from each switch's own 10-bit ADC over SPI (rev. B; Rev A called it shared analog SNS telemetry), diagnostics, and programmable I²t wire protection.

## The 8 A both-on limit

TI specifies 13 A continuous at 85 °C with one channel enabled, but only **8 A per channel when both channels are enabled**. Because every device serves two outputs, 10 A continuous on all six outputs cannot be released until the complete PCB, enclosure, ambient, and adjacent-channel thermal matrix proves it. If direct thermal proof fails, derate the output, improve thermal spreading, or move the higher-current revision forward.

## Consequences

- RON 8.9 mΩ typical at 25 °C and 17.8 mΩ at 150 °C: six outputs at 10 A dissipate about 5.34 W cold or 10.68 W hot before other losses.
- Zero distributor stock was observed on 2026-10-13, with a 20-week standard lead.

## Rev. B: how the current is read (2026-12-09)

Rev A took SNS for a steady analog output that SPI points at one channel and the MCU's ADC reads. The TPS2HCS08-Q1 data sheet (SLVSHR0, May 2025, section 8.4.2.2, "Digital Current Sense Output") says otherwise: each channel's sense current is "multiplexed internally and is outputted on the SNS pin by the ADC scheduler", converted by the switch's own 10-bit ADC and stored in `ADC_RESULT_CH1_I` and `ADC_RESULT_CH2_I`. The pin carries pulses of 50 µs or more, one channel after the other, and no register points it at one channel. Found in the pin-level datasheet check before the first board order; the user chose to correct the record and change no hardware (2026-12-09).

- **The part and the circuit stay as they are.** The 698 Ω sense resistor and its 4.7 nF are inside TI's recommended ranges (Table 9-1: 0.2 to 1.5 kΩ, 1 to 4.7 nF), and 698 Ω is the value TI's accuracy figures are given for.
- **Telemetry source:** the two current registers of each switch, read over its SPI bus: 19.7 mA per count with KSNS1, 5.1 counts per 100 mA, 20.1 A full scale ([outputs page](../../subsystems/outputs/)).
- **The three MCU ADC taps** (`SW1_SNS`, `SW2_SNS`, `SW3_SNS`, each through 10 kΩ with a test pad) stay for bring-up and are not read for telemetry.
- **Accuracy:** the switch ADC's own error adds to the sense ratio's, and TI gives none below 0.1 V on SNS (0.72 A) at ×1 scale. GATE-MON-02 measures it.
