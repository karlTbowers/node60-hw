# Output switch for the prototypes: TPS2HCS10A-Q1 in place of TPS2HCS08A-Q1 (2026-12-16)

U601, U701 and U801 are TPS2HCS08AQPWPRQ1. On 2026-12-16 none was in stock at DigiKey, Mouser, Newark or JLC
(`distributor_lookup.py`; DigiKey gave 26 weeks on 2026-12-09). JLC has **25 TPS2HCS10AQPWPRQ1** (C52150772,
$6.34 each at 1+). Five boards need 15. It is also zero at DigiKey and Mouser, so JLC's 25 are the only stock found.

**Decided by the user on 2026-12-17 ("Yes, use TPS2HCS10A"): TPS2HCS10A on the prototype boards; production
stays TPS2HCS08A.**

Sources read: TI data sheets SLVSGY2A (TPS2HCS10-Q1, Oct 2025) and SLVSHR0 (TPS2HCS08-Q1, May 2025). Sections 5,
6.1 to 6.7 and the register map (8.5 / 8.6) were compared line by line after normalizing the text.

## What is the same

- **Pins and package:** version A has the same 16 pins and VBB pad (§5.2 in both), PWP HTSSOP-16. No copper change.
- **Qualification:** AEC-Q100 Grade 1, 36 V load dump. It is still an automotive part, so no non-automotive exception is needed for this line.
- **Supply ranges, UVLO, logic levels, FLT, VDD:** same rows. Our parts round the switch (R601 10 Ω VDD, R602/R603
  DI and LHI, R604 4.7 kΩ FLT pull-up, C602 to C604) follow the same pin text.
- **Current sense:** KSNS1 5000 and KSNS2 1400. TI's KSNS rows are measured with RSNS 698 Ω, which is our R605/R705/R805. The ADC is
  the same (VREF 2.81 V, 10-bit), so **19.7 mA per count as on the outputs page.** Sense-ratio error at 10 A is ±5 %
  (08: ±4 %) and at 100 mA ±20 % (08: ±18 %).
- **SPI:** same 8 MHz limit, same timing rows. Our 5 MHz bus (DEC-018 rev. C) is unchanged. TI's SDO test
  condition names a 0.47 kΩ protection resistor instead of 0.22 kΩ.
- **Register map:** same addresses and fields, including the SPI watchdog, PWM_CHx, ADC_RESULT_CHx_I, I2T_CONFIG
  (NOM_CUR 4 to 15 A), CAP_CHRG and the LPM registers.

## What differs

| | TPS2HCS08A | TPS2HCS10A |
|---|---|---|
| RON, 25 °C / 150 °C | 8.9 / 17.8 mΩ | 11.3 / 22 mΩ |
| Continuous current, both channels on, 85 °C | 8 A | **7 A** |
| Continuous current, one channel on, 85 °C | 13 A | 12 A |
| Overcurrent (IOCP) range, `ILIMIT_SET_CHx` | 0x0–0xA, 10 to 55 A | **0x0–0x6, 10 to 25 A** |
| IOCP in parallel mode | to 40 A | to 20 A |
| `ILIM_CONFIG_CHx` reset | 0x0088 (40 A, inrush 6.8 A) | 0x0066 (25 A, inrush 3.8 A) |
| Inrush current-regulation steps | 1.6 to 12 A | 1.5 to 11.3 A (about 7 % lower each) |
| Slew-rate steps (`SLRT_CHx`) | 0.25 to 0.55 V/µs | 0.14 to 0.32 V/µs (slower) |
| DEV_ID, version A | FFF0h | **FFF4h** |
| Retry foldback, IOCP temperature compensation | above 47.5 A | none (IOCP never reaches it) |
| RθJA | 32.1 °C/W | 33.0 °C/W |

At 10 A the 10A dissipates 1.13 W per channel cold and 2.2 W hot, against 0.89 and 1.78 W.

## What it means for the prototypes

- **Bring-up below 7 A per channel with both channels on is inside its rating.** Up to 12 A is allowed with one channel of a pair on.
- **It cannot clear the 10 A release blocker.** GATE-THM-01's dual-channel 10 A thermal test must be done on
  TPS2HCS08A parts. Results from a 10A board don't carry over.
- **Loads with big inrush:** a cold halogen headlamp can draw several times its running current for milliseconds.
  The 08 can set IOCP to 55 A; the 10A stops at 25 A, so such a load may need the capacitive-charging mode
  (current regulation during inrush, up to 11.3 A) or a lower-inrush bench load. Not calculated for any particular lamp.
- **Firmware:** read DEV_ID and accept FFF4h as well as FFF0h. Never write `ILIMIT_SET_CHx` above 0x6 (codes 0x7 to
  0xA are not defined on the 10A). Use the 10A's tables for inrush and slew.
- **Stock:** JLC's 25 is the only stock found and could go. Buying 15 or more into the JLC account's parts
  inventory now would hold them for the order.

Not done: the 10A's application and layout sections (§9) were not compared, and TI's errata, if any, were not looked for.
