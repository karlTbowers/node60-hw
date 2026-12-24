# The T1S PHY for the prototypes: LAN8670 revision D0 or C2 (2026-12-17)

**Decided by the user on 2026-12-17 ("The order can wait till late January"): option 1, D0 bought and
consigned; DEC-030 stands.**

U501 is LAN8670D0-E/LMXVAO. DEC-030 (user, 2026-12-07) allows only revision D0, on prototypes and in production.
The architecture names `LAN8670D0T-E/LMX` (non-automotive, same die) as the prototype stand-in.

## Stock on 2026-12-17

| Ordering code | Revision | DigiKey | Mouser | JLC | Microchip Direct |
|---|---|---|---|---|---|
| LAN8670D0-E/LMXVAO | D0, automotive | not listed | not listed | not listed | not listed |
| LAN8670D0-E/LMX (tray) | D0 | 0 | 0 ("New Product") | 0 (C52047498, $7.61) | **465 incoming, estimated to ship 19 Jan 2027**; $2.81 at 1–24; factory lead time 6 weeks (30 Jan 2027) |
| LAN8670D0T-E/LMX (reel) | D0 | 0 | 0 | not listed | to order, multiples of 5,000, 20 Mar 2027 |
| LAN8670C2-E/LMX (tray) | C2 | 1,207 | 328 | **261 (C20901523, $6.95)** | 730 in stock, $3.53 |
| LAN8670C2T-E/LMX (reel) | C2 | 829 | 4,891 | 0 | to order, 10 Apr 2027 |

Newark lists none of them. The D0 is buyable only from Microchip Direct, and only from the incoming batch.
Five boards need 5. Observations, not quotes.

## What a C2 part would change on this board

From Microchip's data sheet DS60001573K (sections 3, 4.6, 4.13, 4.14, 4.21). C2 fits the footprint and the same
pins, and the board copper would stay as it is.

| Board function | With D0 | With C2 |
|---|---|---|
| T1S data link (RMII, PLCA) | yes | yes. Zephyr's `phy_microchip_t1s.c` (main, read 2026-12-17) identifies C1, C2 and D0 by PHY ID and loads each revision's configuration (AN1699) |
| `T1S_LINK_MCU` (DEC-031: GPIO0, pin 9, link status via LSCTL) | works | **dead.** Link status is D0 only (§4.21). On C2, GPIO0 is driven low when unused; it can give packet indication (TXPI or RXTXPI in RMII mode) |
| Force-on bench mode (J402 pins 10–12: PHY asleep, rails held up, MCU wakes it by `T1S_WAKE_IN_MCU`) | works: D0 does not need VDDA and VDDP off before a wake (§4.14) | **not allowed.** C2: "Once the device enters sleep, the VDDA and VDDP power supplies must be powered down prior to a wake-up event" (§4.13.1) |
| Wake from the bus | OPEN Alliance wake-up tone (TC10-compliant) | any energy on the line long enough, noise included; "not designed to meet" the OPEN Alliance sleep/wake specification (§4.13.2.1) |
| Wake forwarding onto the bus | compliant | "does not meet" the OPEN Alliance specification (§4.13.4.1), so it may not wake D0 nodes |
| WAKE_IN pin 32, WAKE_OUT pin 17 | yes | yes (WAKE_IO is D0 only and not used here) |
| Diagnostics | topology discovery, DCQ SQI, harness defect detection, PLCA error status in STS1 | none of those; older SQI and cable-fault registers in other places |
| Start-up time after reset (t_init) | about 900 µs | about 7 µs |

## The ways open

1. **D0 only, consigned (DEC-030 as it stands).** Buy LAN8670D0-E/LMX from Microchip Direct now, a few
   spares included, at about $2.81 each, and send them to JLC. The PCBA order then waits for that batch: about
   19 Jan 2027 at Microchip, plus shipping to JLC.
2. **C2 on the prototypes, as a written exception to DEC-030.** JLC supplies it (261 in stock). The board can be
   ordered now. Lost on those boards: the link-status line, the force-on bench mode with the PHY asleep, and
   compliant sleep and wake. Firmware has to cover both revisions anyway once D0 boards exist. A board can be
   changed to D0 later by hot-air rework (a bottom-side 32-VQFN with an exposed pad on a 2 mm, 6-layer board:
   preheat needed).
3. **U501 left off the JLC order, hand-fitted later.** Same rework as above, on every board, with no PHY at
   first bring-up.

Recommendation: **1**, if the order can wait until late January. The T1S link is the board's one critical link,
and the prototypes are where DEC-031's link-status, wake and force-on functions get proved. Testing those on C2
proves nothing for D0, and the firmware would need two code paths. If the order can't wait, **2**, with D0 fitted
by rework once the batch arrives.

Buying from Microchip Direct is the user's purchase. The 465 incoming are not reserved, so they could go to other buyers.
