# Live stock of the whole BOM (observed 2026-12-09)

Every part number on the schematic (79 BOM lines, 77 bought part numbers, 263 fitted parts a board) looked up
at DigiKey, Mouser and Newark through the library's `distributor_lookup.py`; `stock.json` has every line.
These are dated observations, not quotes. Newark's listings carry no stock figure in this lookup, so "Newark"
below means only that a listing exists. Five boards are the order in view.

## No stock at DigiKey or Mouser

| Part | Where | Per board | DigiKey | Mouser | Newark listing | DigiKey's lead time |
|---|---|---|---|---|---|---|
| LAN8670D0-E/LMXVAO | U501, the PHY | 1 | not listed | not listed | none | - |
| TPS2HCS08AQPWPRQ1 | U601, U701, U801 | 3 | 0 | 0 ("New Product") | none | 26 weeks |
| INA228AQDGSRQ1 | U202 | 1 | 0 | 0 | none | 26 weeks |
| LMQ66430MC3RXBRQ1 | U302, the 3.3 V buck | 1 | 0 | 0 | none | 26 weeks |
| IS25LP032D-JNLA3 | U402, the flash | 1 | 0 | 0 | yes | 30 weeks |
| G6KU-2F-Y-T1-TRS DC3 | K501 | 1 | 0, not normally stocked | 0 | yes | 8 weeks |
| VETH100A1DD1HG3-08 | D501 to D504 | 4 | 0 | 0 | none | 39 weeks |
| AC0402FR-07383RL | R210, R438, R439 | 3 | 0, not normally stocked | 0 | none | 24 weeks |
| AC0603KRX7R6BB225 | C302, C421 | 2 | 0 | 0 | none | 36 weeks |

Eight of these nine can stop a build; the 383 Ω resistor and the 2.2 µF capacitor have library alternates or
easy substitutes, the six semiconductors and the relay do not. The PHY in revision D0 is not listed at any of
the three (DEC-030 allows only D0).

## The makers' own stores and Newark (same day, read in the browser)

| Part | Where looked | What it shows |
|---|---|---|
| TPS2HCS08AQPWPRQ1 | ti.com | "Out of stock" (quantities and dates need a login). Newark: not in its catalogue |
| INA228AQDGSRQ1 | ti.com | "Out of stock" |
| LMQ66430MC3RXBRQ1 | ti.com | "Out of stock" |
| LAN8670D0-E/LMXVAO | microchipdirect.com | Not listed. The non-automotive LAN8670D0-E/LMX is "available to order", estimated to ship 22 Jan 2027 (6 weeks). In stock there: LAN8670C2-E/LMX, 730 (revision C2, which DEC-030 rules out) |
| IS25LP032D-JNLA3 | Newark | "Available to order", maker's lead time 16 weeks (also as -TR) |
| G6KU-2F-Y-T1-TRS DC3 | Newark | "Available to order", 10 weeks. The 5 V and 12 V coils: 900 in stock each (DEC-017 rejected both) |
| VETH100A1DD1HG3-08 | Newark | Not in its catalogue |

So none of the seven parts without a substitute can be bought from stock anywhere that was looked at. The
shortest paths seen: the PHY as LAN8670D0-E/LMX (not the automotive VAO code) in about 6 weeks, the relay in
8 to 10 weeks, the flash in 16 weeks, the TI parts at 26 weeks by DigiKey's figure. Not looked at: Vishay's and
ISSI's own channels, Arrow, Avnet, Future, Rochester, brokers, samples from the makers, and TI's dates behind
its login.

## Thin

| Part | Where | Per board | DigiKey | Mouser |
|---|---|---|---|---|
| 74660016R (REDCUBE) | J901, J902, J910, J911 | 4 | not listed | 665 |
| ATM13-2P-BM04 | J903, J912 | 2 | 2 | 110 |
| AC0402FR-0726K7L | R208 | 1 | 64 | 184,801 |
| ECS-3225SMVQ-500-DS-TR | Y501 | 1 | 144 | see `stock.json` |
| AT13-2P-BM04 | J904 to J909 | 6 | 169 | see `stock.json` |
| ACT1210E-241-2P-TL00 | FL501 | 1 | 179 | see `stock.json` |
| GCM31C5C2A104JE02L | C511, C512 | 2 | 230 | listed, no figure |

Enough for five boards at one distributor or the other in every case.

## The rest

64 of the 79 lines have 100 or more at DigiKey (and at least ten boards' worth). JP401 (the shunt) is at
Mouser (205,685). The two busbars are made, not bought.

## Not checked

- Newark's stock figures; TI's, Microchip's and the other makers' own stores; brokers.
- Prices (the lookup gives DigiKey's part numbers and stock, not a costed BOM).
- Whether the distributors' zero is a true zero or an allocation: DigiKey reports the quantity as empty, with
  0 in every packaging line; Mouser's availability field is empty.
