# Pin-level check, group C: 10BASE-T1S sheet (U501, FL501, K501, Q501, Q502, D501 to D504, Y501)

Checked 2026-12-09 by a separate reviewing agent against the local data sheets, pin by pin; flagged items were
then verified by Claude against the data sheet text (see `../REPORT.md`). Schematic connections come from
KiCad's netlist export; the KiCad symbols were not used as evidence.

Verdicts: OK = data sheet name and use agree; MISMATCH = the schematic does not meet a data sheet statement;
CHECK = agrees at pin level, but a data sheet condition is not shown to be met or could not be verified here.

| Part | Pins | Pin number to name | Use of each pin | Open points |
|---|---|---|---|---|
| U501 LAN8670D0-E/LMXVAO | 32 + pad | all 33 match | all correct for RMII | 1 MISMATCH (RBIAS resistor tolerance over temperature), 3 CHECK (VDDAU ramp rate, VDDAU bulk capacitor, no ferrite-bead positions) |
| FL501 ACT1210E-241-2P-TL00 | 4 | all 4 match | correct (windings 1-4 and 2-3) | none |
| K501 G6KU-2F-Y-T1-TRS DC3 | 8 | all 8 match | correct (coil polarity, poles, set/reset contacts) | 1 CHECK (must-set voltage at +125 °C against 3.3 V), 1 record error (the part's data sheet file does not cover the -T1 model) |
| Q501, Q502 DMC2710UVQ-7 | 6 each | all 6 match | correct (two inverters forming an H-bridge) | none |
| D501 to D504 VETH100A1DD1HG3-08 | 2 each | match | correct (bidirectional, line to GND) | none |
| Y501 ECS-3225SMVQ-500-DS-TR | 4 | all 4 match | correct | none (duty cycle has no margin on paper) |

## U501: Microchip LAN8670D0-E/LMXVAO

Data sheet: Microchip DS60001573K (LAN8670/1 Data Sheet, © 2025). Pin numbers from Figure 3-1 and Table 3-1
(pp. 12-13); functions from Tables 3-4 to 3-11 (pp. 17-22); straps section 3.5 (pp. 23-24); Table 3-13 (p. 24);
ratings Tables 7-1, 7-2, 7-8 (pp. 245-249); package 8.1 (pp. 265-267); ordering codes p. 276. Also read: AN1718
rev. D (DS60001718D, April 2026) and the EVB-LAN8670-RMII schematic EV06P90A rev. 4, sheets 3 and 4.

Package: LAN8670D0-E/LMXVAO = package LMX, 32-lead VQFN 5 × 5 × 1.0 mm, 3.4 mm exposed pad, wettable flanks.
Footprint `Microchip_LMX_VQFN-32-1EP_5x5mm_P0.5mm_EP3.5x3.5mm`: 32 pads 0.30 × 0.85 mm on 4.90 mm pad spacing,
centre pad 3.5 × 3.5 mm, pin 1 top left, counting counter-clockwise: recommended land pattern C04-2500 Rev B
(p. 267) exactly.

| Pin | Data sheet name (Table 3-1) | Symbol name | Net | Verdict | Note |
|---|---|---|---|---|---|
| 1 | INH | INH | `/INH` | OK | Table 3-7 (p. 20): P-channel open-drain output to VDDAU; "When used, this pin requires a pull-down resistor": R515 10 kΩ to GND. Load is R515 plus U302 EN, U201 SLEEP_N and the R437 header branch; IOH is 1.7 mA at VDDAU - 0.4 V (Table 7-8). The table has two sentences that disagree ("RESET_N assertion does not affect the state of this pin" and "high impedance when the device is in reset"); the first must be the operative one, since VDDP and so RESET_N are at 0 V during every wake-up (inferred). |
| 2 | COL | COL | `/T1S/T1S_COL` (R529 0 Ω to GND) | OK | Table 3-4, p. 19: "In RMII mode, this pin should be connected to VSS as it is unused and floating." Recorded (DEC-031 entry). |
| 3 | TXD3 | TXD3 | unconnected | OK | Table 3-4, p. 17: not used in RMII mode, "internally pulled-down to VSS". Recorded deviation from Microchip's RMII board (which grounds it). |
| 4 | TXD2 | TXD2 | unconnected | OK | As pin 3. |
| 5 | TXD1 | TXD1 | `/RMII0_T1S_TXD1` (U401 T4) | OK | Input, VDDP domain. |
| 6 | TXD0 | TXD0 | `/RMII0_T1S_TXD0` (U401 U4) | OK | Input, VDDP domain. |
| 7 | TXEN | TXEN | `/RMII0_T1S_TX_EN` (U401 R5), R514 10 kΩ to GND | OK | Table 3-4, p. 17: "A pull-down resistor is recommended to prevent incidental transmission". Fitted. |
| 8 | VDDP | VDDP | `3V3_MAIN` | OK | Table 3-11. Decoupling below. |
| 9 | GPIO0 | GPIO0 | `/T1S/T1S_LINK` (R527 0 Ω to U401 H1; R528 10 kΩ not fitted; TP510) | OK | Table 3-8, p. 21: driven low when unused, may be left open. As link status it needs LSCTL.LSPSEL = 010b, "LAN8670 pin 9 (GPIO0)" (register 0x12, p. 118): confirmed. Recorded: DEC-031. |
| 10 | RESET_N | ~RESET | `/RESET_L` | OK | Table 3-9, p. 22: active low, internal pull-up, VDDP domain. Minimum assertion 5 µs (Table 7-11, p. 251). Shared with the MCU reset (recorded, schematic review answers 2026-10-28). |
| 11 | TXER/ACMA/LINK | TXER/ACMA/LINK | `GND` (direct) | OK | RMII: the pin is ACMA (Table 3-13, p. 24). Table 3-8: "When unused, this pin is an input and should be connected to VSS." Firmware must never write LSPSEL = 011b (link status on pin 11): that would make a grounded pin an output. |
| 12 | TXCLK/RXPI | TXCLK/RXPI | unconnected | OK | RMII: RXPI (Table 3-13); "actively driven low and may be left unconnected" (Table 3-8). Recorded. |
| 13 | MDC | MDC | `/MDIO0_T1S_MDC` (U401 N3, TP503) | OK | Input (Table 3-6). |
| 14 | MDIO | MDIO | `/MDIO0_T1S_MDIO` (U401 P2; R507 10 kΩ to 3V3_MAIN; TP504) | OK | Table 3-6, p. 20: "Should be connected to VDDP via pull-up resistor"; no value given. 10 kΩ here, 4.7 kΩ on Microchip's board. |
| 15 | CRS/PHYAD4 | CRS/PHYAD4 | `/T1S/T1S_PHYAD4` (R512 10 kΩ to GND) | OK | "Not Used" in RMII (Table 3-13); strap only. PHYAD4 = 0. |
| 16 | RXD0/PHYAD2 | RXD0/PHYAD2 | `/RMII0_T1S_RXD0` (U401 T8), R510 10 kΩ to GND | OK | PHYAD2 = 0. |
| 17 | RXCLK/SMCLK/WAKE_OUT/LINK | RXCLK/SMCLK/WAKE_OUT/LINK | `/T1S/T1S_WAKE_OUT` (R525 0 Ω to U401 R2; R526 10 kΩ to GND; TP509) | OK | RMII: WAKE_OUT (Table 3-13); VDDP domain, push-pull. Table 3-7, p. 21: "When used, this pin requires a pull-down resistor." Fitted. Recorded: DEC-031. |
| 18 | VDDP | VDDP | `3V3_MAIN` | OK | |
| 19 | RXD1/PHYAD3 | RXD1/PHYAD3 | `/RMII0_T1S_RXD1` (U401 U7), R511 10 kΩ to GND | OK | PHYAD3 = 0. |
| 20 | RXDV/CRSDV/PHYAD1 | RXDV/CRSDV/PHYAD1 | `/RMII0_T1S_CRS_DV` (U401 R6), R509 10 kΩ to GND | OK | RMII: CRSDV (Table 3-13). PHYAD1 = 0. |
| 21 | RXER/PHYAD0 | RXER/PHYAD0 | `/RMII0_T1S_RX_ER` (U401 P6), R505 10 kΩ to 3V3_MAIN | OK | PHYAD0 = 1, so the SMI address is 00001b = 1. Pull-up on VDDP, as section 3.5 requires. |
| 22 | IRQ_N | ~IRQ | `/T1S_IRQ_L` (U401 P3; R508 10 kΩ to 3V3_MAIN; TP502) | OK | Table 3-9: open-drain, "requires a 10 kΩ (typical) pull-up to VDDP". |
| 23 | RXD2/MODE0 | RXD2/MODE0 | `/T1S/T1S_MODE0` (R513 10 kΩ to GND) | OK | MODE0 = 0. |
| 24 | RXD3/MODE1 | RXD3/MODE1 | `/T1S/T1S_MODE1` (R506 10 kΩ to 3V3_MAIN) | OK | MODE1 = 1. MODE[1:0] = 10b = "RMII mode with 50 MHz REFCLKIN" (Table 3-12, p. 23). |
| 25 | VDDAU | VDDAU | `VDDAU_AON` | CHECK | Correct supply (always-on 3.3 V). Two open points on this rail: issues 2 and 3. |
| 26 | RBIAS | RBIAS | `/T1S/T1S_RBIAS` (R501 12.4 kΩ to GND) | MISMATCH | Value correct. Tolerance: issue 1. |
| 27 | XTI/REFCLKIN | XTI/REFCLKIN | `/T1S/T1S_REFCLK` (R503 33 Ω from Y501) | OK | RMII: 50 MHz single-ended clock, 1.8 to 3.3 V (4.7.2 p. 33; 7.7.2 p. 264). Maximum input VDDA + 0.3 V (Table 7-2): Y501 runs from the same rail as VDDA. |
| 28 | XTO | XTO | unconnected | OK | Table 3-9: in RMII mode "must be left unconnected with <10 pF stray capacitance". |
| 29 | VDDA | VDDA | `3V3_MAIN` | OK | |
| 30 | TRXP | TRXP | `/T1S/T1S_PHY_P` (FL501 pin 2) | OK | Table 3-5. P runs FL501 2-3, C511, to `T1S_P`. |
| 31 | TRXN | TRXN | `/T1S/T1S_PHY_N` (FL501 pin 1) | OK | N runs FL501 1-4, C512, to `T1S_N`. Same winding assignment as AN1718 Figure 1-3 and the EVB (TRXN on 1-4, TRXP on 2-3). |
| 32 | WAKE_IN/WAKE_IO | WAKE_IN/WAKE_IO | `/T1S/T1S_WAKE_IN` (R523 2.2 kΩ to U401 R1; R524 10 kΩ to GND; TP508) | OK | Table 3-7, p. 20: VDDAU domain; when used needs a pull-up (to VDDAU only) or a pull-down: pull-down fitted. Maximum input VDDAU + 0.3 V. Driven level 3.3 V × 10/12.2 = 2.7 V against VIH 2.0 V (Table 7-8). Recorded: DEC-031. |
| 33 (pad) | VSS | VSS | `GND` | OK | Table 3-11: exposed pad to the ground plane through a via array. |

### Supplies and decoupling (section 6.4, pp. 229-231)

- Figure 6-6 (with sleep): 0.1 µF + 0.01 µF at each of the four supply pins, 10 µF on VDDAU and 10 µF on the
  switched 3.3 V. On the sheet, `3V3_MAIN` has C501/C503/C506 (10 nF), C502/C504/C507 (100 nF) and C505/C508
  (10 µF) for pins 8, 18 and 29: three pairs and two bulk capacitors, complete. `VDDAU_AON` has C509 10 nF and
  C510 100 nF. Which capacitor sits at which pin is a layout question the netlist cannot answer.
- Operating range 3.135 to 3.465 V on all three supplies (Table 7-2).

### Issues

1. **MISMATCH, unexplained: RBIAS resistor tolerance over temperature.** Table 3-9 (p. 22): "This pin requires
   connection of a 12.4 kΩ resistor to ground. Note: The resistor must be within ± 1% tolerance across the entire
   expected operating temperature range." R501 is Yageo AC0402FR-0712K4L: ±1 % at 25 °C with ±100 ppm/°C. From
   25 °C to +125 °C that adds up to 1.0 %, to -40 °C up to 0.65 %, so the worst case is about ±2 %, not ±1 %. A
   0.1 %, 25 ppm/°C part in the same 0402 pads stays inside ±0.35 %.
   *Added later on 2026-12-09:* R501 is now Susumu RG1005P-1242-B-T5 (0.1 %, ±25 ppm/K), so the table above
   shows pin 26's resistor as it was (`../r501/README.md`).
2. **CHECK: supply ramp rate on VDDAU.** Table 7-2 (p. 246, checked on the page image): "Power Supply Ramp Rate",
   minimum 300 µs/V, that is, no faster than about 1 ms for 3.3 V. `3V3_MAIN` comes from a buck with soft start
   and meets it. `VDDAU_AON` comes from U301 (TPS7B8133-Q1), which has no soft start: output current limit 180 to
   690 mA into C302 2.2 µF + 0.11 µF, and TI's power-up plot (Figure 7-8, 5 V version) shows the first 2.5 V in
   about 50 µs: roughly 20 to 90 µs/V. It happens once, when the battery is connected. The limit is read from the
   data sheet; the rail's real ramp is inferred, not measured.
3. **CHECK, minor: no 10 µF on VDDAU.** Section 6.4 and Figure 6-6 show a bulk capacitor, "typically 10 μF", on
   VDDAU. The rail's only bulk is the LDO's output capacitor C302 (2.2 µF) on the far side of the 0 Ω link R301.
   VDDAU draws 570 µA at most.
4. **CHECK, minor: no ferrite-bead positions.** Section 6.4 calls the beads optional but says "During the
   prototype phase, it is recommended to include the option for adding ferrite beads". Microchip's RMII board
   fits one on VDDA and one on VDDAU. Here VDDA and VDDP sit directly on the `3V3_MAIN` plane shared with the MCU.
5. **Firmware notes that follow from the wiring:** never select LSPSEL = 011b (pin 11 is grounded); WAKE_IN
   polarity active-high (recorded in DEC-031); the SMI address is 1.

### Recorded deviations (not issues)

- TXD2, TXD3 and pin 12 unconnected; COL to GND through R529 (DEC-031 entry).
- WAKE_IN, WAKE_OUT and GPIO0 to the MCU through removable links; pin 11 kept on VSS (DEC-031).
- "The VDDA supply must never exceed the VDDAU supply by more than 0.5 V" (Table 7-2 note 1; 7.6.5, p. 252):
  DEC-004 ("the always-on-first topology satisfies that rule by construction"). No sequencing diode is fitted
  (the data sheet calls it optional). The record does not analyse power-down.
- "Fully powered within 1 ms of INH" (4.14.1, p. 58): DEC-004 and the power page (GATE-NET-01).
- C510 reaches the VDDAU pin by a 12 mm loop (routing status).
- RESET_N shared with the MCU reset (schematic review answers, 2026-10-28).

Not checked for U501: the MCU ball functions at the other end of each line (GATE-MCU-01); RMII timing (the repo
has its own calculation); whether RESET_L stays low until Y501 is stable (ECS: start-up 10 ms max).

## FL501: TDK ACT1210E-241-2P-TL00

Data sheet: TDK "Common mode filters, Automotive signal line, ACT1210E type", dated 20240325: p. 1 (ratings) and
p. 3 (shape, land pattern, circuit diagram).

| Pin | Data sheet (circuit diagram, p. 3) | Symbol name | Net | Verdict | Note |
|---|---|---|---|---|---|
| 1 | winding A, end 1 (pairs with 4) | 1 | `/T1S/T1S_PHY_N` | OK | PHY side |
| 2 | winding B, end 1 (pairs with 3) | 2 | `/T1S/T1S_PHY_P` | OK | PHY side |
| 3 | winding B, end 2 | 3 | `/T1S/T1S_CMC_P` | OK | to C511 |
| 4 | winding A, end 2 | 4 | `/T1S/T1S_CMC_N` | OK | to C512 |

- Winding pairs 1-4 and 2-3, read from the circuit diagram figure. TDK prints "No polarity", so there is no dot
  to respect. Each line passes through its own winding with pins 1 and 2 both on the PHY side: a correct
  common-mode connection, the same as AN1718 Figure 1-3 and Microchip's board.
- Footprint `L_CommonModeChoke_TDK_ACT1210E_3.2x2.5mm`: pads 1 and 2 on one short side, 4 and 3 opposite, as the
  outline drawing; 4.1 mm over pads, 2.0 mm gap, 0.6 mm pads on 1.0 mm pitch = the recommended land pattern.
- Ratings: 80 V, 70 mA at 25 °C (derated at temperature), 4.1 Ω max per line.

## K501: Omron G6KU-2F-Y-T1-TRS DC3

Data sheet: Omron G6K, Cat. No. K106-E1-16 (0326), file `Omron/G6K/G6K-T1_Datasheet_EN.pdf`: model legend p. 1,
ordering p. 2, ratings and characteristics p. 3, engineering data p. 4, dimensions and terminal arrangement
pp. 6-7, precautions p. 12.

| Pin | Data sheet (terminal arrangement, top view, p. 7) | Symbol name | Net | Verdict |
|---|---|---|---|---|
| 1 | coil; "+" for S (set), "-" for R (reset) | S+ | `/T1S/T1S_TERM_COIL_S` (Q502 drains) | OK |
| 2 | pole A, contact closed with 3 in the drawn state | RST1 | `/T1S/T1S_N_DROP` (R516 1.5 kΩ) | OK |
| 3 | pole A, moving contact (common) | COM1 | `/T1S_N` | OK |
| 4 | pole A, contact open in the drawn state | SET1 | `/T1S/T1S_N_END` (R517 49.9 Ω) | OK |
| 5 | pole B, contact open in the drawn state | SET2 | `/T1S/T1S_P_END` (R519 49.9 Ω) | OK |
| 6 | pole B, moving contact (common) | COM2 | `/T1S_P` | OK |
| 7 | pole B, contact closed with 6 in the drawn state | RST2 | `/T1S/T1S_P_DROP` (R518 1.5 kΩ) | OK |
| 8 | coil; "-" for S, "+" for R | R+ | `/T1S/T1S_TERM_COIL_R` (Q501 drains) | OK |

- **Coil polarity** (read from the figure at 400 dpi; also read by Claude): the S column has "+" at pin 1 and
  "-" at pin 8, the R column the reverse. Set = pin 1 positive; reset = pin 8 positive. Matches the symbol and
  DEC-017.
- **Contacts** (read from the figure): the arms pivot on pins 3 and 6 and are drawn touching the pin 2 and pin 7
  sides. Omron does not say in words which state the drawing shows. It is taken as the reset state for two
  reasons: the single-side stable G6K-2F-Y on p. 6 has the identical contact drawing (there it must be the
  de-energised state) with operate polarity pin 1 positive, the same polarity as "S" here; and p. 12 says "The
  Latching Relay is reset before shipping". So reset closes 2-3 and 6-7 (1.5 kΩ legs, drop node) and set closes
  3-4 and 5-6 (49.9 Ω legs, end node). The set/reset state assignment is inferred. If it were the other way
  round, end and drop would be swapped, which firmware could correct and GATE-NET-02 would show.
- **Drive direction:** `T1S_TERM_END` high turns on Q501's N-channel (pin 8 to GND) while Q502's P-channel holds
  pin 1 at 3V3_MAIN: pin 1 positive = set = end-node legs. `T1S_TERM_DROP` high gives pin 8 positive = reset =
  drop legs. The net names agree with what the pins do.
- **Footprint** `Relay_DPDT_Omron_G6K-2F-Y`: pads 1-4 in one row at 0, 3.2, 5.4 and 7.6 mm, pads 8-5 opposite at
  7 mm row spacing, pads 0.8 × 1.8 mm = the "-Y" mounting dimensions on p. 7. The footprint is the data sheet top
  view turned 90°, not mirrored (checked by the sense of rotation 1, 4, 5, 8).
- **Part number:** G6KU = single-winding latching, 2F = outside-L surface mount, Y = 3.2/2.2 mm pitch, T1 =
  high-temperature model (-40 to +125 °C), DC3 = 3 V coil, 46.6 mA, 64 Ω, must set/reset 75 % max, maximum
  150 % (p. 3). Minimum set/reset pulse 10 ms.

### Issues

1. **Record error (not electrical): the data sheet file named for this part does not cover it.**
   `Omron/G6K/K106-E1.pdf` is Cat. No. K106-E1-15 (0925): it has no -T1 model and gives -40 to +85 °C. The -T1
   data are only in `Omron/G6K/G6K-T1_Datasheet_EN.pdf` (K106-E1-16). The symbol's Datasheet field should point
   at the newer file.
2. **CHECK: must-set voltage at +125 °C against a 3.3 V supply.** p. 3: must set and must reset 75 % of rated
   voltage max. (2.25 V), "at a coil temperature of 23°C". The p. 4 graph "Ambient Temperature vs. Must Set or
   Must Reset Voltage", T1 type, average value, rises from about 50 % at 23 °C to about 72 % at +125 °C (a factor
   of about 1.4, as copper's temperature coefficient predicts). The same factor applied to the 75 % limit gives
   about 3.15 V for a worst-case relay at +125 °C. The coil gets 3V3_MAIN less the two FET drops: about 3.2 V
   from a 3.3 V rail, less if the rail is low (the supervisor allows 3.10 V). A typical relay has ample margin
   (about 2.2 V needed); a worst-case one at +125 °C has none. Inferred; Omron gives no hot maximum. The relay is
   switched at commissioning and re-pulsed at cold boot, and a pulse that fails leaves it where it was.

Recorded (not issues): no distributor stock; no AEC qualification; 49.9 Ω legs rated 0.75 W against Microchip's
1 W; set = end node, reset (factory state) = drop node; H-bridge idle with both coil ends at 3V3_MAIN (DEC-017).

## Q501, Q502: Diodes DMC2710UVQ-7

Data sheet: Diodes Incorporated DMC2710UVQ, DS43454 Rev. 3-2, June 2022 (marked "Advanced Information"): p. 1
(internal schematic, top-view pin-out), pp. 2-4 (ratings, electrical characteristics), p. 10 (suggested pad
layout).

| Pin | Data sheet (top-view pin-out, p. 1) | Symbol name | Q501 net | Q502 net | Verdict | Note |
|---|---|---|---|---|---|---|
| 1 | S1 (N-channel source), at the dot | S1 | `GND` | `GND` | OK | |
| 2 | G1 (N-channel gate) | G1 | `/T1S_TERM_END` | `/T1S_TERM_DROP` | OK | R522 / R521 100 kΩ to GND |
| 3 | D2 (P-channel drain) | D2 | `/T1S/T1S_TERM_COIL_R` | `/T1S/T1S_TERM_COIL_S` | OK | |
| 4 | S2 (P-channel source) | S2 | `3V3_MAIN` | `3V3_MAIN` | OK | |
| 5 | G2 (P-channel gate) | G2 | `/T1S_TERM_END` | `/T1S_TERM_DROP` | OK | |
| 6 | D1 (N-channel drain) | D1 | `/T1S/T1S_TERM_COIL_R` | `/T1S/T1S_TERM_COIL_S` | OK | |

- Q1 is the N-channel, Q2 the P-channel (product summary and internal schematic, p. 1). The pin-out figure shows
  the leads by name without numbers: bottom row from the dot S1, G1, D2; top row D1, G2, S2 (top row also read
  by Claude). Pin numbers 1 to 6 follow from the dot and the usual counter-clockwise count (inferred for the
  numbers; the physical positions are read from the figure, and the footprint's pad positions agree).
- Each device is an inverter: N source to GND, P source to 3V3_MAIN, drains joined, gates joined. With R521/R522
  holding the gates low, both P-channels are on and both coil ends sit at 3V3_MAIN: no coil current through
  reset. Gate drive 0 / 3.3 V against VGS(th) 0.5 to 1.0 V and VGSS ±6 V; VDSS 20 V; coil current about 50 mA
  against 0.7 to 1.1 A. The body diodes clamp the coil.
- Footprint `Diodes_SOT-563`: six pads 0.30 × 0.67 mm, 0.5 mm pitch, 1.27 mm row spacing = suggested pad layout.

## D501 to D504: Vishay VETH100A1DD1HG3-08

Data sheet: Vishay VETH100A1DD1, document 86195, Rev. 1.3, 06-Feb-2026: pp. 1-2 and p. 5.

| Pin | Data sheet | Symbol name | Net (D501 / D502 / D503 / D504) | Verdict |
|---|---|---|---|---|
| 1 | terminal 1 (bar marking = pin 1) | A1 | `GND` on all four | OK |
| 2 | terminal 2 | A2 | `/T1S_P` / `/T1S_N` / `/T1S_P` / `/T1S_N` | OK |

"Single-Line Bidirectional ESD-Protection Diode", working range ±24 V, blocks -100 V to +100 V: electrically
symmetric, so which terminal faces the line does not matter. Footprint `Vishay_DFN1006-2B_1.0x0.6mm` matches.
Recorded: the capacitance budget with two pairs and the 24 V working-voltage risk (DEC-012 rev. C).

## Y501: ECS ECS-3225SMVQ-500-DS-TR

Data sheet: ECS Inc. ECS-3225SMVQ "SMD MultiVolt Crystal Oscillator, Tight Stability", Rev. 2024, p. 1.

| Pin | Data sheet (pad connections, p. 1) | Symbol name | Net | Verdict | Note |
|---|---|---|---|---|---|
| 1 | Tri-state | Tri-State | `3V3_MAIN` | OK | Tri-state function table: "0.7 * Vdd Min or NC" = output active. Tied to Vdd, so always on with the rail. |
| 2 | Gnd | GND | `GND` | OK | |
| 3 | Output | OUT | `/T1S/T1S_OSC_OUT` (R503 33 Ω to U501 pin 27; R504 33 Ω to `RMII0_T1S_REF_CLK`) | OK | |
| 4 | Vdd | VDD | `3V3_MAIN` | OK | 1.62 to 3.63 V. C513 100 nF; the land-pattern figure asks 0.01 to 0.1 µF between pads 4 and 2. |

- Part number: 500 = 50.000 MHz, D = ±20 ppm, S = -40 to +125 °C. The PHY asks ±100 ppm including aging, 45 to
  55 % duty and 840 ps peak-to-peak jitter (LAN8670 Table 7-28, p. 264). ECS: ±20 ppm all-inclusive, phase jitter
  0.5 ps max, duty cycle "45/55": the duty cycle meets the limit with no margin on paper.
- The output is rated for a 15 pF load; it feeds two branches, each behind 33 Ω. Not calculated here.
- Footprint `Oscillator_SMD_ECS_LGA-4_2.5x3.2mm_P2.3mm`: pads 1.1 × 1.3 mm on 2.3 × 1.9 mm centres; pad order
  checked against the top view, same sense of rotation, not mirrored.

## Line interface against AN1718 rev. D

- Order connector, ESD, termination, 100 nF DC block, choke, PHY: as AN1718 Figure 1-3 (DEC-012 rev. B).
- Termination legs 49.9 Ω / 1.5 kΩ in 1206, centre tap 100 nF 100 V 0805 with 100 kΩ 0805: as Table 1-2 (DEC-017).
- **Not recorded anywhere:** the DC-block capacitors C511/C512 are 1206 C0G 100 V (GCM31C5C2A104JE02L) where
  Table 1-2 lists "CAP, 0.1 uF, 100V, 0805" under a note that says not to deviate from listed sizes. Value and
  voltage agree; only the case size differs.

## What could not be checked

- Which state the relay's contact drawing shows is not stated by Omron; it is inferred (see K501).
- The SOT-563 pin numbers are not printed in the Diodes pin-out figure; they are taken from the dot.
- The real ramp of VDDAU_AON, the relay's hot operating voltage and the oscillator's duty cycle are bench
  measurements.
- Decoupling capacitor placement per pin, the exposed pad's via array and the choke's keep-out are layout.
- U401's side of every line, the supervisor's reset delay against Y501's 10 ms start-up, and PHY register
  settings are outside this group.
