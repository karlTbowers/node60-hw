#!/usr/bin/env python3
"""rings.py BOARD PATTERN [--dry] -- redraw the via rings round the four power terminals (J910, J901 on VBAT_IN;
J911, J902 on GND) as complete, evenly spaced circles about each terminal's centre.

PATTERN is RADIUS:COUNT:PHASE,... (mm, vias on the circle, angle of the first via in degrees), the same for all
four terminals, e.g.  7.4:60:0,8.3:60:3,9.2:60:0  -- three rings of 60, the middle one turned half a step.

Every via of the terminal's net standing 7.0 to 10.6 mm from its centre is a ring via of before: one that is on a
new position stays, the others go, and the missing positions get a new 0.45/0.25 mm via (tented, filled
and capped by the board's setting, as its others). Nothing else is touched; refill the zones after (judge.sh does).
Run with KiCad's Python."""
import sys, math, pcbnew
TERMINALS = {"J910": "/VBAT_IN", "J901": "/VBAT_IN", "J911": "GND", "J902": "GND"}
OLD = (7.0, 10.6)          # mm from the centre: where the rings of before stand
VIA = (0.45, 0.25)         # pad and hole, mm: the board's power via

def main():
    board_path, pattern = sys.argv[1], sys.argv[2]
    rings = [tuple(float(v) for v in r.split(':')) for r in pattern.split(',')]
    b = pcbnew.LoadBoard(board_path); mm, MM = pcbnew.ToMM, pcbnew.FromMM
    fps = {f.GetReference(): f for f in b.GetFootprints()}
    for ref, net in TERMINALS.items():
        c = fps[ref].GetPosition(); cx, cy = mm(c.x), mm(c.y)
        want = [(round(cx + r * math.cos(math.radians(ph + 360.0 * k / n)), 4),
                 round(cy + r * math.sin(math.radians(ph + 360.0 * k / n)), 4))
                for r, n, ph in rings for k in range(int(n))]
        old = [(t, mm(t.GetPosition().x), mm(t.GetPosition().y)) for t in b.GetTracks()
               if t.GetClass() == "PCB_VIA" and t.GetNetname() == net]
        old = [o for o in old if OLD[0] <= math.hypot(o[1] - cx, o[2] - cy) <= OLD[1]]
        have, gone = set(), []
        for v, x, y in old:
            hit = next((w for w in want if abs(w[0] - x) < 0.003 and abs(w[1] - y) < 0.003 and w not in have), None)
            if hit: have.add(hit)
            else: gone.append(v)
        for v in gone: b.Remove(v)
        for w in want:
            if w in have: continue
            v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(MM(w[0]), MM(w[1])))
            v.SetWidth(MM(VIA[0])); v.SetDrill(MM(VIA[1])); v.SetNet(b.FindNet(net)); b.Add(v)
        print(f"{ref} {net}: {len(old)} ring vias before, {len(have)} kept, {len(gone)} removed, "
              f"{len(want) - len(have)} added, {len(want)} now")
    if '--dry' not in sys.argv:
        pcbnew.SaveBoard(board_path, b)

main()
