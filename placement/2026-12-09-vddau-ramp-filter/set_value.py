#!/usr/bin/env python3
"""set_value.py BOARD REF VALUE -- a footprint's Value text (scripts/sync_footprint_fields.py leaves Value to
"Update PCB from Schematic"; after a value change on the schematic this does that one field). KiCad's Python."""
import sys
import pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
f = b.FindFootprintByReference(sys.argv[2])
old = f.GetValue(); f.SetValue(sys.argv[3]); b.Save(sys.argv[1])
print(sys.argv[2], 'value', old, '->', sys.argv[3])
