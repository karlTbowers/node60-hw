---
id: DEC-030
title: Only revision D0 of the LAN8670
status: accepted
date: 2026-12-07
revision: B
page: subsystems/network
requirements: [REQ-NET-001]
parts: [LAN8670D0-E/LMXVAO]
gates: [GATE-NET-01]
rejected:
  - option: Accept revisions B1 and C2 as alternates
    reason: "They have no link-status output and no WAKE_IO pin, and the data sheet describes their sleep mode in separate sections from revision D0's. Hardware and firmware would have to cover two behaviours. Distributors list C2 parts (LAN8670C2-E/LMX), which is why the rule is written down."
---

## Context

The architecture has named the D0 part numbers since Rev A (`LAN8670D0-E/LMXVAO`, with the stocked `LAN8670D0T-E/LMX` as the prototype stand-in), but no decision said that other revisions are excluded. The data sheet (DS60001573K) covers revisions B1, C2 and D0 of the same 32-VQFN, with the same pinout, and marks several functions as revision D0 only. On 2026-12-07 the user decided that Node60 uses revision D0 parts only and asked for that to be recorded.

## Decision

**U501 is a revision D0 LAN8670. No earlier revision is fitted, on prototypes or in production.**

## Why

Revision D0 adds functions the board now relies on or may rely on:

| Function | Where | Data sheet |
|---|---|---|
| Link-status output (LINK) | pin 9 (GPIO0) or pin 11, chosen in the LSCTL register | 4.21, "Link Status Overview - Rev D0" |
| Combined wake input/output (WAKE_IO) | pin 32, as an alternative to WAKE_IN | Table 3-7 |
| Sleep mode as described for revision D0 | INH, wake sources, wake forwarding | "Sleep Mode - Rev D0"; revisions C2 and earlier have their own section 4.13 |

[DEC-031](../dec-031/) wires the link status to the MCU, so a part without it would leave that line dead.

## Consequences

- Purchasing: only part numbers that begin `LAN8670D0`. A C2 or B1 part is not a substitute, although it fits the footprint.
- Firmware may use the revision D0 functions without a fallback. The PHY reports its revision in its identifier registers, so firmware can check it at start-up; whether it does is not decided here.
- A later revision than D0 is not covered by this decision and needs a look at its data sheet first.
- The procurement risk in the release blockers is unchanged: the automotive part had no distributor stock at the last observation.
