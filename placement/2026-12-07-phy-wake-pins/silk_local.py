#!/usr/bin/env python3
"""silk_local.py SILK.json OUT.json REF [REF ...] -- the input for silk_place.py that places only the named
references (and any other reference whose text now lies on a named part): every other reference text stays where
it is and counts as an obstacle. SILK.json from silk_export.py of the board; then silk_place.py OUT.json PLACE.json
and silk_apply.py. Plain Python."""
import json, sys
D = json.load(open(sys.argv[1])); new = set(sys.argv[3:])
def tbox(f):
    w, h = (f["tw"], f["th"]) if round(f["tangle"]) % 180 == 0 else (f["th"], f["tw"])
    return [f["tx"] - w / 2, f["ty"] - h / 2, f["tx"] + w / 2, f["ty"] + h / 2]
def bbox(polys):
    ps = [p for pl in polys for p in pl]
    return [min(p[0] for p in ps), min(p[1] for p in ps), max(p[0] for p in ps), max(p[1] for p in ps)] if ps else None
hit = lambda a, b: a and b and a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
parts = {f["ref"]: (f["side"], bbox(f["courtyard"])) for f in D["fps"] if f["ref"] in new}
move = set(new)
for f in D["fps"]:
    if f["ref"] not in new and f["visible"] and f["on_silk"] and any(s == f["side"] and hit(tbox(f), c) for s, c in parts.values()): move.add(f["ref"])
for f in D["fps"]:
    if f["ref"] in move: continue
    if f["visible"] and f["on_silk"]:
        b = tbox(f); f["silk"][f["side"]].append([[b[0], b[1]], [b[2], b[1]], [b[2], b[3]], [b[0], b[3]]])
    f["visible"] = False
json.dump(D, open(sys.argv[2], "w")); print("placing", sorted(move))
