import sys, collections, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
M = pcbnew.ToMM
u401 = b.FindFootprintByReference("U401")
bb = u401.GetBoundingBox(False)
smd = []
for fp in b.GetFootprints():
    for p in fp.Pads():
        if p.GetAttribute() in (pcbnew.PAD_ATTRIB_SMD,):
            smd.append((fp.GetReference(), p))
cnt = collections.Counter(); inpad = collections.Counter(); inpad_refs = collections.defaultdict(collections.Counter)
under = collections.Counter(); big_inpad = []
for t in b.GetTracks():
    if t.GetClass() != "PCB_VIA": continue
    v = t.Cast() if hasattr(t,'Cast') else t
    d, h = round(M(v.GetWidth(pcbnew.F_Cu)),3), round(M(v.GetDrillValue()),3)
    key = (d, h); cnt[key] += 1
    pos = v.GetPosition()
    if bb.Contains(pos): under[key] += 1
    for ref, p in smd:
        lay = pcbnew.F_Cu if p.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu
        if p.GetNetCode() == v.GetNetCode() and p.HitTest(pos) :
            inpad[key] += 1
            inpad_refs[key][ref[:1] + ("" if ref[0] in "CRL" else ref[1:])] += 1
            if h > 0.30: big_inpad.append((ref, p.GetNumber(), d, h, v.GetNetname()))
            break
print("vias by (pad, hole):")
for k in sorted(cnt): print(f"  {k[0]:.3f}/{k[1]:.3f}: {cnt[k]:5d} total, {under[k]:4d} in U401 bbox, {inpad[k]:4d} in a same-net SMD pad")
print("in-pad by part:")
for k in sorted(inpad_refs): print(" ", k, dict(inpad_refs[k].most_common(25)))
print("in-pad vias with hole > 0.30 mm:", len(big_inpad))
c = collections.Counter((r, d, h) for r, n, d, h, net in big_inpad)
for k, n in c.most_common(): print("  ", k, n)
