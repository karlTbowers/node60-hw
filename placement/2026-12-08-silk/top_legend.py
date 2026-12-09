#!/usr/bin/env python3
"""top_legend.py BOARD OUT -- the top side's own silkscreen (user, 2026-12-08), drawn as one group, TOP_LEGEND,
which a re-run deletes and draws again: the board's name, version and designer, a white block to write the
firmware version on and a white box to tick for "QC Passed" in the north-west corner; a label under each LED;
a pin 1 arrow and "1" at J401 and J402. Positions are fixed here; they were checked free of pads, courtyards and
other silkscreen on the board of 2026-12-08. KiCad's Python."""
import sys, pcbnew
F = pcbnew.FromMM; V = lambda x, y: pcbnew.VECTOR2I(F(x), F(y)); L = pcbnew.F_SilkS
LEFT, CENTER = pcbnew.GR_TEXT_H_ALIGN_LEFT, pcbnew.GR_TEXT_H_ALIGN_CENTER
VC, VB = pcbnew.GR_TEXT_V_ALIGN_CENTER, pcbnew.GR_TEXT_V_ALIGN_BOTTOM
X = 47.5                                   # left edge of the legend; FID901 is at (44, 34)
TEXTS = [  # text, x, y, height, stroke, horizontal, vertical
    ("Node60", X, 37.5, 4.0, 0.6, LEFT, VB),
    ("V1.0", None, 37.5, 2.5, 0.4, LEFT, VB),              # x: 2 mm right of "Node60"
    ("Designed by: Karl T. Bowers", X, 40.6, 1.5, 0.22, LEFT, VC),
    ("FW Version:", X, 46.0, 1.5, 0.22, LEFT, VC),
    ("QC Passed", X, 52.5, 1.5, 0.22, LEFT, VC),
    ("AWAKE", 261.4, 46.2, 1.2, 0.18, CENTER, VC),         # D401 (with R438): 3V3_MAIN is up
    ("STATUS", 251.9, 46.2, 1.2, 0.18, CENTER, VC),        # D402: LED_STATUS, firmware
    ("1", 223.9, 53.115, 1.2, 0.18, CENTER, VC),           # J401 pin 1 (3V3_MAIN), the north-east pad
    ("1", 227.75, 48.2, 1.2, 0.18, CENTER, VC),            # J402 pin 1 (GND, the FTDI cable's black wire), south-west
]
BLOCKS = [(64.5, 43.5, 88.5, 48.5),        # firmware version, 24 x 5 mm, to write on
          (64.5, 50.0, 69.5, 55.0)]        # QC tick box, 5 x 5 mm
ARROWS = [[(222.2, 53.115), (223.1, 52.615), (223.1, 53.615)],     # J401: points west at pin 1
          [(229.3, 48.2), (228.4, 47.7), (228.4, 48.7)]]           # J402: points east at pin 1
b = pcbnew.LoadBoard(sys.argv[1])
for g in list(b.Groups()):
    if g.GetName() == "TOP_LEGEND":
        for it in list(g.GetItems()): b.Remove(it)
        b.Remove(g)
grp = pcbnew.PCB_GROUP(b); grp.SetName("TOP_LEGEND"); b.Add(grp)
def add(it): b.Add(it); grp.AddItem(it)
right = X
for s, x, y, h, w, hj, vj in TEXTS:
    t = pcbnew.PCB_TEXT(b); t.SetText(s); t.SetLayer(L); t.SetTextSize(V(h, h)); t.SetTextThickness(F(w))
    t.SetHorizJustify(hj); t.SetVertJustify(vj); t.SetPosition(V(right + 2.0 if x is None else x, y)); add(t)
    if s == "Node60": right = pcbnew.ToMM(t.GetEffectiveTextShape().BBox().GetRight())
    q = t.GetEffectiveTextShape().BBox(); print("%-28s x %.2f to %.2f, y %.2f to %.2f" % (s, *[pcbnew.ToMM(v) for v in (q.GetLeft(), q.GetRight(), q.GetTop(), q.GetBottom())]))
for x0, y0, x1, y1 in BLOCKS:
    r = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_RECT); r.SetLayer(L); r.SetStart(V(x0, y0)); r.SetEnd(V(x1, y1)); r.SetWidth(0); r.SetFilled(True); add(r)
for pts in ARROWS:
    p = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_POLY); p.SetLayer(L); p.SetPolyPoints([V(*q) for q in pts]); p.SetWidth(0); p.SetFilled(True); add(p)
b.Save(sys.argv[2]); print(len(TEXTS), "texts,", len(BLOCKS), "blocks,", len(ARROWS), "arrows in TOP_LEGEND")
