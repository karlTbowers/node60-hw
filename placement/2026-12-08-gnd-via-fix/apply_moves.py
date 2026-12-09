#!/usr/bin/env python3
"""Move or delete the vias listed in moves.json:  KPY apply_moves.py BOARD moves.json OUT  (zones not refilled)"""
import json, sys
import pcbnew
F, T = pcbnew.FromMM, pcbnew.ToMM
b = pcbnew.LoadBoard(sys.argv[1])
for e in json.load(open(sys.argv[2])):
    x, y = e["from"]
    hit = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == "GND" and abs(T(t.GetPosition().x) - x) < 1e-3 and abs(T(t.GetPosition().y) - y) < 1e-3]
    if len(hit) != 1: sys.exit(f"{len(hit)} GND vias at {x}, {y}: expected one (already applied?)")
    if e.get("delete"): b.Delete(hit[0]); print("deleted", (x, y))
    else: hit[0].SetPosition(pcbnew.VECTOR2I(F(e["to"][0]), F(e["to"][1]))); print("moved", (x, y), "->", tuple(e["to"]))
b.Save(sys.argv[3])
