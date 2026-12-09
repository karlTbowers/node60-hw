# Pin-level check, group B: regulators (U301 to U304)

Checked 2026-12-09 by a separate reviewing agent against the local data sheets, pin by pin; the observations
were then verified by Claude (see `../REPORT.md`). Marking: **(text)** read in the data sheet's text,
**(figure)** read from a page image, **(inferred)** arithmetic from data sheet numbers.

**All 36 pins (7 + 15 + 8 + 6) match the data sheets in number, name and use, and all four footprints match
the data sheet's package and land pattern.**

## U301: TPS7B8133QWDRVRQ1 (always-on 3.3 V LDO): all 7 pins match

Data sheet: TI TPS7B81-Q1, SBVS370F (revised September 2025). TPS7B8133QWDRVRQ1 is WSON (DRV), 6 pins, fixed
3.3 V, wettable flank; one DRV pinout serves both finishes (Figure 4-2, Table 4-1, p. 3).

| Pin | Data sheet | Symbol | Net | Verdict | Note |
|---|---|---|---|---|---|
| 1 | IN | IN | VBAT_PROT | OK | 3 to 40 V recommended, 45 V absolute maximum for 200 ms (5.1, 5.3, p. 4). C301 1 µF 100 V beside it. An input capacitor is not required for stability; 10 to 22 µF is called good practice (7.2.2.1). VBAT_PROT carries 4 × 1 µF + 2 × 4.7 µF + 5 × 100 nF in all. |
| 2 | EN | EN | VBAT_PROT | OK | 6.3.1: "connect to the IN pin for self-bias applications". VEN max = VIN. |
| 3 | GND | GND | GND | OK | |
| 4 | GND | GND | GND | OK | |
| 5 | DNC | DNC | unconnected | OK | "Tie this pin to ground or leave floating." |
| 6 | OUT | OUT | VDDAU_AON_REG | OK | Needs 1 to 200 µF effective, ESR 0.001 to 5 Ω. C302 is 2.2 µF 10 V X7R 0603; Yageo's curve gives about -14 % at 3.3 V (figure), so about 1.4 µF worst case (inferred). |
| 7 | Thermal pad | EP | GND | OK | |

Package: `Texas_DRV0006A_WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm` matches DRV0006A (text).

## U302: LMQ66430MC3RXBRQ1 (3.3 V buck): all 15 pins match

Data sheet: TI LMQ664x0-Q1, SNVSBV1F (revised September 2026). Device comparison table p. 4: MC3 = 3 A,
MODE/SYNC variant, fixed 2.2 MHz, 3.3 V fixed or adjustable, internal VIN and BOOT capacitors, spread spectrum.
Pin table: Table 5-1, p. 5 (text).

| Pin | Data sheet | Symbol | Net | Verdict | Note |
|---|---|---|---|---|---|
| 1 | EN/UVLO | EN/UVLO | INH | OK | "Do not float": R515 10 kΩ to GND. Rising threshold 1.16 to 1.30 V, absolute maximum 42 V. |
| 2 | NC | NC | unconnected | OK | No internal connection. |
| 3 | VIN | VIN | VBAT_FILT | OK | 3.6 V to start, 36 V recommended, 42 V absolute maximum. Minimum 4.7 µF ceramic (8.2.1.2.5): C304, C305 4.7 µF 100 V + C303 100 nF, plus C206 and the 47 µF hybrid C207. |
| 4 | NC (internal capacitor midpoint) | NC | unconnected | OK | "Leave this pin floating." |
| 5 | NC (internal capacitor midpoint) | NC | unconnected | OK | "Leave this pin floating." |
| 6 | PGND | PGND | GND | OK | |
| 7 | SW | SW | 3V3_MAIN_SW | OK | To L301 2.2 µH, Table 8-4's value for fixed 3.3 V at 2200 kHz. |
| 8 | BOOT | BOOT | unconnected | OK | The 0.1 µF BOOT capacitor is inside the package; Table 8-4 lists CBOOT as not fitted. |
| 9 | NC | NC | unconnected | OK | |
| 10 | VCC | VCC | 3V3_MAIN_VCC | OK | "requires a 1 µF, 16 V ceramic": C306 is exactly that. No external load. |
| 11 | VOUT/FB | VOUT/FB | 3V3_MAIN_FB | OK, recorded deviation | Fixed output wants a direct connection (Table 8-4: RFBT 0 Ω, RFBB not fitted). It goes through R309 0 Ω; the link and its 10 Ω Bode option are recorded in DEC-029 and CLAUDE.md. |
| 12 | NC | NC | unconnected | OK | |
| 13 | MODE/SYNC | MODE/SYNC | GND | OK | "Do not float". Low = auto mode; the data sheet's own example (8.2.1). See observation 1. |
| 14 | PG | PG | 3V3_MAIN_PG | OK | 20 V absolute maximum, 4 mA at most. R310 10 kΩ to 3V3_MAIN is 0.33 mA. Recorded in DEC-029. |
| 15 | GND/DAP | GND | GND | OK | "Must be connected to GND." |

- Output capacitors: C307, C308 2 × 22 µF + C309 100 nF, with 4 × 10 µF more on 3V3_MAIN behind R302. See observation 2.
- L301: Isat is 3.7 A at -10 % and 7.6 A at -30 %. TI says "ideally" at least IPEAKMAX (up to 5 A). It saturates softly and the load is far below 3 A, so no requirement is missed.

Package: `Texas_RXB0014A_VQFN-14-1EP_2.6x2.6mm_P0.5mm_EP1x1mm` checked against the outline and land pattern on
pp. 55 and 56 (figure): 14 pins, L-shaped corners 1, 5, 8, 12, pad 15 of 1 × 1 mm. Pad numbering and positions agree.

## U303: TPS628502QDRLRQ1 (1.5 V buck): all 8 pins match

Data sheet: TI TPS62850x-Q1, SLUSDM0N (revised January 2026). Device comparison table p. 3: 2 A, adjustable,
discharge on, foldback off, DRL. Pin table: Table 5-1, p. 4 (text).

| Pin | Data sheet | Symbol | Net | Verdict | Note |
|---|---|---|---|---|---|
| 1 | VIN | VIN | 3V3_MAIN | OK | 2.7 to 6 V. "10 µF nominal is sufficient" (9.1.3.1): C311 10 µF + 100 nF. |
| 2 | EN | EN | 1V5_EN | OK | Not floating: R306/R307 100 kΩ/100 kΩ give 1.65 V against a 1.05 to 1.15 V threshold. The part's own UVLO sets the start (inferred; DEC-026 says the same). |
| 3 | MODE/SYNC | MODE/SYNC | 3V3_MAIN | OK | High = forced PWM. Recorded in DEC-026. |
| 4 | COMP/FSET | COMP/FSET | 3V3_MAIN | OK | Table 8-1 "tied to VIN": 2.25 MHz, compensation setting 2, spread spectrum on, at least 18 µF out. Recorded in DEC-026. |
| 5 | FB | FB | 1V5_CORE_FB | OK | R304 76.8 kΩ, R305 51 kΩ, C319 10 pF: exactly Table 9-2's 1.5 V row (p. 18). Gives 1.5035 V. |
| 6 | PG | PG | 1V5_CORE_PG | OK | Absolute maximum VIN + 0.3 V, 2 mA at most. R311 10 kΩ to 3V3_MAIN (= VIN). Recorded in DEC-029. |
| 7 | SW | SW | 1V5_CORE_SW | OK | L302 0.56 µH is inside 0.32 to 1.2 µH; Isat 6.05 A against a 3.9 A limit. |
| 8 | GND | GND | GND | OK | |

Output: 3 × 22 µF + 100 nF close to the device, about 60 µF effective (inferred), between the 18 µF minimum and
200 µF maximum.

Package: `Texas_DRL0008A_SOT-583-8` matches DRL0008A (no exposed pad) (text).

## U304: TPS3702AX33QDDCRQ1 (window supervisor): all 6 pins match

Data sheet: TI TPS3702-Q1, SBVS261C (revised March 2024). Tables 8-1 and 8-2, p. 20: AX33 = UV 3.10 V / OV 3.50 V
with SET low, 3.23 / 3.37 V with SET high, 0.55 % hysteresis. Pin table p. 3 (text and figure).

| Pin | Data sheet | Symbol | Net | Verdict | Note |
|---|---|---|---|---|---|
| 1 | UV | ~{UV} | SUP_RESET_L | OK | Active-low open drain. Wired-OR with OV is allowed (6.3.2). Pull-up R308 4.7 kΩ through R312, inside 2.2 kΩ to 10 MΩ. |
| 2 | GND | GND | GND | OK | |
| 3 | SENSE | SENSE | 3V3_MAIN | OK | 6.5 V recommended, 7 V absolute maximum. |
| 4 | SET | SET | GND | OK | Low = 3.10 / 3.50 V window, as CLAUDE.md records. |
| 5 | VDD | VDD | 3V3_MAIN | OK | 2 to 18 V; 100 nF parts on the rail on this sheet. |
| 6 | OV | ~{OV} | SUP_RESET_L | OK | As pin 1. |

Recorded deviation: with R312 removed the outputs have no pull-up; CLAUDE.md ("Supervisor reset link",
2026-12-08) records that as bench-only.

Package: `Texas_DDC0006A_TSOT-23-6` matches DDC0006A (text).

## Observations

1. **U302 runs in auto mode, which can put its switching frequency in the AM band at this board's load**
   (inferred; not a data sheet violation). In auto mode the part holds a minimum peak current (IPEAKMIN 0.55
   to 0.86 A, section 6.5) and lowers its frequency below the load that needs it (7.4.3.2); spread spectrum is
   off while the clock is slowed (7.3.7). DEC-026 chose forced PWM for U303 for this reason. Forced PWM here
   means MODE/SYNC high (over 1.6 V, 5.5 V absolute maximum): a schematic and layout change.
   *Added later on 2026-12-09:* the user had two strap positions put on the pin, so the table above shows pin 13
   as it was. It is now the net `3V3_MAIN_MODE`: R313 (2.2 kΩ) to 3V3_MAIN, fitted (forced PWM, the user's choice),
   and R314 (2.2 kΩ) to GND, not fitted (`placement/2026-12-09-u302-mode-strap/`).
2. **U302's capacitance at the regulator is TI's nominal, not its "minimum effective".** Table 8-4 asks 2 × 22 µF
   nominal and 40 µF minimum effective; two 22 µF 10 V parts at 3.3 V are a little under 40 µF. The four 10 µF
   on the rail make it up while R302 is fitted; with R302 out for bring-up the regulator runs on the two alone.
3. **U302's input margin rests on the LM74910's 34.0 V cut-off:** 36 V recommended, 42 V absolute maximum. U301
   has more room (40 V, 45 V for 200 ms).

## Not checked

The schematic drawing itself (connections come from the netlist export); Murata capacitors' effective values
under bias (estimated; only C302's Yageo curve was read); the 3V3_MAIN load current; U501's INH output levels;
layout beyond pad size, position and numbering.
