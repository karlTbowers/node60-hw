# JLCPCB via options for via-in-pad on Node60 (2026-12-04)

Research only: no board file changed. The board facts are from `CLAUDE.md`. The live board is on branch `layout/hand-route` at `e17637f` ("Initial hand routing almost complete"), and `main`'s board is the one of 2026-11-13. Process: JLC062012-1080, 6 layers, 2.0 mm, 1 oz outer and 2 oz inner copper, through vias only (DEC-027).

## Sources (all read 2026-12-04 in the built-in browser, not signed in, nothing submitted)

| Id | Page | What it gave |
|---|---|---|
| J1 | JLCPCB PCB capabilities, https://jlcpcb.com/capabilities/pcb-capabilities | Drilling, Traces and Soldermask tables |
| J2 | Via Covering article, https://jlcpcb.com/help/article/pcb-via-covering ("Last updated on Nov 10, 2026") | Fill processes, ordering notes, quality standard |
| J3 | Online quote form, https://cart.jlcpcb.com/quote, set to Node60's board | Options, tooltips, prices |
| J4 | News "Free Via-in-Pad on 6-20 Layer PCBs with POFV", https://jlcpcb.com/news/free-via-in-pad-6-20-layer-pcbs-pofv (**dated Nov 01, 2022**) | POFV design rules |
| J5 | BGA Design Guidelines, https://jlcpcb.com/help/article/BGA-Design-Guidelines---PCB-Layout-Recommendations-for-BGA-packages ("Last updated on Sep 08, 2026") | Via-in-pad under BGAs |
| J6 | PCBA capabilities, https://jlcpcb.com/capabilities/pcb-assembly-capabilities | Assembly conditions |

`https://jlcpcb.com/help/article/via-in-pad` returns 404, as the earlier read found. J4 is a four-year-old news post. Where it disagrees with J1 to J3, those win, and the report designs to the tightest figure.

## 1. Via-in-pad processes on 6 layers

The quote form (J3), with 6 layers selected, offers five Via Covering choices. **Tented** and **Plugged** are greyed out. Three can be chosen:

| Process | 5-board price (J3) | Default | Notes |
|---|---|---|---|
| Epoxy Filled & Capped (POFV) | **$0.00** | **Yes**: "Boards with 6+ layers are upgraded to Epoxy Filled & Capped Via for free" (J3 tooltip); "This process is the default for 6-layer and above multilayer boards" (J1) | The board's current setting |
| Copper paste Filled & Capped | **$351.75**, plus Confirm Production File forced on ($1.05) once the order passes $300 | No | Fill conducts heat at 8 W/(m·K) (J2, J3). The price was the same with the 0.20 mm and the 0.30 mm via option |
| Epoxy Filled & Untented | $0.00 | No | Filled, but not plated over. Not suitable for pads |

Totals on the form for the board (230 × 110 mm, 5 boards, S1000-2M, ENIG, 1 oz outer, 2 oz inner, no stackup specified): $225.31 with epoxy fill and the 0.3 mm via option. With copper paste and the 0.2 mm via option, the total was $616.01.

**Hole and pad limits.** The pages disagree:

- J1: "Compatible with via diameters from 0.15 to 0.55 mm".
- J2: holes for every covering but untented "should be less than or equal to 0.5mm", and larger holes are "not recommended".
- J4: "Via hole size: 0.2 to 0.5 mm". Annular ring "0.05 mm minimum, 0.075 mm preferred". Example hole/pad pairs 0.20/0.30, 0.20/0.35, 0.25/0.40, 0.30/0.40 and 0.30/0.45 ("Free"). Filled vias "should be placed more than 0.45 mm from regular PTHs or NPTHs".
- J3 tooltip: "Vias should be at most 0.5 mm in diameter to avoid incomplete filling. Vias violating this size will be left unfilled."

Design to 0.20 to 0.50 mm holes with a ring of 0.075 mm or more. On the hand-route board no via's hole edge is within 0.45 mm of a PTH or NPTH hole edge (44 such holes checked).

**Which vias get filled.** This is the important one. The quote-form tooltip says: "If you choose Epoxy/Copper paste Filled & Capped, only untented vias ≤ 0.3mm will be filled with epoxy resin. For tented vias, only those ≤ 0.5mm will be filled. Please remark when…". It then lists what a remark should cover: "Untented vias between 0.3mm-0.5mm need to be filled", specific sizes or areas, or "Your Gerber includes a via plugging/filling layer". J2 says: "please leave a note or upload an image along with your design files to explain which vias should be filled. Alternatively, you can specify to fill all vias of a particular diameter."

A via in an SMD pad sits in the pad's mask opening, so it is untented on that side. The tooltip doesn't say whether "0.3mm" is the drill or the pad. J2's "via holes… ≤ 0.5mm" suggests the drill, but JLCPCB calls the pad the "via diameter" elsewhere, so this is an inference and goes to JLCPCB as question (d). If it means the drill, **a via in a pad with a hole over 0.30 mm is not filled unless the order says so.** On the board that covers:

- `main`'s nine 0.60/0.33 mm vias in U501's exposed pad.
- Any 0.80/0.40 mm preset placed in a pad. None are used today.

**Flatness.** J2's quality standard for epoxy- and copper-filled vias, verbatim: "Hole surface copper thickness ≥ 5um, leveled solder pads have a 127um depression and protrusion within 50um." It is ambiguous: 127 µm and 50 µm may be the depression and protrusion limits, or something else. It goes to JLCPCB as question (c). J4 gives cap plating "of up to 25μm". The form's "Dimple ≤ 10μm" line belongs to the HDI blind-via process, not to this one.

**PCBA.** J6 states no condition on vias in pads. Its table gives a minimum BGA spacing of 0.5 mm (Economic) and 0.3 mm (Standard), with X-ray for BGAs. J5 says via-in-pad under BGA pads must be epoxy or copper filled and capped, never ink plugged.

**Other.**

- J3 offers via options of 0.30, 0.25, 0.20 and 0.15 mm holes at 2.0 mm thickness. The 0.10 mm option is greyed out, since it needs a board of 1.0 mm or less.
- JLCPCB's HDI product (laser blind vias of 0.075 to 0.15 mm, copper filled; J1) is a different board, not an option on this one. A 0.8 mm-pitch BGA doesn't need it.

## 2. The 2 oz inner-layer annular ring

What the pages say:

- J1's Drilling table gives vias their own rule: "Min. Via hole size/diameter 0.15/0.25mm". For multilayer boards, "Via diameter should be 0.1mm(0.15mm preferred) larger than Via hole size". **There is no copper-weight qualifier.**
- J4 gives the POFV ring as 0.05 mm minimum and 0.075 mm preferred, also with no copper weight.
- The 0.254 mm figure is in J1's Traces table under **"PTH annular ring"**: "Multilayer: 1 oz: Recommended 0.20 mm or above; absolute minimum 0.15 mm; 2 oz: 0.254 mm or above".
- JLCPCB keeps vias and component holes apart elsewhere too. J1 gives "Inner layer via hole to copper clearance 0.2mm" against "Inner layer PTH pad hole to copper clearance 0.3mm". J2 says "Vias are treated differently from pads (through-holes where components are installed)… Vias don't have a specified tolerance whereas pad through-holes are +0.13/–0.08 mm."
- J5 recommends 0.15/0.25 mm and 0.15/0.35 mm vias in BGA pads on multilayer boards, with "0.09mm traces between two through-holes on the inner layers without BGA (as these independent vias do not require solder pads in the inner layers)".

**Reading.** The 0.254 mm rule is for component through-holes. Vias follow hole + 0.10 mm, with hole + 0.15 mm preferred. This is an inference from how the pages are laid out: no page says outright how a via on a 2 oz inner layer is treated. So the item stays open, with a sharper question. By J1 and J4 every preset passes:

| Preset | Ring | Against J1/J4 |
|---|---|---|
| 0.35 / 0.20 mm | 0.075 mm | Pad = hole + 0.15 ("preferred"); ring = J4's "preferred" |
| 0.40 / 0.20 mm | 0.10 mm | Above "preferred" |
| 0.45 / 0.25 mm | 0.10 mm | Hole + 0.20 |
| 0.60 / 0.30 mm | 0.15 mm | Hole + 0.30 |
| 0.80 / 0.40 mm | 0.20 mm | Hole + 0.40 |

**Copper weight and paid options.** The form offers inner copper of 0.5, 1 and 2 oz, and the board keeps 2 oz (DEC-027: the VBAT planes). If 0.254 mm did apply to vias, 1 oz inner would bring it to the 1 oz PTH figures: 0.15 mm minimum, 0.20 mm recommended. That still wouldn't pass any 0.20 mm-hole via that fits between U401's balls, and it would undo the reason for DEC-027. The form has no option that changes the via ring. On 2026-12-04 its High-spec Options section held outer and inner copper, Specify Stackup, Via Covering, the min-via tiers (§3), outline tolerance and Confirm Production File. The Advanced Options fields recorded on 2026-11-01 (`docs/src/content/docs/pcb-fabrication.mdx`, Quote form selections) are Kelvin test, paper, appearance class, silkscreen, box, inspection report and remark. None of them is a via or ring choice. If JLCPCB answers that 2 oz inner vias need more, the fallback is §3's "unused inner pads removed" column, not a different copper weight.

## 3. Recommended via set

**U401 geometry.** The balls are 0.34 mm pads on a 0.8 mm pitch. Dogbone vias sit at the cell centres (D23), 0.8 mm apart in rows and columns and 0.566 mm from the nearest ball centres. On In3, two neighbouring vias that don't join the plane each cut an antipad, and the copper web between them must be at least 0.15 mm. That is JLCPCB's 2 oz track width, and below it the plane falls apart (D23, `placement/2026-11-02-bars/power/bga_decaps.py`).

- **Unused inner pads kept** (today: every via has a pad on every layer): antipad = pad + 2 × 0.15 mm (the board's inner clearance), so web = 0.8 − pad − 0.30.
- **Unused inner pads removed** (KiCad via property "annular rings: connected layers only"): antipad = hole + 2 × 0.20 mm (J1's inner via-hole-to-copper clearance, also the board's `min_hole_clearance`), so web = 0.8 − hole − 0.40. The via keeps its pad on F.Cu, B.Cu and every layer where it joins a plane or track.

| Via | Ring | In3 web, pads kept | In3 web, unused pads removed | Pad to ball edge | Via option needed (5 boards) |
|---|---|---|---|---|---|
| 0.30 / 0.20 | 0.05 (J4 min) | 0.20 ✓ | 0.20 ✓ | 0.246 | 0.2 mm, +$37.90 |
| **0.35 / 0.20** (today) | 0.075 | **0.15 ✓** | 0.20 ✓ | 0.221 | 0.2 mm, +$37.90 |
| 0.40 / 0.20 | 0.10 | 0.10 ✗ | 0.20 ✓ | 0.196 | 0.2 mm, +$37.90 |
| 0.40 / 0.25 | 0.075 | 0.10 ✗ | 0.15 ✓ | 0.196 | 0.25 mm, +$36.85 |
| 0.45 / 0.20 | 0.125 | 0.05 ✗ | 0.20 ✓ | 0.171 | none (pad ≥ 0.45, J3) |
| 0.45 / 0.25 | 0.10 | 0.05 ✗ | 0.15 ✓ | 0.171 | none |

**Prices on the 5-board quote**, from J3's line items on 2026-12-04 (`docs/src/content/docs/pcb-fabrication.mdx`, 6 layers 2.0 mm: $263.21 with the 0.2 mm option):

| Min via option | Via charge | Forced 4-wire Kelvin test | Added |
|---|---|---|---|
| 0.3 mm/(0.4/0.45) | — | — | base, $225.31 |
| 0.25 mm/(0.35/0.4) | $18.63 | $18.22 | +$36.85 ($262.16) |
| 0.2 mm/(0.3/0.35) | $19.68 | $18.22 | +$37.90 ($263.21, same as 2026-11-01) |
| 0.15 mm/(0.25/0.3) | $39.36 | $18.22 | +$57.58 (line items; total not read) |
| Copper paste fill, any size | $351.75 + $1.05 | | +$352.80 |

J3's tooltip: "additional charge is needed for 0.2mm hole/0.4mm diameter, while 0.3mm hole/0.40mm diameter is free. For multi-layer boards, if the via diameter≥0.45mm, the 0.2mm hole is also without an extra charge." (After going back to 0.3 mm the form kept the Kelvin test ticked. That is sticky form state, not a requirement.)

**Recommendation: keep the five presets.** Change how two of them are used and how the order is written, and leave the U401 vias as they are.

1. **BGA via 0.35 / 0.20 mm. Keep.** Its ring is J4's preferred 0.075 mm, its pad is J1's preferred hole + 0.15, and with 0.30 / 0.20 (whose 0.05 mm ring is only JLCPCB's minimum) it is one of only two sizes in the table that keep at least 0.15 mm In3 webs with the inner pads kept. Nothing on the board changes. If JLCPCB refuses a 0.075 mm ring on the 2 oz inner layers, **set U401's vias to keep pads on connected layers only**: by arithmetic (not yet tried in KiCad) the webs rise to 0.20 mm, and the pad that remains on an inner layer is where the via joins a plane (merged into it) or an In2/In3 track (a real ring). If those need more, grow those vias to 0.40 / 0.20 (0.10 ring, 0.20 web). That is a via-property change plus a zone refill, not a re-route. Check it on a copy with DRC before relying on it.
2. **Default via 0.45 / 0.25 mm. Keep.** Free, 0.10 mm ring, and 8:1 aspect ratio at 2.0 mm. 0.45 / 0.20 is free too and gives a 0.125 mm ring, but at 10:1 it plates less evenly and has more resistance. That isn't worth changing 2,400 routed vias.
3. **Vias in power and thermal pads.** Nothing changes on the board. The FET-tab and switch-pad vias are 0.45 / 0.25 mm on both boards, and every in-pad via on the hand-route board has a hole of 0.30 mm or less. When a larger via must go in a pad, pick 0.60 / 0.30 rather than 0.80 / 0.40: its hole is at the default fill limit (if the limit means the drill). Keep 0.80 / 0.40 for tented vias outside pads; tented vias up to 0.5 mm are filled. U501's exposed-pad vias stay 0.60 / 0.33 mm as Microchip's C04-2500 asks (handbook chapter 05: "follow each datasheet's thermal-via recommendation"), and the order remark names 0.33 mm so they are filled. Neither 0.60 / 0.30 nor 0.80 / 0.40 fits between U401's balls: their pads come 0.096 mm and −0.004 mm from the ball pads, against 0.10 mm in ESCAPE_U401, and leave no In3 web.
4. **Copper paste: not worth it.** Take a 0.25 mm via with 18 µm plating (J1). The barrel conducts about 0.0131 mm² × 390 W/(m·K); the 8 W/(m·K) paste core adds about 6 % (7 % for a 0.30 mm hole), and epoxy (not stated, about 0.3–0.5) adds well under 1 %. That makes $352.80 for about 6 % more heat per via. Adding more 0.45/0.25 vias to the FET tabs does more. Copper paste doesn't lower the electrical resistance noticeably either.
5. **Order remark**, whatever JLCPCB answers, so every via, in a pad or not, is filled and capped:

   > Via covering: epoxy filled and capped on ALL vias, both sides, including untented vias inside SMD pads. Via drills used: 0.20, 0.25, 0.30, 0.33 and 0.40 mm; fill every one of them. Please send the production file for approval.

   Add KiCad's IPC-4761 filling and capping drill files if JLCPCB asks for them in (d). Also tick **Confirm Production File** to check JLCPCB's filled-via map before production. J2 recommends it, and the orders over $300 already force it.

**Effect on the quote:** none. The board stays on the 0.2 mm option (+$37.90) that it was quoted with. The U401 vias are the only ones that need it (on the hand-route board: 51 × 0.35/0.20, 50 of them under U401, plus 6 × 0.40/0.20). The 0.15 mm tier gains nothing. It costs $19.68 more and runs at 13:1.

**Hand-route board survey** (`e17637f`; KiCad Python, read only: `survey.py` and `pth.py` in this folder, run on a copy from `git show layout/hand-route:node60.kicad_pcb`):

| Via | Count | In U401's footprint bounding box | In a same-net SMD pad |
|---|---|---|---|
| 0.35 / 0.20 | 51 | 50 | 29 (decaps) |
| 0.40 / 0.20 | 6 | 1 | 5 |
| 0.45 / 0.25 | 2,411 | 32 | 799 (FET tabs 397, switch pads 147, caps 132, resistors 81…) |
| 0.50 / 0.30 | 10 | 2 | 0 |
| 0.60 / 0.30 | 1 | 0 | 1 |

No in-pad via has a hole over 0.30 mm, so every via in a pad on the hand-route board is filled by default. **U501's exposed pad has no vias on the hand-route board** (`main` had nine). The pad is the PHY's only ground, so this is flagged below.

## 4. Question for JLCPCB (for the user to send, with the Gerbers if possible)

> Hello, we are preparing a 6-layer, 2.0 mm order on your stackup JLC062012-1080 (1 oz outer, 2 oz inner copper, Shengyi S1000-2M, ENIG), with Via Covering "Epoxy Filled & Capped" and the "0.2mm/(0.3/0.35mm)" via option. Many vias sit in SMD pads, including between the balls of a 0.8 mm-pitch BGA and inside the pads of 0402/0603 capacitors and power MOSFETs. Could your engineering team please confirm:
>
> (a) Does the "PTH annular ring 2 oz: 0.254 mm or above" rule on your capabilities page apply to vias on 2 oz inner layers, or only to component through-holes? Our smallest via is a 0.35 mm pad on a 0.20 mm drill (0.075 mm ring), used on all layers. Others are 0.40/0.20, 0.45/0.25, 0.60/0.30 and 0.80/0.40 mm. If 0.075 mm is not accepted on the 2 oz inner layers, what is the smallest inner-layer via pad you accept for a 0.20 mm and a 0.25 mm drill?
> (b) Do you accept vias with their unused (non-functional) inner-layer pads removed? Do you remove non-functional pads yourselves at CAM, or keep them as drawn?
> (c) Your via-covering article gives the quality standard for filled and capped vias as "leveled solder pads have a 127um depression and protrusion within 50um". What are the maximum dimple (depression) and maximum protrusion of a capped via in a pad, and the minimum cap copper thickness?
> (d) Your quote form says that with Epoxy Filled & Capped "only untented vias ≤ 0.3mm will be filled". Is that 0.3 mm the drill diameter or the via pad diameter? We want every via filled and capped, including untented vias in SMD pads with drills of 0.20, 0.25, 0.30 and 0.33 mm, and tented vias up to 0.40 mm. Is the remark "Fill and cap all vias (drill 0.20, 0.25, 0.30, 0.33 and 0.40 mm), including vias in SMD pads" enough? Or should we supply KiCad's IPC-4761 filling/capping drill files or a separate via-fill layer?
> (e) Are 0.20 mm drills through 2.0 mm (10:1) filled and capped reliably, or would you prefer 0.25 mm drills wherever there is room?
>
> Thank you.

## Follow-ups (not done here)

- **U501's exposed pad has no vias on `layout/hand-route`.** Microchip asks for a 3 × 3 array (F01 on `main`). Restore it before sign-off, with 0.30 mm holes or an order remark.
- If JLCPCB refuses (a): trial "connected layers only" on U401's vias on a copy of the board, with DRC and `plane_pieces.py` on In3. The 0.20 mm webs are arithmetic until then.
- The docs pages (`pcb-settings.mdx`, `pcb-fabrication.mdx`) describe `main`'s board of 2026-11-13. Their via counts change once the hand-route lands.
