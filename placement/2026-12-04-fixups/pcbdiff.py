#!/usr/bin/env python3
"""pcbdiff.py BEFORE AFTER [--md OUT.md] -- every item that differs between two boards: footprints
(moved, turned, flipped, added, removed), tracks, arcs and vias (by net, layer, ends and size), zones and
rule areas (by name, net, layers, outline and keep-out flags; fills ignored), board graphics. Prints a
Markdown table per kind. KiCad's Python."""
import sys, argparse, pcbnew
mm = pcbnew.ToMM
def r(v): return round(mm(v), 3)
def load(p):
    b = pcbnew.LoadBoard(p); it = {}
    for f in b.GetFootprints():
        it[('footprint', f.GetReference())] = (r(f.GetPosition().x), r(f.GetPosition().y), round(f.GetOrientationDegrees(), 2), 'B' if f.IsFlipped() else 'F')
    for t in b.GetTracks():
        c = t.GetClass(); n = t.GetNetname()
        if c == 'PCB_VIA':
            it[('via', n, r(t.GetPosition().x), r(t.GetPosition().y))] = (r(t.GetWidth(pcbnew.F_Cu)), r(t.GetDrillValue()))
        else:
            a, e = (r(t.GetStart().x), r(t.GetStart().y)), (r(t.GetEnd().x), r(t.GetEnd().y))
            it[(c.replace('PCB_', '').lower(), n, b.GetLayerName(t.GetLayer()).split('.')[0] + '.Cu', min(a, e), max(a, e))] = (r(t.GetWidth()),)
    for z in b.Zones():
        o = z.Outline(); pts = tuple((r(o.CVertex(i).x), r(o.CVertex(i).y)) for i in range(o.TotalVertices()))
        layers = '+'.join(b.GetLayerName(l) for l in z.GetLayerSet().Seq())
        if z.GetIsRuleArea():
            flags = ','.join(k for k, f in (('tracks', z.GetDoNotAllowTracks), ('vias', z.GetDoNotAllowVias), ('pads', z.GetDoNotAllowPads), ('pours', z.GetDoNotAllowZoneFills), ('footprints', z.GetDoNotAllowFootprints)) if f())
            it[('rule area', z.GetZoneName(), layers)] = (pts, 'forbids ' + (flags or 'nothing'))
        else:
            it[('zone', z.GetZoneName() or z.GetNetname(), layers)] = (z.GetNetname(), pts, z.GetAssignedPriority())
    for d in b.GetDrawings():
        bb = d.GetBoundingBox(); it[('graphic', b.GetLayerName(d.GetLayer()), d.GetClass(), r(bb.GetLeft()), r(bb.GetTop()), r(bb.GetRight()), r(bb.GetBottom()))] = ()
    return it
def box(pts):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return f'x {min(xs):.2f}..{max(xs):.2f}, y {min(ys):.2f}..{max(ys):.2f} ({len(pts)} corners)'
def show(k, v):
    if k[0] == 'rule area': return f'{k[1]} on {k[2]}: {box(v[0])}, {v[1]}'
    if k[0] == 'zone': return f'{k[1]} ({v[0]}) on {k[2]}: {box(v[1])}, priority {v[2]}'
    if k[0] == 'footprint': return f'{k[1]} at ({v[0]}, {v[1]}) {v[2]}° side {v[3]}'
    if k[0] == 'via': return f'{k[1] or "(no net)"} at ({k[2]}, {k[3]}) {v[0]}/{v[1]} mm'
    if k[0] in ('track', 'arc'): return f'{k[1] or "(no net)"} {k[2]} {k[3]} to {k[4]}, {v[0]} mm'
    return ' '.join(map(str, k[1:]))
ap = argparse.ArgumentParser(); ap.add_argument('before'); ap.add_argument('after'); ap.add_argument('--md'); a = ap.parse_args()
A, B = load(a.before), load(a.after)
rows = []
for k in sorted(set(A) | set(B), key=lambda k: tuple(map(str, k))):
    if k in A and k in B and A[k] == B[k]: continue
    kind = 'added' if k not in A else 'removed' if k not in B else 'changed'
    rows.append((k[0], kind, show(k, A[k]) if k in A else '', show(k, B[k]) if k in B else ''))
out = ['| Kind | Change | Before | After |', '|---|---|---|---|'] + [f'| {r[0]} | {r[1]} | {r[2]} | {r[3]} |' for r in rows]
print(f'{len(rows)} item(s) differ'); print('\n'.join(out))
if a.md: open(a.md, 'w').write('\n'.join(out) + '\n')
