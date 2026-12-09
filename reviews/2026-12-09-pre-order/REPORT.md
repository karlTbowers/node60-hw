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
