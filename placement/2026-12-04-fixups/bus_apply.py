#!/usr/bin/env python3
"""bus_apply.py BOARD SPEC.json OUT -- puts bus_spec.py's lanes on In2 of BOARD: deletes the 22 nets' In2
tracks, draws the new polylines (0.15 mm), moves each end via onto its lane and moves the near end of its
B.Cu track with it (B.Cu stubs under 1 mm between the old via and that track are deleted). KiCad's Python."""
import sys, json, pcbnew

board, spec, out = sys.argv[1:4]
b = pcbnew.LoadBoard(board); S = json.load(open(spec))
mm = pcbnew.FromMM; L2 = pcbnew.In2_Cu
P = lambda p: pcbnew.VECTOR2I(mm(p[0]), mm(p[1]))
near = lambda a, p, tol=0.003: abs(a.x - mm(p[0])) <= mm(tol) and abs(a.y - mm(p[1])) <= mm(tol)

ALL = list(b.GetTracks())                  # read once: the wrapper's list breaks after edits
VIAS = [v for v in ALL if v.Type() == pcbnew.PCB_VIA_T]
BCU = [t for t in ALL if t.Type() == pcbnew.PCB_TRACE_T and t.GetLayer() == pcbnew.B_Cu]
deleted = added = 0
for net, d in S['nets'].items():
    ni = b.FindNet(net); assert ni is not None, net
    for t in ALL:
        if t.Type() == pcbnew.PCB_TRACE_T and t.GetNetname() == net and t.GetLayer() == L2:
            b.Remove(t); deleted += 1
    for a, c in zip(d['points'], d['points'][1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(P(a)); t.SetEnd(P(c)); t.SetWidth(mm(0.15)); t.SetLayer(L2); t.SetNet(ni)
        b.Add(t); added += 1

moved = 0
for net, old, new in S['via_moves']:
    vias = [v for v in VIAS if v.GetNetname() == net and near(v.GetPosition(), old)]
    assert len(vias) == 1, (net, old, len(vias))
    v = vias[0]
    # walk the B.Cu stubs from the old via to the first long track
    bseg = [t for t in BCU if t.GetNetname() == net]
    cur = P(old); used = set()
    while True:
        hit = [t for t in bseg if t.m_Uuid.AsString() not in used and (near(t.GetStart(), (cur.x / 1e6, cur.y / 1e6)) or near(t.GetEnd(), (cur.x / 1e6, cur.y / 1e6)))]
        assert len(hit) == 1, (net, old, cur, len(hit))
        t = hit[0]; used.add(t.m_Uuid.AsString())
        startside = near(t.GetStart(), (cur.x / 1e6, cur.y / 1e6))
        other = t.GetEnd() if startside else t.GetStart()
        if t.GetLength() < mm(1.0):
            b.Remove(t); BCU.remove(t); cur = other; continue
        if startside: t.SetStart(P(new))
        else: t.SetEnd(P(new))
        break
    v.SetPosition(P(new)); moved += 1

b.Save(out)
print(f'In2 tracks deleted {deleted}, added {added}; vias moved {moved}')
