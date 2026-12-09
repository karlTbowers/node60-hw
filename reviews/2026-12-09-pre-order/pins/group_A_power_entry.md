# Pin-level check, group A: power entry (U201 to U203, Q201 to Q204, R201, D201)

Checked 2026-12-09 by a separate reviewing agent against the local data sheets, pin by pin; verified in part by
Claude (see `../REPORT.md`). Marks: **T** verified from data sheet text, **F** read from a data sheet figure
viewed as an image, **I** inferred.

**No pin-number, pin-name, net or package mismatch on any of the nine parts.**

## U201: LM74910HQRGERQ1

Data sheet: TI SNOSDE6C, December 2022, revised August 2025. Pin table: Table 5-1, pages 3 and 4; Figure 5-1
(RGE, 24-pin VQFN). Ratings: section 6.1, page 5, LM74910H-Q1 rows. Package drawing RGE0024T, exposed pad
2.1 ± 0.1 mm.

| Pin | Data sheet name | Symbol name | Net | Verdict | Note |
|---|---|---|---|---|---|
| 1 | DGATE | DGATE | DGATE | OK (T) | To both gates of Q201 and Q202, no series resistor (section 8.3.2.1). DGATE to A is 14 V max; FET VGS ±20 V. |
| 2 | A | A | VBAT_IN | OK (T) | Sources of Q201/Q202. Absolute maximum -65 to 74 V. C201 and C219 (100 nF each) give the 0.1 µF A to GND of section 6.3. |
| 3 | SW | SW | LM_SW | OK (T) | Top of the ladder (R204 107 kΩ). The switch is between A and SW (section 8.3.4), so the ladder reads VBAT_IN. Total 118.97 kΩ, under the 120 kΩ of section 9.2.3.8. |
| 4 | UVLO | UVLO | LM_UVLO | OK (T) | Recomputed: 5.47 V falling, 5.96 V rising. |
| 5 | OV | OV | LM_OV | OK (T) | Above R207 2.1 kΩ. Recomputed: 33.99 V rising, 31.2 V falling. |
| 6 | EN | EN | VBAT_D | OK (T) | Same net as VS. "Connect to VS pin for always ON operation". |
| 7 | SLEEP (active low) | ~{SLEEP} | INH | OK (T) | PHY's INH, R515 10 kΩ to GND. High threshold 1.05 V max; absolute maximum 74 V. |
| 8 | NC | NC | unconnected | OK (T) | |
| 9 | TMR | TMR | LM_TMR | OK (T) | C211 68 nF to GND. T(OC) = 1.2 × 68 nF / 82.3 µA = 0.99 ms. Pin limit 5.5 V. |
| 10 | IMON | IMON | unconnected | OK (T) | "If unused, leave it floating." |
| 11 | ILIM | ILIM | LM_ILIM | OK (T) | R208 26.7 kΩ to GND. Equation 3 with 49.9 Ω and 0.3 mΩ: 74.8 A. |
| 12 | FLT (open drain) | ~{FLT} | LM_FLT_L | OK (T) | R203 10 kΩ to 3V3_MAIN, to U401 B11. 0.33 mA against the 10 mA limit. |
| 13 | GND | GND | GND | OK (T) | |
| 14 | HGATE | HGATE | HGATE | OK (T), recorded deviation 1 | R202 10 Ω in series to the gates of Q203/Q204; C202 10 nF from gates to GND. |
| 15 | OUT | OUT | VBAT_PROT | OK (T) | Sources of Q203/Q204. OUT to VS is limited to +5 V; the FETs' body diodes hold it within a diode drop (I). |
| 16 | SLEEP_OV | SLEEP_OV | VBAT_PROT | OK (T), recorded choice 3 | "Connect to OUT for overvoltage clamp functionality." |
| 17 | NC | NC | unconnected | OK (T) | |
| 18 | ISCP | ISCP | LM_ISCP | OK (T) | R210 383 Ω to RS_SENSE_P (common-drain side, as Figure 8-7). Equation 6: 24.0 mV, 80 A. C213 to CS- not fitted (optional). |
| 19 | CS- | CS- | RS_SENSE_N | OK (T, F) | Shunt sense pad on the Q203/Q204 side, as Figure 9-1. |
| 20 | CS+ | CS+ | LM_CSP | OK (T) | R209 49.9 Ω (RSET) to RS_SENSE_P; C212 10 nF to CS-, as CCS+ in Figure 9-1 (F). See observation 1. |
| 21 | NC | NC | unconnected | OK (T) | |
| 22 | VS | VS | VBAT_D | OK (T) | Common-drain mid-point. C208 100 nF to GND, as Table 5-1 asks. |
| 23 | CAP | CAP | LM_CAP | OK (T) | C209 1 µF (100 V) to VBAT_D. Minimum 0.1 µF; section 9.2.3.2 recommends 10 × total Ciss = 0.61 µF for four FETs at 15.34 nF max. CAP to VS 15 V max. |
| 24 | C | C | VBAT_D | OK (T) | Drains of Q201/Q202. |
| 25 (pad) | RTN | RTN | unconnected | OK (T), recorded 5 | "Leave exposed pad floating. Do not connect to GND plane." RTN to GND -65 to 0.3 V. |

Voltage check: every battery-side pin (A, VS, C, EN, SW, OUT, SLEEP_OV, CS+, CS-, ISCP) is rated 74 V absolute
and 65 V operating. TMR, ILIM and IMON (5.5 V pins) carry only internal levels.

Data sheet oddities (not board issues): Table 5-1 gives the CS+ resistor as "50 to 100mΩ" while section 9.2.3.6
says 50 Ω to 100 Ω; section 6.3 lists "CAP to A" while Table 5-1 and section 8.3.1 say CAP to VS (the board
follows CAP to VS); Table 5-1's SW text mentions a VSNS pin this package does not have.

## U202: INA228AQDGSRQ1

Data sheet: TI SLYS022A, June 2020, revised June 2021. Figure 5-1 and Table 5-1, page 3. VSSOP (DGS) 10, drawing
DGS0010A (the footprint is named TSSOP-10 3 × 3 mm P0.5 DGS0010A: same package).

| Pin | Data sheet name | Symbol name | Net | Verdict | Note |
|---|---|---|---|---|---|
| 1 | A1 | A1 | GND | OK (T) | Table 7-2: GND/GND = 1000000 (0x40). |
| 2 | A0 | A0 | GND | OK (T) | |
| 3 | ALERT (open drain) | ~{ALERT} | INA228_ALERT_L | OK (T) | R213 10 kΩ to 3V3_MAIN, the part's own supply (ALERT limited to VS + 0.3 V). |
| 4 | SDA | SDA | I2C0_TELEMETRY_SDA | OK (T) | R407 2.2 kΩ to 3V3_MAIN. |
| 5 | SCL | SCL | I2C0_TELEMETRY_SCL | OK (T) | R406 2.2 kΩ to 3V3_MAIN. |
| 6 | VS | VS | 3V3_MAIN | OK (T) | 2.7 to 5.5 V. C214 100 nF. |
| 7 | GND | GND | GND | OK (T) | |
| 8 | VBUS | VBUS | VBAT_PROT | OK (T) | 0 to 85 V. Measures the protected rail. |
| 9 | IN- | IN- | RS_SENSE_N | OK (T) | "load side of sense resistor": R201 pad 3. |
| 10 | IN+ | IN+ | RS_SENSE_P | OK (T) | "power supply side": R201 pad 2. Taken at the shunt, not after R209. |

Ratings: common mode -0.3 to 85 V. The inputs sit behind the ideal diode, so a reversed battery does not reach
them. Section 9: the inputs withstand 0 to 85 V "regardless of whether the device has power applied or not",
which covers the parked state. SHUNT_CAL 4096 with CURRENT_LSB 260.4167 µA and 0.3 mΩ is right only with
ADCRANGE = 1 (±40.96 mV, 136.5 A full scale): a firmware setting.

## U203: TMP175AQDGKRQ1

Data sheet: TI SBOS759, November 2015. Pin figure and table page 3. VSSOP (DGK) 8, drawing DGK0008A.

| Pin | Data sheet name | Symbol name | Net | Verdict | Note |
|---|---|---|---|---|---|
| 1 | SDA | SDA | I2C1_TEMP_SDA | OK (T) | R420 2.2 kΩ to 3V3_MAIN. |
| 2 | SCL | SCL | I2C1_TEMP_SCL | OK (T) | R419 2.2 kΩ to 3V3_MAIN. |
| 3 | ALERT (open drain) | ALERT | TMP175_ALERT_L | OK (T) | R211 10 kΩ to 3V3_MAIN; TP211 on the net. |
| 4 | GND | GND | GND | OK (T) | |
| 5 | A2 | A2 | GND | OK (T) | Table 2: 0/0/0 = 1001000 (0x48). |
| 6 | A1 | A1 | GND | OK (T) | |
| 7 | A0 | A0 | GND | OK (T) | |
| 8 | V+ | V+ | 3V3_MAIN | OK (T) | 2.7 to 5.5 V. C215 100 nF (TI's figure shows 0.01 µF). |

## Q201 to Q204: IAUTN08S5N012LATMA1

Data sheet: Infineon IAUTN08S5N012L, Rev. 1.0, 2024-02-28. Page 1 circuit symbol (F): "Gate ON pin 1", "Gate LIN
pin 2", "Source pin 3-8", "Drain Tab". Package PG-HSOF-8-2; outline and footprint page 12 (F).

| Pin | Data sheet | Symbol name | Q201, Q202 net | Q203, Q204 net | Verdict | Note |
|---|---|---|---|---|---|---|
| 1 | Gate ON | G_ON | DGATE | HGATE_G | OK (F) | |
| 2 | Gate LIN | G_LIN | DGATE | HGATE_G | OK (F) | Both gates tied: the 1.15 mΩ figure applies with both at 10 V, and the capacitance table is given for "Gate ON and Gate LIN short-circuited". |
| 3 to 8 | Source | S | VBAT_IN | VBAT_PROT | OK (F) | |
| 9 (tab) | Drain | D | VBAT_D | VBAT_Q2D | OK (F) | |

Orientation: Q201/Q202 have source to the battery and drain to the mid-point; Q203/Q204 have drain to the shunt
and source to the output. This is TI's Figure 9-1.

Footprint `Infineon_PG-HSOF-8-2`: pads 1 to 8 are leads at 1.2 mm pitch (2.5 × 0.8 mm); pad 9 is the tab
(8.0 × 10.1 mm). Rotating Infineon's page 12 footprint (tab up, "Pin1" at the left end of the lead row) so the
tab points to +x puts pin 1 at the top of the lead column, where pad 1 is, at (-5.4, -4.2). Pads 1 and 2 are
separate from the six source pads.

Ratings: VDS 80 V; VGS ±20 V per gate; the controller drives 14.5 V at most. Not checkable: the suffix ATMA1
(the data sheet names only IAUTN08S5N012L and PG-HSOF-8-2).

## R201: BVR-Z-R0003-1.0

Data sheet: Isabellenhütte BVR (4026), issue 12 September 2024. Ordering code page 1; dimensions and pcb-layout
proposal page 2 (F). The data sheet does not number the terminals.

| Pad | Footprint position | Symbol name | Net | Verdict | Note |
|---|---|---|---|---|---|
| 1 | west end, large land (2.55 × 5.6 mm) | F1 | VBAT_D | OK (F) | Force, mid-point side. |
| 2 | west end, narrow land (2.55 × 0.9 mm) | S1 | RS_SENSE_P | OK (F) | Sense land of the same terminal as pad 1. |
| 3 | east end, narrow land | S2 | RS_SENSE_N | OK (F) | Sense land of the same terminal as pad 4. |
| 4 | east end, large land | F2 | VBAT_Q2D | OK (F) | Force, disconnect-FET side. |

Pads 1 and 2 are both at x -4.025; pads 3 and 4 both at x +4.025. Current flows VBAT_D to VBAT_Q2D, so
RS_SENSE_P is the higher node: right for U201 (CS+/ISCP on P through R209/R210, CS- on N) and for U202 (IN+ on
P, IN- on N). Lands against the data sheet proposal: l 10.6, c 5.5, w 7.3, a 0.9 (sense land), b 0.8 (gap); all
five match. Load: 1.08 W at 60 A and 1.92 W at the 80 A trip, against 5 W above 100 °C terminal temperature.

## D201: XLD8A24CAHM3_A/I

Data sheet: Vishay document 87200, revision 23-Jan-2026. Ordering information page 2 lists XLD8A24CAHM3_A/I
(AEC-Q101). DO-218AC; outline and mounting pad layout page 4 (F).

| Pad | Data sheet | Symbol name | Net | Verdict | Note |
|---|---|---|---|---|---|
| 1 | Lead 1 (small lead) | A1 | GND | OK (F) | Footprint pad 1 is the small land, 2.15 × 2.6 mm. |
| 2 | Lead 2, metal heatsink | A2 | VBAT_IN | OK (F) | Footprint pad 2 is the large land, 9.8 × 10.7 mm. |

Bidirectional ("no cathode marking on bidirectional types"). Lands match Vishay's layout: 15.30 mm overall,
3.35 mm gap. Stand-off 24 V; breakdown 26.7 to 29.5 V; clamp 18 to 26 V at 180 A (a snap-back part).

## Recorded deviations (not issues)

1. R202 is in series with the gates, with C202 from gates to GND; TI's Figures 8-2 and 9-1 put the resistor in
   series with the capacitor. Recorded on the LM74910H calculations page and its open items ("Not reviewed").
2. By TI's QGS limit (section 9.2.4), two of these FETs can switch every cycle only to about 10 to 13 kHz, not
   the 30 kHz ripple test. Recorded on the same page as an open item.
3. SLEEP_OV is on OUT (clamp while parked). Accepted 2026-10-28.
4. The 34.0 V cut-off is above D201's 29.5 V maximum breakdown, so D201 conducts before U201 cuts off. Recorded
   on the calculations page ("Why 34 V") and accepted 2026-10-28; the TVS is DEC-003.
5. U201's exposed pad (RTN) is unconnected, as the data sheet requires.

## Observations

1. RSET (R209) is 49.9 Ω against TI's recommended 50 to 100 Ω (section 9.2.3.6) (T): the nearest E96 value.
2. U201's RSET current (about 0.36 mA at 60 A) flows in the RS_SENSE_P copper it shares with U202's IN+ (I):
   microvolts against 18 mV; not measured.
3. U202's VBUS current with VS at 0 V (parked) is not in the data sheet (T). It is 1 MΩ active and 10 nA in
   shutdown mode, so up to 12 µA on the 52 µA budget if it mattered. Measure at bring-up.
4. Stale note: `CLAUDE.md` (DEC-028 entry) says `TMP175_ALERT_L` has no test point; the netlist has TP211 on it.

## Not checked

The MOSFET's orderable suffix; the shunt's terminal numbers (the data sheet has none); D201's holding voltage
after snap-back (not in the data sheet), which decides whether it releases at a 24 V jump start; INH's levels at
U201 pin 7; the calculations page line by line (the recomputed values agree with it: ladder thresholds, ILIM,
ISCP, T(OC), charge-pump capacitor, SHUNT_CAL); not every MOSFET land dimension.
