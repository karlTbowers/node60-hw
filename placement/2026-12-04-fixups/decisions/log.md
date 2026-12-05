# Fix-up decisions (2026-12-04 on)

Fix-ups after the hand route (board on `main` at `ae17103`, PR #81), done one change at a time on branch `layout/fixups`. Each change is approved by the user in KiCad before it is committed. No rule or decision from before the hand route is assumed to stand.

| Id | Date | Question | Page | Answer | What changed |
|---|---|---|---|---|---|
| F01 | 2026-12-04 | Which of the eight rule areas missing since the hand route come back, and where? | https://claude.ai/artifact/QRyHJMcJ8avD1rEja5wdnB | "A" | ESCAPE_U501, UNDER_Y401, T1S_PINS_U501 redrawn at today's positions, POWER_ONLY_In3Cu_1 back; comment on the unused T1S coupling rule in node60.kicad_dru. DRC errors 110 -> 96. Diff: changes/F01.md |
| F02 | 2026-12-04 | Refill with step 1's T1S_PINS_U501 as drawn, or shrink it to the pins first? | https://claude.ai/artifact/7pvyNBB2s2U7523BBw9cgc | v1: "Go with B but we also connect up U501's Pin 29 to the C506". B plus the pin 29 join fails the T1S rule (3 errors), so v2 of the page offers A, B, C. v2: "C" | Pin 29 joined to C506 (two 0.15 mm B.Cu segments); new area T1S_PINS_U501_POUR (pins only) and the pour rule uses it; zones refilled. DRC errors 96 -> 96, unconnected 7 -> 6. Diff: changes/F02.md |
