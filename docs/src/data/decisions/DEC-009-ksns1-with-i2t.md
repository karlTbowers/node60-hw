---
id: DEC-009
title: KSNS1 current-sense gain while I²t is active
status: accepted
date: 2026-10-13
revision: B
page: subsystems/outputs
requirements: [REQ-MON-002]
parts: [TPS2HCS08AQPWPRQ1]
gates: [GATE-MON-02, GATE-OUT-01]
rejected:
  - option: KSNS2 with 8× ADC scaling
    reason: TI recommends KSNS2 and 8× ADC scaling only with I²t disabled; altered scaling can lower the effective I²t trip threshold.
  - option: Per-output shunt or external monitor
    reason: Not fitted; the shared 0.3 mΩ RSENSE and INA228A-Q1 independently monitor the total input rail.
---

## Context

KSNS2 improves low-current ratio accuracy (±10% at 100 mA versus ±18% for KSNS1), but interacts with I²t protection.

## Decision

The design keeps KSNS1 and ×1 ADC scale while I²t is active and budgets a ±18% ratio error at 100 mA. The nominal count separation supports a 100 mA **resolution** claim after filtering and calibration; it does not imply ±100 mA absolute accuracy.

## Rev. B: the count separation (2026-12-09)

The decision stands; the numbers behind it changed. Rev A counted with the MCU's 12-bit ADC on the SNS pin: 17.3 counts per 100 mA. The reading is the switch's own 10-bit ADC over SPI (DEC-008 rev. B): **5.1 counts per 100 mA** with KSNS1 at ×1 scale, 19.7 mA per count. The 100 mA resolution claim still holds on paper, with a third of the margin.

- **Accuracy is weaker than the ±18% alone.** TI gives the switch's ADC its own error: ±3.25% with 1.4 V on SNS (10 A), ±15% with 0.1 V (0.72 A), and no figure below that at ×1 scale. The [outputs page](../../subsystems/outputs/) adds it to the ratio error, about ±7% at 10 A and up to ±20% at 1 A; TI does not say whether the ratio rows include it.
- **KSNS2 and ×8 scale would help at low current** (100 mA becomes 145 counts, and TI specifies the ADC down to 0.01 V on SNS there), but TI's warning is unchanged: with I²t enabled they can turn a channel off at a lower threshold than intended. Still rejected while I²t is active.
- GATE-MON-02 measures the error at 100 mA, 1 A and 10 A over SPI.
