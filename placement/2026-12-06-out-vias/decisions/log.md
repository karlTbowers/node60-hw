# Decisions, output vias run (2026-12-06)

Review of the vias in the OUT1–OUT6 shapes (F.Cu, In2, B.Cu), which P01 left out. Board before: `7e4ebdd` on `layout/fixups`.

| Id | Date | Question | Page | Answer | What changed |
|---|---|---|---|---|---|
| Q01 | 2026-12-06 | How should the OUT1–OUT6 shapes be stitched together: a 1.5 mm, 2.0 mm or 1.0 mm grid of vias, or as they are? | https://claude.ai/artifact/UPZBMkj5ddy7gjtWWRuVub | "A: 1.5 mm grid" | 162 hand-placed OUT vias replaced by a 1.5 mm grid of 0.45/0.25 vias phased on each connector pin 1: 180 -> 620 OUT vias. Switch to connector 0.62–0.72 -> 0.57–0.62 mΩ, busiest via 1.4–1.7 -> 1.0–1.2 A at 10 A. DRC 0. Diff: changes/Q01.md |
| Q02 | 2026-12-06 | Should a denser patch of vias go beside each switch's OUT pins, and how far out? (Also corrects Q01: the B.Cu shape does reach the pins, solid.) | https://claude.ai/artifact/4AdkTvBGhmj3ZeZPPZDaaU | "C: as it is" | No board change: the 1.5 mm grid of Q01 stays. The trial patch (55 vias within 2.5 mm of the pins) took the busiest via 1.0–1.2 -> 0.74–0.89 A but cost 19 mW on VBAT_PROT through In3 antipads (net −9 mW). Q01 page and JSON corrected: the B.Cu shape reaches the pins, solid. |
