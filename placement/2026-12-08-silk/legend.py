#!/usr/bin/env python3
"""legend.py BOARD OUT -- the board's own silkscreen text (user, 2026-12-08), drawn as two groups, TOP_LEGEND and
BOTTOM_LEGEND, which a re-run deletes and draws again.
Top: in the north-west corner "DropOut", the board's name, version and designer, and white blocks to write the
firmware version and the serial number on and to tick for "QC Passed"; a label under each LED; a pin 1 arrow and
"1" at J401 and J402, "FTDI" at J402's cable row and "FORCE ON" at its shunt position; "BAT+" and "GND" at the
busbar ends, "OUT1" to "OUT6" and "T1S" at the connectors.
Bottom: "Node60 V1.0", and at the board-ID straps R422 to R429 an H (to 3V3_MAIN) or L (to GND) under each
position and the bit number under each pair.
Positions are fixed here; they were checked free of pads, courtyards and other silkscreen on the board of
2026-12-08. KiCad's Python."""
import sys, pcbnew
F = pcbnew.FromMM; V = lambda x, y: pcbnew.VECTOR2I(F(x), F(y))
LEFT, CENTER = pcbnew.GR_TEXT_H_ALIGN_LEFT, pcbnew.GR_TEXT_H_ALIGN_CENTER
VC, VB = pcbnew.GR_TEXT_V_ALIGN_CENTER, pcbnew.GR_TEXT_V_ALIGN_BOTTOM
X = 47.5                                   # left edge of the legend; FID901 is at (44, 34)
TOP_TEXTS = [  # text, x, y, height, stroke, horizontal, vertical, angle
    ("DropOut", X, 33.0, 2.0, 0.3, LEFT, VC, 0),
    ("Node60", X, 39.8, 4.0, 0.6, LEFT, VB, 0),
    ("V1.0", 71.9, 39.8, 2.5, 0.4, LEFT, VB, 0),           # 2 mm right of "Node60", which ends at x 69.9
    ("Designed by: Karl T. Bowers", X, 42.4, 1.5, 0.22, LEFT, VC, 0),
    ("FW Version:", X, 46.85, 1.5, 0.22, LEFT, VC, 0),
    ("Serial No.:", X, 52.25, 1.5, 0.22, LEFT, VC, 0),
    ("QC Passed", X, 57.65, 1.5, 0.22, LEFT, VC, 0),
    ("AWAKE", 261.4, 46.2, 1.2, 0.18, CENTER, VC, 0),      # D401 (with R438): 3V3_MAIN is up
    ("STATUS", 250.7, 46.2, 1.2, 0.18, CENTER, VC, 0),     # D402: LED_STATUS, firmware (D402 1.2 mm west of MH901, 2026-12-14)
    ("1", 223.9, 53.115, 1.2, 0.18, CENTER, VC, 0),        # J401 pin 1 (3V3_MAIN), the north-east pad
    ("1", 227.75, 48.2, 1.2, 0.18, CENTER, VC, 0),         # J402 pin 1 (GND, the FTDI cable's black wire), south-west
    ("FTDI", 237.7, 52.0, 1.2, 0.18, CENTER, VC, 0),       # J402's south row: the TTL-232R-3V3 cable
    ("FORCE ON", 242.78, 37.6, 1.2, 0.18, CENTER, VC, 0),  # J402 pins 10-12: the shunt JP401
    ("BAT+", 89.6, 99.6, 2.5, 0.4, CENTER, VC, 90),        # west end of the VBAT_IN bar (J910)
    ("BAT+", 220.4, 99.6, 2.5, 0.4, CENTER, VC, 90),       # east end (J901)
    ("GND", 64.4, 70.6, 2.5, 0.4, CENTER, VC, 90),         # west end of the GND bar (J911)
    ("GND", 245.7, 70.6, 2.5, 0.4, CENTER, VC, 90),        # east end (J902)
    ("T1S", 134.6, 58.5, 2.0, 0.3, CENTER, VC, 0),         # J912
    ("T1S", 173.6, 58.5, 2.0, 0.3, CENTER, VC, 0),         # J903
] + [("OUT%d" % (i + 1), x, 115.25, 2.5, 0.4, CENTER, VC, 0) for i, x in enumerate((59.05, 96.35, 133.65, 170.95, 208.25, 245.55))]   # J904 to J909
TOP_BLOCKS = [(64.5, 44.6, 88.5, 49.1),    # firmware version, 24 x 4.5 mm, to write on
              (64.5, 50.0, 88.5, 54.5),    # serial number, 24 x 4.5 mm
              (64.5, 55.4, 69.0, 59.9)]    # QC tick box, 4.5 x 4.5 mm
TOP_ARROWS = [[(222.2, 53.115), (223.1, 52.615), (223.1, 53.615)],     # J401: points west at pin 1
              [(229.3, 48.2), (228.4, 47.7), (228.4, 48.7)]]           # J402: points east at pin 1
STRAPS = {"L": (209.05, 211.15, 213.25, 215.35), "H": (210.1, 212.2, 214.3, 216.4)}   # R423/5/7/9 to GND, R422/4/6/8 to 3V3_MAIN
BOT_TEXTS = [("Node60 V1.0", 61.5, 34.3, 3.0, 0.45, CENTER, VC, 0),
             ("ID", 218.3, 64.05, 1.0, 0.15, CENTER, VC, 0)] \
    + [(k, x, 62.55, 1.0, 0.15, CENTER, VC, 0) for k, xs in STRAPS.items() for x in xs] \
    + [(str(i), 209.575 + 2.1 * i, 64.05, 1.0, 0.15, CENTER, VC, 0) for i in range(4)]
b = pcbnew.LoadBoard(sys.argv[1])
for g in list(b.Groups()):
    if g.GetName() in ("TOP_LEGEND", "BOTTOM_LEGEND"):
        for it in list(g.GetItems()): b.Remove(it)
        b.Remove(g)
def draw(name, layer, texts, blocks, arrows, mirror):
    grp = pcbnew.PCB_GROUP(b); grp.SetName(name); b.Add(grp)
    def add(it): b.Add(it); grp.AddItem(it)
    for s, x, y, h, w, hj, vj, ang in texts:
        t = pcbnew.PCB_TEXT(b); t.SetText(s); t.SetLayer(layer); t.SetTextSize(V(h, h)); t.SetTextThickness(F(w))
        t.SetHorizJustify(hj); t.SetVertJustify(vj); t.SetMirrored(mirror); t.SetTextAngle(pcbnew.EDA_ANGLE(ang, pcbnew.DEGREES_T))
        t.SetPosition(V(x, y)); add(t)
    for x0, y0, x1, y1 in blocks:
        r = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_RECT); r.SetLayer(layer); r.SetStart(V(x0, y0)); r.SetEnd(V(x1, y1)); r.SetWidth(0); r.SetFilled(True); add(r)
    for pts in arrows:
        p = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_POLY); p.SetLayer(layer); p.SetPolyPoints([V(*q) for q in pts]); p.SetWidth(0); p.SetFilled(True); add(p)
    print(name + ":", len(texts), "texts,", len(blocks), "blocks,", len(arrows), "arrows")
draw("TOP_LEGEND", pcbnew.F_SilkS, TOP_TEXTS, TOP_BLOCKS, TOP_ARROWS, False)
draw("BOTTOM_LEGEND", pcbnew.B_SilkS, BOT_TEXTS, [], [], True)
b.Save(sys.argv[2])
