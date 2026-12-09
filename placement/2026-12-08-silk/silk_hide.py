#!/usr/bin/env python3
"""silk_hide.py BOARD OUT -- hide the reference designators nobody needs on the board (user, 2026-12-08: "I don't
like a lot of silkscreen on my PCBs"; capacitors and diodes "especially"). Hidden: every capacitor (C), diode (D)
and fiducial (FID), and every resistor (R) except KEEP_R: the shunt, the 0 ohm and 2.2 k links someone removes or
swaps in bring-up, and the unfitted positions R421 and R528 (the board-ID straps carry a legend instead). Everything else keeps its designator. The footprints'
own graphics (outlines, pin 1 and polarity marks) are not touched. KiCad's Python."""
import re, sys, pcbnew
KEEP_R = set("R201 R301 R302 R303 R309 R312 R408 R523 R525 R527 R528 R421".split())   # R422 to R429, the board-ID straps, have the H/L and bit legend of legend.py instead
b = pcbnew.LoadBoard(sys.argv[1]); n = 0
for f in b.GetFootprints():
    ref = f.GetReference(); pre = re.match(r"[A-Z]+", ref).group(0)
    hide = pre in ("C", "D", "FID") or (pre == "R" and ref not in KEEP_R)
    if f.Reference().IsVisible() == hide: f.Reference().SetVisible(not hide); n += 1
b.Save(sys.argv[2]); print(n, "references changed;", sum(f.Reference().IsVisible() for f in b.GetFootprints()), "visible")
