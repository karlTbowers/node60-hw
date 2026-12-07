#!/usr/bin/env python3
"""apply.py BOARD SPEC.json OUT -- applies spec.py's explicit edits (KiCad's Python), in order:
  path -- deletes the net's tracks on `layer` (default B.Cu) on the path between vertices a and b and draws
          the polyline `points` at `width` mm
  node -- moves the net's via at `from`, and every track end of the net at that point, to `to`
  end  -- moves the one track end of the net on `layer` at `from` to `to`
  del  -- deletes the net's track on `layer` with ends a and b
Every op must match, or the script stops before saving."""
import sys, json, collections, pcbnew

board, spec, out = sys.argv[1:4]
b = pcbnew.LoadBoard(board); S = json.load(open(spec))
mm = pcbnew.FromMM; TOL = 0.002
P = lambda p: pcbnew.VECTOR2I(mm(p[0]), mm(p[1]))
at = lambda v, p: abs(v.x / 1e6 - p[0]) <= TOL and abs(v.y / 1e6 - p[1]) <= TOL
LAYER = {'B.Cu': pcbnew.B_Cu, 'F.Cu': pcbnew.F_Cu, 'In2.Cu': pcbnew.In2_Cu}
ALL = list(b.GetTracks())                          # read once: the wrapper's list breaks after edits
gone = set()
live = lambda t: t.m_Uuid.AsString() not in gone
TRK = lambda net, layer=None: [t for t in ALL if live(t) and t.Type() == pcbnew.PCB_TRACE_T and t.GetNetname() == net and (layer is None or t.GetLayer() == layer)]
key = lambda v: (round(v.x / 1e6, 3), round(v.y / 1e6, 3))


def remove(t):
    gone.add(t.m_Uuid.AsString()); b.Remove(t)


def one(items, what):
    assert len(items) == 1, (what, len(items)); return items[0]


def add(net, layer, a, c, w):
    t = pcbnew.PCB_TRACK(b); t.SetStart(P(a)); t.SetEnd(P(c)); t.SetWidth(mm(w)); t.SetLayer(layer); t.SetNet(b.FindNet(net)); b.Add(t); ALL.append(t)


n = collections.Counter()
for o in S['ops']:
    net = o['net']; layer = LAYER[o.get('layer', 'B.Cu')]
    if o['op'] == 'path':
        adj = collections.defaultdict(list)
        for t in TRK(net, layer):
            adj[key(t.GetStart())].append(t); adj[key(t.GetEnd())].append(t)
        va = one([k for k in adj if abs(k[0] - o['a'][0]) <= TOL and abs(k[1] - o['a'][1]) <= TOL], (net, 'a', o['a']))
        vb = one([k for k in adj if abs(k[0] - o['b'][0]) <= TOL and abs(k[1] - o['b'][1]) <= TOL], (net, 'b', o['b']))
        prev = {va: None}; q = [va]                # BFS over vertices
        while q:
            v = q.pop(0)
            for t in adj[v]:
                w = key(t.GetEnd()) if key(t.GetStart()) == v else key(t.GetStart())
                if w not in prev: prev[w] = (v, t); q.append(w)
        assert vb in prev, (net, 'no path', o['a'], o['b'])
        v = vb; path = []
        while prev[v]: v, t = prev[v]; path.append(t)
        for t in path: remove(t)
        pts = o['points']; ws = o['width'] if isinstance(o['width'], list) else [o['width']] * (len(pts) - 1)
        for a, c, w in zip(pts, pts[1:], ws): add(net, layer, a, c, w)
        n['path'] += 1; n['deleted'] += len(path); n['added'] += len(pts) - 1
    elif o['op'] == 'node':
        v = one([v for v in ALL if live(v) and v.Type() == pcbnew.PCB_VIA_T and v.GetNetname() == net and at(v.GetPosition(), o['from'])], (net, 'via', o['from']))
        v.SetPosition(P(o['to'])); k = 0
        for t in TRK(net):
            if at(t.GetStart(), o['from']): t.SetStart(P(o['to'])); k += 1
            if at(t.GetEnd(), o['from']): t.SetEnd(P(o['to'])); k += 1
        assert k >= o.get('ends', 1), (net, 'node ends', o['from'], k)
        for t in TRK(net):
            assert t.GetStart() != t.GetEnd(), (net, 'zero-length track after node move', o['to'])
        n['node'] += 1; n['ends moved'] += k
    elif o['op'] == 'end':
        ts = [(t, e) for t in TRK(net, layer) for e in 'SE' if at(t.GetStart() if e == 'S' else t.GetEnd(), o['from'])]
        t, e = one(ts, (net, 'end', o['from']))
        (t.SetStart if e == 'S' else t.SetEnd)(P(o['to'])); n['end'] += 1
    elif o['op'] == 'del':
        t = one([t for t in TRK(net, layer) if (at(t.GetStart(), o['a']) and at(t.GetEnd(), o['b'])) or (at(t.GetStart(), o['b']) and at(t.GetEnd(), o['a']))], (net, 'del', o['a'], o['b']))
        remove(t); n['del'] += 1
b.Save(out)
print(S.get('area', ''), dict(n))
