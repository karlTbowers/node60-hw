# Decisions, power vias run (2026-12-05)

| Id | Date | Question | Page | Answer | What changed |
|---|---|---|---|---|---|
| P01 | 2026-12-05 | Which via additions on power pads: FET source pins, cap/TVS grounds, both, none? | https://claude.ai/artifact/9Ai6M7r5LTzGrHuAvDp1En | "A" | 172 vias: 96 in the four FETs' source pins, 70 GND at the bulk caps and D201, 6 VBAT_FILT. VBAT_IN 0.512 -> 0.330 mΩ, VBAT_PROT loss 0.818 -> 0.645 W. Not done: FET tab re-grid (1.5 % for 2.5 × the vias), output-switch tabs (full), via size (no gain). DRC 0. Diff: changes/P01.md |
