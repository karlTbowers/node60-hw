import sys, math, pcbnew
M=pcbnew.ToMM
b=pcbnew.LoadBoard(sys.argv[1])
holes=[]
for fp in b.GetFootprints():
    for p in fp.Pads():
        if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH) and p.GetDrillSize().x>0:
            q=p.GetPosition(); holes.append((fp.GetReference(),M(q.x),M(q.y),M(min(p.GetDrillSize().x,p.GetDrillSize().y))/2))
near=[]
for t in b.GetTracks():
    if t.GetClass()!="PCB_VIA": continue
    q=t.GetPosition(); x,y=M(q.x),M(q.y); r=M(t.GetDrillValue())/2
    for ref,hx,hy,hr in holes:
        g=math.hypot(x-hx,y-hy)-r-hr
        if g<0.45: near.append((round(g,3),ref)); break
import collections
print(len(holes),"PTH/NPTH holes;", len(near),"vias with hole edge < 0.45 mm from a PTH/NPTH hole edge")
print(collections.Counter(r for g,r in near).most_common(15)); print("min gap", min(near) if near else None)
