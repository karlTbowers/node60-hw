---
id: DEC-027
title: 6-layer, 2.0 mm board on JLCPCB's JLC062012-1080 stackup
status: accepted
date: 2026-12-04
revision: C
page: pcb-fabrication
requirements: [REQ-QUAL-001]
rejected:
  - option: "Rev. C: Shengyi S1000-2M on JLC062012-3313"
    reason: "Since 2026-12-04 the quote form offers S1000-2M only on JLC062012-3313: $369.79 for five boards with the 0.2 mm via option, of which $105.53 is a stackup fee, and 3313's 0.50 mm cores and 3313 outer prepreg are not the stackup in node60.kicad_pcb."
  - option: "Rev. C: Shengyi S1000-2M with the stackup left to JLCPCB"
    reason: "$263.21 for five boards, the same as the 2026-11-01 quote, and S1000-2M has the best published figures (Tg 180 °C DSC, 2.4 % Z expansion, T288 30 min; S45), but with no stackup specified JLCPCB chooses the dielectric build, so the board file's stackup is not guaranteed."
  - option: "Rev. C: mid-Tg laminates on JLC062012-1080 (KB-6165, Nan Ya NP-155F, JLCPCB's generic FR4 TG155)"
    reason: "$223.44 to $227.79 for five boards, at most $4.76 under NP-175F, for a Tg of 150 to 155 °C against REQ-QUAL-001's 125 °C ambient, with the board running hotter at the output FETs. The generic TG155 names no maker, so there is no data sheet to qualify against."
  - option: "Rev. C: JLCPCB's generic FR4 TG135"
    reason: "Tg 135 °C, and the form allows it only with the 0.3 mm via option, which rules out the 0.20 mm holes the BGA escape uses."
  - option: 6 layers, 1.6 mm (JLC061612-1080)
    reason: "$70 cheaper for five boards ($193.01 against $263.21, 2026-11-01), but the enclosure (DEC-023 to DEC-025, version 15) is built around a 2.0 mm board: the REDCUBE spigot stands 0.6 mm proud for the busbars and the AT13/ATM13 pin tails come through 0.7–1.5 mm. Version 12 records what 1.6 mm would change."
  - option: 8 layers, 2.0 mm (JLC082012-1080)
    reason: "$386.66 for five boards, 47 % more than 6 layers; with 2 oz inner copper JLCPCB forces its own \"special stackup\" and an $84.80 stackup fee, and the placement run's escape budget (4 signal layers) fits 6 layers."
  - option: 8 layers, 1.6 mm (JLC081612-1080)
    reason: "$349.46 for five boards, a forced special stackup with the same $84.80 fee, and the 1.6 mm drawbacks above."
  - option: PCBWay
    reason: "About 2.5 times JLCPCB's price for a 6-layer board (2026-11-01, 250 × 160 mm), and its board-wide minimum track for 2 oz copper (6/6 mil inner, 8/8 mil outer) conflicts with the 0.8 mm BGA escape."
---

## Context

DEC-023 made the board 2.0 mm thick, partly because JLCPCB builds 6 and 8 layers only up to 2.0 mm, and left the layer count, stackup and fab house open. On 2026-11-01 the user priced the 230 × 110 mm board (DEC-024) at JLCPCB in 6 and 8 layers at 1.6 and 2.0 mm, all with 1 oz outer and 2 oz inner copper, S1000-2M, ENIG and 0.20 mm filled vias (S34). The quotes, every form selection, JLCPCB's stackups and the via stack are on the [PCB stackup & fab quotes](../../pcb-fabrication/) page.

## Decision

- **6 layers, 2.0 mm, made by JLCPCB** (user, 2026-11-03).
- **Stackup JLC062012-1080**, as quoted: 1 oz outer, 2 oz inner copper; F.Cu / 1080 × 2 / In1.Cu / 0.55 mm core / In2.Cu / 2116 × 3 / In3.Cu / 0.55 mm core / In4.Cu / 1080 × 2 / B.Cu, 2.000 mm in all. `node60.kicad_pcb` already carries it, so the board file doesn't change.
- **Layer roles** are not part of this decision; placement decision D12-1 (user, 2026-11-03) set them: In1.Cu GND, In2.Cu and In3.Cu VBAT_PROT in parallel, In4.Cu GND, signals on F.Cu and B.Cu.
- **Laminate (rev. C, user, 2026-12-04): Nan Ya NP-175F** ("NP175F-TG170" on JLCPCB's form), Tg 170 class, on JLC062012-1080. Until rev. C the quotes used Shengyi S1000-2M, which JLCPCB no longer offers on this stackup (see Rev. C below).
- **Vias (rev. C):** epoxy filled and capped (JLCPCB's free default on 6 layers), so any via may sit in a pad; the 0.2 mm/(0.3/0.35 mm) via option while the board has 0.20 mm holes.
- **Reference price:** $228.20 for five boards before shipping (rev. C, 2026-12-04, NP-175F, 0.2 mm via option, without Gerbers); $263.21 on 2026-11-01 with S1000-2M. Re-quote with the real files before ordering.

## Consequences

- **Design rules follow JLCPCB's capabilities** (S35): 0.09 mm track and space on 1 oz layers (0.076 mm in BGA fan-outs), 0.15 / 0.15 mm on the 2 oz inner layers, so signals routed on In1–In4 need 0.15 mm; via hole to inner copper at least 0.20 mm; PTH annular ring 0.254 mm on the 2 oz layers.
- **Vias** are through only (no blind, buried or micro vias on this product), epoxy filled and capped free of charge, with a 10 : 1 aspect ratio at 0.20 mm.
- **Still open:**
  - **Outer copper weight.** Handbook chapter 05 asks for 2 oz on high-current paths. JLCPCB's 2 oz outer layers need 0.15 mm track and space, against the 0.10 mm the BGA escape uses, and a different outer copper weight is a different JLCPCB stackup, so it would amend this decision. Not decided here.
  - **Via option.** The 0.20 mm hole costs $37.90 (with the forced 4-wire test); the 0.3 mm option is enough if every via pad stays 0.45 mm or larger. The routing decides.
  - **Via ring on the 2 oz inner layers.** JLCPCB's written via rules (pad ≥ hole + 0.10 mm, 0.075 mm POFV ring preferred) name no copper weight, and its 0.254 mm figure is for component through-holes; JLCPCB still has to confirm it for vias on 2 oz inner layers (see [KiCad PCB settings](../../pcb-settings/#open-with-jlcpcb)).
  - JLCPCB also offers **JLC062012-3313 and JLC062012-2116** at this thickness (viewed 2026-12-04, rev. C). Changing to one is a stackup change to this decision.

## Rev. C: NP-175F laminate (2026-12-04)

On 2026-12-04 the quote form (S34) for the same board (6 layers, 2.0 mm, 230 × 110 mm, five boards, ENIG, 1 oz outer and 2 oz inner copper, epoxy filled and capped vias) no longer allowed Shengyi S1000-2M on JLC062012-1080: with S1000-2M selected only JLC062012-3313 can be chosen, and with 1080 selected S1000-2M is greyed out. Checked twice on a freshly loaded form. The user chose to keep the stackup and change the laminate to Nan Ya NP-175F.

| Laminate | Tg | Z expansion 50–260 °C | Stackup offered | Five boards, 0.2 mm via option |
|---|---|---|---|---|
| **Nan Ya NP-175F (chosen)** | 170–175 °C | ≤ 3.0 % | 1080, 3313, 2116 | **$228.20** on 1080 ($190.30 with the 0.3 mm option) |
| Shengyi S1000-2M | 180 °C (DSC) | 2.4 % | 3313 only | $369.79 on 3313 (incl. $105.53 stackup fee); $263.21 with no stackup specified |
| Nan Ya NP-155F | 150–155 °C | not found | 1080 | $227.79 |
| Kingboard KB-6165 | 153 °C | 3 % | 1080 | $227.38 |
| JLCPCB FR4 TG155 (no maker named) | 155 °C | not published | 1080 | $223.44 |
| JLCPCB FR4 TG135 (no maker named) | 135 °C | not published | 1080 | 0.3 mm via option only: $181.60 |

Any laminate on JLC062012-3313 pays the $105.53 stackup fee; JLC062012-1080 has none. Copper-paste fill adds $351.75 for any laminate. Laminate figures: S1000-2M from Shengyi's own data sheet (S45); NP-175F from third-party copies of Nan Ya's NP-175FR and NP-175FM sheets (S46; Nan Ya's site didn't load); KB-6165 from Kingboard's product list (S47); NP-155F from a supplier page. They are typical values for reference.

**Consequences of rev. C.** The board file doesn't change: its stackup names glass styles (1080, 2116), not the laminate brand, and the dielectric thicknesses are JLCPCB's figures for 1080 on either laminate. The order's material field is "NP175F-TG170". No impedance is controlled, so the small difference in Dk between laminates changes nothing that is checked.
- **Würth's approval** of the REDCUBE spigot standing 0.6 mm proud of the 2.0 mm board still blocks board release (DEC-023).
