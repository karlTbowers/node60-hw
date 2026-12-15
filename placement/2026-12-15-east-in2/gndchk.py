import pcbnew,sys,math
M=pcbnew.ToMM;F=pcbnew.FromMM
b=pcbnew.LoadBoard(sys.argv[1])
L2=b.GetLayerID("In2.Cu.PWR")
def segd(p,a,c):
    ax,ay=a;bx,by=c;px,py=p;dx,dy=bx-ax,by-ay;L=dx*dx+dy*dy
    t=0 if L==0 else max(0,min(1,((px-ax)*dx+(py-ay)*dy)/L));return math.hypot(px-ax-t*dx,py-ay-t*dy)
tr=[];vs=[]
for t in b.GetTracks():
    if t.GetClass()=="PCB_VIA": vs.append((M(t.GetPosition().x),M(t.GetPosition().y),M(t.GetWidth(pcbnew.F_Cu))/2,M(t.GetDrillValue())/2,t.GetNetname()))
    else: tr.append(((M(t.GetStart().x),M(t.GetStart().y)),(M(t.GetEnd().x),M(t.GetEnd().y)),M(t.GetWidth())/2,t.GetLayer(),t.GetNetname()))
inner={b.GetLayerID(n) for n in ("In1.Cu","In2.Cu.PWR","In3.Cu","In4.Cu")}
pads=[(p,f.GetReference()) for f in b.GetFootprints() for p in f.Pads()]
def bad(x,y,r,h,net,skip=None):
    out=[]
    for a,c,w,l,n in tr:
        if n==net: continue
        if abs(a[0]-x)>3 and abs(c[0]-x)>3: continue
        d=segd((x,y),a,c)-w-r
        if d<0.15-1e-4: out.append(f"trk {n} {b.GetLayerName(l)} gap {d:.3f}")
    for (vx,vy,vr,vh,n) in vs:
        if (vx,vy)==skip or (abs(vx-x)<1e-6 and abs(vy-y)<1e-6): continue
        dd=math.hypot(vx-x,vy-y)
        if dd>3: continue
        if dd-vh-h<0.25-1e-4: out.append(f"hole-hole {n} {dd:.3f}")
        elif n!=net and dd-vr-r<0.15: out.append(f"via {n} gap {dd-vr-r:.3f}")
    for p,ref in pads:
        if p.GetNetname()==net and p.GetAttribute()!=pcbnew.PAD_ATTRIB_NPTH: continue
        pp=p.GetPosition()
        if abs(M(pp.x)-x)>4 or abs(M(pp.y)-y)>4: continue
        for l in (pcbnew.F_Cu,pcbnew.B_Cu,L2):
            if p.IsOnLayer(l) or p.GetAttribute()==pcbnew.PAD_ATTRIB_NPTH:
                cl=0.5 if ref.startswith("MH") else (0.35 if p.HasHole() else 0.15)
                if p.GetEffectiveShape(l).Collide(pcbnew.SHAPE_CIRCLE(pcbnew.VECTOR2I(F(x),F(y)),F(r)),F(cl-1e-4)): out.append(f"pad {ref}{p.GetNumber()}"); break
    for f in b.GetFootprints():
        if f.GetReference().startswith("MH"):
            pp=f.GetPosition()
            if math.hypot(M(pp.x)-x,M(pp.y)-y)<3.7+r: out.append(f"keepout {f.GetReference()}")
    return out
if __name__=="__main__":
    X0,Y0,X1,Y1=map(float,sys.argv[2:6])
    for (x,y,r,h,n) in vs:
        if n=="GND" and X0<x<X1 and Y0<y<Y1:
            o=bad(x,y,r,h,n)
            if o: print("GND via",(x,y),r*2,o)
