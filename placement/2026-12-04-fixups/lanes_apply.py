#!/usr/bin/env python3
"""lanes_apply.py BOARD SPEC.json OUT -- applies lanes_spec.py's explicit edits (KiCad's Python):
  path  -- deletes the net's In2 tracks on the path between vertices a and b, draws the polyline (0.15 mm)
  via   -- moves the net's via at 'from' to 'to'
  bdel  -- deletes the net's B.Cu track with ends a and b
  bmove -- moves end a of the net's B.Cu track a-b to 'to' (width kept)
Every op must match exactly one item, or the script stops before saving."""
import sys, json, collections, pcbnew

board, spec, out = sys.argv[1:4]
b = pcbnew.LoadBoard(board); S = json.load(open(spec))
mm = pcbnew.FromMM; TOL = 0.006
P = lambda p: pcbnew.VECTOR2I(mm(p[0]), mm(p[1]))
at = lambda v, p: abs(v.x / 1e6 - p[0]) <= TOL and abs(v.y / 1e6 - p[1]) <= TOL
ALL = list(b.GetTracks())                          # read once: the wrapper's list breaks after edits
gone = set()
live = lambda t: t.m_Uuid.AsString() not in gone
TRK = lambda net, layer: [t for t in ALL if live(t) and t.Type() == pcbnew.PCB_TRACE_T and t.GetNetname() == net and t.GetLayer() == layer]


def remove(t):
    gone.add(t.m_Uuid.AsString()); b.Remove(t)


def one(items, what):
    assert len(items) == 1, (what, len(items)); return items[0]


n = collections.Counter()
for o in S['ops']:
    net = o['net']
    if o['op'] == 'path':
        segs = TRK(net, pcbnew.In2_Cu)
        key = lambda v: (round(v.x / 1e6, 3), round(v.y / 1e6, 3))
        adj = collections.defaultdict(list)
        for t in segs:
            adj[key(t.GetStart())].append(t); adj[key(t.GetEnd())].append(t)
        va = one([k for k in adj if abs(k[0] - o['a'][0]) <= TOL and abs(k[1] - o['a'][1]) <= TOL], (net, 'a', o['a']))
        vb = one([k for k in adj if abs(k[0] - o['b'][0]) <= TOL and abs(k[1] - o['b'][1]) <= TOL], (net, 'b', o['b']))
        prev = {va: None}; q = [va]                # BFS over vertices
        while q:
            v = q.pop(0)
            for t in adj[v]:
                w = key(t.GetEnd()) if key(t.GetStart()) == v else key(t.GetStart())
                if w not in prev: prev[w] = (v, t); q.append(w)
        assert vb in prev, (net, 'no path')
        v = vb; path = []
        while prev[v]: v, t = prev[v]; path.append(t)
        for t in path: remove(t)
        ni = b.FindNet(net)
        for a, c in zip(o['points'], o['points'][1:]):
            t = pcbnew.PCB_TRACK(b); t.SetStart(P(a)); t.SetEnd(P(c)); t.SetWidth(mm(0.15)); t.SetLayer(pcbnew.In2_Cu)
            t.SetNet(ni); b.Add(t)
        n['path'] += 1; n['deleted'] += len(path); n['added'] += len(o['points']) - 1
    elif o['op'] == 'via':
        v = one([v for v in ALL if v.Type() == pcbnew.PCB_VIA_T and v.GetNetname() == net and at(v.GetPosition(), o['from'])], (net, 'via', o['from']))
        v.SetPosition(P(o['to'])); n['via'] += 1
    elif o['op'] in ('bdel', 'bmove'):
        t = one([t for t in TRK(net, pcbnew.B_Cu) if (at(t.GetStart(), o['a']) and at(t.GetEnd(), o['b'])) or (at(t.GetStart(), o['b']) and at(t.GetEnd(), o['a']))], (net, o['op'], o['a'], o['b']))
        if o['op'] == 'bdel': remove(t)
        elif at(t.GetStart(), o['a']): t.SetStart(P(o['to']))
        else: t.SetEnd(P(o['to']))
        n[o['op']] += 1
b.Save(out)
print(S['area'], dict(n))
