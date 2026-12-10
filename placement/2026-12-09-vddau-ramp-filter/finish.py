#!/usr/bin/env python3
"""finish.py BOARD REF [REF ...] -- hide the named footprints' reference text (the board's silkscreen shows no
resistor designators: user, 2026-12-08). KiCad's Python."""
import sys
import pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
for ref in sys.argv[2:]:
    b.FindFootprintByReference(ref).Reference().SetVisible(False)
b.Save(sys.argv[1])
print('reference hidden:', ' '.join(sys.argv[2:]))
