# Fix-up decisions (2026-12-04 on)

Fix-ups after the hand route (board on `main` at `ae17103`, PR #81), done one change at a time on branch `layout/fixups`. Each change is approved by the user in KiCad before it is committed. No rule or decision from before the hand route is assumed to stand.

| Id | Date | Question | Page | Answer | What changed |
|---|---|---|---|---|---|
| F01 | 2026-12-04 | Which of the eight rule areas missing since the hand route come back, and where? | https://claude.ai/artifact/QRyHJMcJ8avD1rEja5wdnB | "A" | ESCAPE_U501, UNDER_Y401, T1S_PINS_U501 redrawn at today's positions, POWER_ONLY_In3Cu_1 back; comment on the unused T1S coupling rule in node60.kicad_dru. DRC errors 110 -> 96. Diff: changes/F01.md |
