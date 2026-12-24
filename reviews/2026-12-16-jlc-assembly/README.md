# JLC assembly of the prototypes: first pass (2026-12-16)

The user's plan: JLCPCB builds and assembles the prototype boards, with parts from JLC's library where it can,
non-automotive substitutes where it must, and the input and output connectors (and anything JLC lacks or
overprices) soldered by hand. This is a first pass over the whole BOM; nothing on the schematic or board changed.

`jlc_bom_draft.csv` has one line per production part number (76 fitted lines, 261 parts a board), written by
`make_bom.py` from the schematic. JLC figures (LCSC number, stock, unit price) were read from
jlcpcb.com/parts on 2026-12-16 through the page's own search; DigiKey figures are from
`../2026-12-09-pre-order/bom-stock/stock.json` (a week old). Observations, not quotes.

## The short answer

Most of the automotive BOM is already in JLC's library. Only a few parts need a non-automotive substitute.

| How | Lines | Parts a board | Meaning |
|---|---|---|---|
| KEEP | 45 | 199 | the production part itself, in stock at JLC |
| SUB | 16 | 32 | a substitute in stock at JLC, same footprint (11 of the 16 are passives; the output switch since 2026-12-17) |
| CONSIGN | 7 | 10 | not enough at JLC: buy it (DigiKey) and send it in, or use JLC's global sourcing |
| HAND | 5 | 14 | soldered by us: J901–J912, the REDCUBEs, D201, C207 |
| OPEN | 3 | 6 | no production part anywhere; a decision is needed (below) |

**None of the parts is a JLC "Basic" part.** All are "Extended". On Standard PCBA that no longer matters for
fees. JLC's price page (updated 2026-10-22) charges $1.53 feeder loading for each part type, Basic or Extended.
The $3.07 Extended fee applies only to Economic PCBA, which this board can't use (two sides, a BGA, 6 layers).
So swapping passives to Basic parts would save little. Cutting the number of distinct part types saves $1.53 a type.

## Cost picture for 5 boards (estimate)

| Item | About |
|---|---|
| Setup, two-sided Standard PCBA | $51 |
| Stencil, two-sided | $16 |
| Feeder loading, ~71 part types × $1.53 | $109 |
| X-ray (BGA, QFNs, exposed pads; ~40 parts at $0.82) | $33 |
| SMT joints (~1,300 a board × $0.0016) | $10 |
| Parts JLC supplies (KEEP, SUB and the OPEN candidates, at JLC's unit prices) | $354 |
| Consigned parts (MCU, FETs, shunt, L302, C202, TPS3702 at DigiKey; the PHY at Microchip Direct) | not priced; the 5 MCUs dominate |
| PCBs (DEC-027 rev. C quote) | $228 |

Roughly $800 before the consigned parts and shipping, so about $1,000–1,100 for five boards. Not counted:
hand-soldered connectors, JLC's attrition extras (small), customs.

**Single-sided assembly is possible but not worth it.** Besides test pads and the through-hole connectors, the top side carries
38 parts: 22 capacitors round U401 (most 0402, on via pairs under the BGA), plus C511/C512, the LEDs, R430–R435/R438/R439, D201, C207, J401 and J402.
Hand-soldering those saves about $34 of setup and stencil.

## Parts that must be consigned (bought and sent to JLC)

- **U401 S32K344EHT1MMMST.** JLC lists it with no stock; DigiKey had 755. It is a BGA, so JLC must place it.
  **JLC's in-stock S32K344NHT1MMMST is not a substitute:** in NXP's ordering code (S32K3xx data sheet Rev. 14,
  Figure 17) the letter after "344" is the Ethernet option, and N means no Ethernet MAC. Our part's E means a 100 Mbps MAC.
- **U501 LAN8670D0-E/LMX** from Microchip Direct (decided 2026-12-17, see Decided below). The order waits for it.
- Q201–Q204 IAUTN08S5N012 (JLC has 17, 5 boards need 20), R201 BVR shunt, L302 Würth 0.56 µH, C202
  (no 10 nF 100 V C0G 0603 at JLC), U304 TPS3702AX33Q1 (JLC has exactly 5). U201 LM74910H: JLC has 8, enough
  if ordered soon.

## Decided

- **U601/U701/U801 (user, 2026-12-17: "Yes, use TPS2HCS10A"): the prototypes get TPS2HCS10AQPWPRQ1** (C52150772,
  JLC 25 on 2026-12-16; five boards need 15) in place of TPS2HCS08AQPWPRQ1, of which none was in stock anywhere.
  Same pins, pad and register map; 11.3 mΩ, 7 A per channel with both on at 85 °C, current limit 10 to 25 A.
  Production stays TPS2HCS08A, and GATE-THM-01's 10 A dual-channel test must be run on it. Firmware: accept
  DEV_ID FFF4h, `ILIMIT_SET` 0x6 at most, the 10A's inrush and slew tables. Comparison in `output-switch.md`.
  Not yet done: a decision record on the site, the schematic or a KiCad variant, buying the parts into the JLC
  account's inventory (the user's purchase).

- **U501 (user, 2026-12-17: "The order can wait till late January"): revision D0, bought and consigned; DEC-030
  stands.** LAN8670D0-E/LMX (non-automotive, same die) from Microchip Direct: 465 incoming, estimated to ship
  19 Jan 2027, $2.81 each; none at DigiKey, Mouser, Newark or JLC. The PCBA order waits for it. Buying it (a few
  spares included) and sending it to JLC is the user's to do; the batch is not reserved. Comparison in `phy.md`.

## Decisions needed (OPEN)

| Part | Production | Candidate | What changes |
|---|---|---|---|
| U202 | INA228 (none anywhere) | **INA237AIDGSR**, JLC 11,554 | Same pins (Table 5-1 of both data sheets, read). 16-bit, not 20-bit. SHUNT_CAL constant 819.2 × 10⁶ instead of 13107.2 × 10⁶. Firmware change. Or leave U202 off the prototypes |
| U302 | LMQ66430MC3 (none anywhere) | LMQ66420MC3RXBRQ1, consigned (JLC 3, DigiKey 17) | Same family and pins, 2 A instead of 3 A |
| D501–D504 | VETH100A1DD1HG3-08 (none anywhere) | PESD24VF1BLYL (0.3 pF, DFN1006-2), JLC 467,555; **not checked** | Must be checked against DEC-012's line capacitance and voltage before use. Or fit none on the prototypes |

Other substitutes worth a look before ordering:

- K501: G6KU-2F-Y-TR DC3 is the +85 °C part with the standard coil, so DEC-017 rev. B's set-voltage figures differ.
- Y501: SG-8018CE 50 MHz. Check pin 1's function and the edge rate against RMII timing.
- R605/R705/R805: RT0603BRD07698RL. Data sheet not read.
- C207: a plain electrolytic would have much higher ESR than the hybrid. Hand-soldering the Nichicon is easier.

## How the prototype BOM would live in the project

- **The handbook already has a route for this.** Rule 2 of chapter 03 asks for AEC-Q at Grade 1 "or the exception is written
  into the architecture document". Chapter 05 and D-46 define JLC boards: the board's `CLAUDE.md` names JLC
  assembly, each part gets an `LCSC` field (its MPN must match the symbol's), or `CONSIGNED` with a `Consigned` field.
  So this is not a handbook disagreement, provided the substitutes are recorded as an exception (a decision record).
- **KiCad 10.0.8 has design variants** (`kicad-cli sch export bom --variant`, `pcb export pos --variant`). A
  `JLC-proto` variant could override MPN, LCSC and DNP per symbol and leave the production fields as they are.
  Not yet tried on this project: check that a variant can override arbitrary fields before relying on it.
- The pick-and-place file must drop test pads, fiducials and the hand-soldered parts. JLC rejects a CPL whose
  designators aren't in the BOM.
