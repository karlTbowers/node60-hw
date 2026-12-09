# Pin-level check, group D: output switches, flash, crystal, LEDs, headers

Checked 2026-12-09 by a separate reviewing agent against the local data sheets, pin by pin; its three concerns
were then verified by Claude (see `../REPORT.md`). Verdicts: OK = matches the data sheet; CHECK = works as wired
but a data sheet point needs a decision or a note; MISMATCH = disagrees with the data sheet. **No MISMATCH.**

| Part | Pin names | Net use | Footprint |
|---|---|---|---|
| U601, U701, U801 (TPS2HCS08AQPWPRQ1) | all 17 match, each instance | OK; 3 CHECK items, 3 recorded deviations | matches PWP0016P |
| U402 (IS25LP032D-JNLA3) | all 8 match | OK | matches SOIC-8 150 mil (N) |
| Y401 (ABM8AIG-16.000MHZ-8-1Z-T) | all 4 match | OK | pad positions and land pattern match |
| D401, D402 (TLMG1100 / TLMY1100) | data sheet gives A and C only, no pad numbers | OK: anode to resistor, cathode to GND | matches Vishay's recommended pad |
| J401 (FTSH-105-01-L-DV-K) | pad numbering matches Samtec's 01/02/03 scheme | OK | matches Samtec footprint rev. H |
| J402 (TSM-106-01-L-DV) | pad numbering matches Samtec's 01/02 scheme | OK; FTDI order not verifiable locally | matches Samtec footprint rev. F |

## U601, U701, U801: TI TPS2HCS08AQPWPRQ1

Data sheet: TI TPS2HCS08-Q1, SLVSHR0, May 2025 (initial release; packaging addendum dated 13-Aug-2026). Pin names
from Figure 5-1 and the table in section 5.2 "Pinout - Version A" (p. 4). Version B differs only at pins 4 (DI1)
and 5 (DI2); the symbol has DI and LHI, so it is the version A pinout. Nets are given as U601 / U701 / U801.

| Pin | Data sheet name | Symbol name | Net | Verdict | Note |
|---|---|---|---|---|---|
| 1 | GND | GND | GND | OK | No RGND/DGND network. Section 8.4.1.3 (p. 53) allows a series blocking device instead (option 1), which the LM74910H provides; Figure 9-6 is TI's layout without a ground network. |
| 2 | SNS | SNS | SW_SNS (local) | CHECK | R605/R705/R805 698 Ω and C604/C704/C804 4.7 nF C0G to GND, inside Table 9-1 (0.2 to 1.5 kΩ, 1 to 4.7 nF, p. 108), on the IC's own ground as 8.4.2.2 asks. The 10 kΩ tap to an MCU ADC ball is not in the data sheet: concern 2. |
| 3 | VDD | VDD | SW_VDD (local) | OK | R601/R701/R801 10 Ω from 3V3_MAIN and C603/C703/C803 470 nF, as Table 9-1 (RVDD 10 Ω, CVDD 470 nF). Range 3.0 to 5.5 V; about 30 mV is lost in the 10 Ω. Absolute maximum 7 V. |
| 4 | DI | DI | SW_DI (local) | OK | R602/R702/R802 10 kΩ to GND. Section 5.2 asks for 10 kΩ; 8.4.1.3 says to tie it to ground through RPROT if unused. With the reset default CHx_LH_IN = 00, DI low means outputs off in LIMP_HOME (Table 8-6, p. 33). |
| 5 | LHI | LHI | SW_LHI (shared) | OK | Active high. Driven by U401 G6; R603, R703, R803 10 kΩ each pull it down (3.3 kΩ together). VIH 1.65 V, VIL 0.8 V; absolute maximum is VBB. |
| 6, 7, 8 | VOUT1 | VOUT1 | OUT2 / OUT4 / OUT6 | OK, recorded deviation | Channel 1 on the even output (D31). C605/C705/C805 100 nF 100 V; Table 9-1 asks 22 to 100 nF. |
| 9, 10, 11 | VOUT2 | VOUT2 | OUT1 / OUT3 / OUT5 | OK, recorded deviation | Channel 2 on the odd output. C606/C706/C806 100 nF 100 V. |
| 12 | FLT / WAKE_SIG | ~{FLT}/~{WAKE_SIG} | SW1_FLT_L / SW2_FLT_L / SW3_FLT_L | OK | Open drain. R604/R704/R804 4.7 kΩ to the VDD pin's net, as 5.2 asks. No RPROT: concern 3. |
| 13 | SDI | SDI | SPI4_SWITCH1_MOSI / SPI5_SWITCH2_MOSI / SPI3_SWITCH3_MOSI | OK | Through R410/R413/R416 33 Ω at the MCU. |
| 14 | SDO | SDO | SW_SDO, then R608/R708/R808 33 Ω to the three `_MISO` nets | OK, recorded deviation | TI's RSDO 768 Ω not taken (S03 A). |
| 15 | CSN (nCS in Figure 5-1) | ~{CS} | SPI4_SWITCH1_CS_L / SPI5_SWITCH2_CS_L / SPI3_SWITCH3_CS_L | OK | Through R411/R414/R417 33 Ω. Internal 90 kΩ pull-up to VDD. |
| 16 | SCLK | SCLK | SPI4_SWITCH1_SCK / SPI5_SWITCH2_SCK / SPI3_SWITCH3_SCK | OK | Through R409/R412/R415 33 Ω. |
| 17 (pad) | VBB | VBB | VBAT_PROT | CHECK | The exposed pad is the supply, not ground: correct. C601/C701/C801 100 nF and C602/C702/C802 1 µF, both 100 V (CVBB2 100 to 2200 nF). Optional CVBB1 1 nF not fitted. Voltage: concern 1. |

Package: HTSSOP (PWP), 16 pins (packaging addendum, PDF p. 114). Drawing PWP0016P, 4229205/A (PDF pp. 118-120):
lands 1.5 × 0.45 mm at 0.65 mm pitch on a 5.8 mm span, thermal land 3.4 × 5 mm with a 2.78 × 3.313 mm mask
opening. The footprint has those figures, with pad 1 top left, 8 bottom left, 9 bottom right, 16 top right and
pad 17 the thermal land.

Other data sheet points, all met: the MCU I/O and VDD share one supply (text under Figure 9-2); the module TVS
(D1 in Table 9-1) is D201; TI recommends 5 V on VDD for lower quiescent current, and 3.3 V is within range.

### Concerns

1. **VBAT_PROT can sit above the switch's 28 V continuous rating.** Section 6.1 (p. 6): maximum continuous VBB
   28 V, load dump 36 V, transient 54 V, short-circuit supply capability 24 V. Table 9-4 (p. 111) says 24 to 35 V
   is survived but outputs are not short-circuit protected. The LM74910H cut-off is 34.0 V, so a sustained 28 to
   34 V input reaches the VBB pad.
2. **The SNS pin is not a steady analog output that SPI selects.** Section 8.4.2.2 (p. 56): the sense current is
   multiplexed onto SNS by the internal ADC scheduler. Section 8.4.2.1 (pp. 54-55): the sense circuitry is on
   only while ISNS1 or ISNS2 is being converted, in a round robin with seven other conversions. So `SW1_SNS` to
   `SW3_SNS` at the MCU (through R606/R706/R806 10 kΩ) would carry short alternating pulses; the telemetry
   comes from the SPI registers. The wiring is harmless and the RC values are as TI asks.
3. **No RPROT in the FLT lines (minor).** Figure 9-1 (p. 107) draws 10 kΩ between FLT/WAKE_SIG and the MCU; here
   `SWn_FLT_L` goes straight to U401. RPROT matters with a ground network or reverse battery, neither of which
   applies behind the LM74910H.

### Recorded deviations (not issues)

Channel 1 (pins 6 to 8) drives the even output and channel 2 (pins 9 to 11) the odd one (D31, and
`mcu-config.yaml`); SDO has 33 Ω, not TI's RSDO 768 Ω (S03 A); RSPI is 33 Ω against 22 Ω typical.

## U402: ISSI IS25LP032D-JNLA3

Data sheet: ISSI IS25LP032D / IS25WP032D, Rev. A16, 11/01/2024. Pin names from section 1, 8-pin SOIC 150 mil
(package N), p. 7; functions from section 2, pp. 9-10.

| Pin | Data sheet name | Symbol name | Net | Verdict | Note |
|---|---|---|---|---|---|
| 1 | CE# | ~{CE} | SPI2_FLASH_CS_L | OK | R401 10 kΩ to 3V3_MAIN; section 9.8 (p. 107) recommends a pull-up on CE#. |
| 2 | SO (IO1) | SO/IO1 | SPI2_FLASH_MISO | OK | |
| 3 | WP# (IO2) | ~{WP}/IO2 | FLASH_WP_L | OK | R402 10 kΩ to 3V3_MAIN; hardware write protect unused, as recorded. |
| 4 | GND | GND | GND | OK | |
| 5 | SI (IO0) | SI/IO0 | SPI2_FLASH_MOSI | OK | |
| 6 | SCK | SCK | SPI2_FLASH_SCK | OK | Through R418 33 Ω at the MCU. |
| 7 | HOLD# or RESET# (IO3) | ~{HOLD}/~{RESET}/IO3 | FLASH_HOLD_L | OK | R403 10 kΩ to 3V3_MAIN plus U401 A1. Default function is HOLD# (note 1, p. 8). |
| 8 | Vcc | VCC | 3V3_MAIN | OK | 2.30 to 3.60 V operating, absolute maximum 6.0 V. C423 100 nF beside it on the sheet. |

The J option ships with QE = 0, so pins 3 and 7 act as WP# and HOLD# and need their pull-ups; both are fitted.
Part number (section 11): J = standard, N = 8-pin SOIC 150 mil, L = green, A3 = -40 to +125 °C;
IS25LP032D-JNLA3 is in the valid list. Footprint `SOIC-8_3.9x4.9mm_P1.27mm` matches.

## Y401: Abracon ABM8AIG-16.000MHZ-8-1Z-T

Data sheet: Abracon ABM8AIG, revised 06-13-19, "Mechanical Dimensions" page (p. 3, page image and its text).

| Pin | Data sheet function | Symbol name | Net | Verdict |
|---|---|---|---|---|
| 1 | Crystal | 1 | FXOSC_EXTAL (U401 K1, C424 10 pF) | OK |
| 2 | GND, connected to lid | G | GND | OK |
| 3 | Crystal | 3 | FXOSC_XTAL_X (R408 0 Ω, C425 10 pF) | OK |
| 4 | GND, connected to lid | G | GND | OK |

Abracon's top view puts #1 bottom left, #2 bottom right, #3 top right, #4 top left, with 1.4 × 1.2 mm pads on
2.2 × 1.6 mm centres. The footprint `Crystal_SMD_NDK_NX3225SA-4Pin_3.2x2.5mm` (drawn from NDK's pattern) has the
same positions and sizes, so the crystal sits on diagonal pads 1 and 3 in both. Part number decode (p. 2): CL
8 pF, tolerance "1" = ±10 ppm, stability "Z" = ±50 ppm, temperature blank = -40 to +125 °C. ESR 70 Ω max.

## D401 (TLMG1100-GS15) and D402 (TLMY1100-GS15)

Data sheet: Vishay document 83173, Rev. 3.7, 23-Jul-2026; package drawing p. 12 (page image). The data sheet
marks terminals A and C only. Pad numbers are the library's: pad 1 cathode, pad 2 anode.

| Part | Pin | Terminal | Net | Verdict | Note |
|---|---|---|---|---|---|
| D401 | 1 | cathode | GND | OK | |
| D401 | 2 | anode | LED_AWAKE_A | OK | R438 383 Ω from 3V3_MAIN, about 3.1 mA at VF 2.1 V typ. |
| D402 | 1 | cathode | GND | OK | |
| D402 | 2 | anode | LED_STATUS_A | OK | R439 383 Ω from LED_STATUS (U401 N17). |

Ratings (p. 2): IF 30 mA, VR 12 V, -40 to +105 °C (accepted by the user as bring-up parts). Vishay's recommended
pad is 0.6 × 0.8 mm with a 0.85 mm gap; the footprint has exactly that.

## J401: Samtec FTSH-105-01-L-DV-K

Documents: footprint drawing FTSH-1XX-XX-XXX-DV-XXX rev. H; part drawing rev. FZ.

Samtec's footprint drawing (sheet 1, page image) puts 01 at one end of one row, 02 opposite it and 03 next to
01. The footprint has pad 1 at (-2.035, -2.54), pad 2 at (+2.035, -2.54), pad 3 at (-2.035, -1.27): the same
scheme and handedness. Pads are 2.79 × 0.74 mm on a 6.86 mm span at 1.27 mm pitch, as drawn. Handedness matters
because -K is the keying shroud for the FFSD cable; its slot is on the row holding position 01.

| Pin | Net | Verdict | Note |
|---|---|---|---|
| 1 | 3V3_MAIN | OK | VTref. |
| 2 | SWD_DIO | OK | U401 F6, R404 10 kΩ up. |
| 3 | GND | OK | |
| 4 | SWD_CLK | OK | U401 F7, R405 10 kΩ down. |
| 5 | GND | OK | |
| 6 | SWD_SWO | OK | U401 G8. |
| 7 | not connected | OK | Key position; pin fitted. The cable's pin 7 hole is recorded as not checked. |
| 8 | JTAG_TDI | OK | U401 F8; R421 not fitted (recorded). |
| 9 | GND | OK | |
| 10 | RESET_L | OK | |

NXP's MR-CANHUBK344 schematic, sheet 8, shows P7A, an FTSH-105-01-L-DV, with the same assignment (also read by
Claude). NXP puts 120 Ω in pin 1; Node60 has none, a design choice. Operating range -55 to +125 °C.

## J402: Samtec TSM-106-01-L-DV

Documents: "Recommended PCB layout for TSM (double vertical)" rev. F; part drawing rev. DR; catalog page.

Samtec puts 01 and 02 facing each other at one end, with 03 beside 01. The footprint has pad 1 at
(-2.475, -6.35), pad 2 at (+2.475, -6.35), pad 3 at (-2.475, -3.81): the same scheme. Pads are 3.68 × 1.27 mm,
2.54 mm pitch, as drawn. The header has no key, so only the board's pin 1 mark orients the cable.

| Pin | Net | Verdict | Note |
|---|---|---|---|
| 1 | GND | OK | Cable GND. |
| 2 | GND | OK | |
| 3 | UART0_DEBUG_RTS_L_HDR | OK | R432 2.2 kΩ; cable CTS#. |
| 4 | UART4_SPARE_RX_HDR | OK | R435 2.2 kΩ. |
| 5 | not connected | OK | Cable +5 V, correctly open. |
| 6 | UART4_SPARE_TX_HDR | OK | R434 2.2 kΩ. |
| 7 | UART0_DEBUG_RX_HDR | OK | R431 2.2 kΩ; cable TXD. |
| 8 | GND | OK | |
| 9 | UART0_DEBUG_TX_HDR | OK | R430 2.2 kΩ; cable RXD. |
| 10 | FORCE_ON | OK | R436 2.2 kΩ from VDDAU_AON. |
| 11 | UART0_DEBUG_CTS_L_HDR | OK | R433 2.2 kΩ; cable RTS#. |
| 12 | INH_HDR | OK | R437 2.2 kΩ to INH. Pads 10 and 12 are neighbours in the even row, so a 2.54 mm shunt joins them. |

The catalog gives "-55 °C to +105 °C with Tin; -55 °C to +125 °C with Gold". The -L plating is gold on the
contact with a matte tin tail, and the page does not say which figure applies. J402 is bench only.

## Not checked

The FTDI TTL-232R-3V3 pin order (no FTDI document is in the local library); the Arm Cortex debug assignment
against Arm's or SEGGER's own document (compared with NXP's board schematic instead); the LED body marking
against the footprint's pad 1, and pick-and-place rotation; the MCU side of every net (GATE-MCU-01); the
footprint copies inside `node60.kicad_pcb` (library footprints compared); whether a later revision of SLVSHR0
exists; the S32K344 injection limit for the SNS tap if SNS saturates.
